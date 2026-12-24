# backend/routes/car_automatico/envio/relatorios.py
"""Montagem de anexos PDF (Boi na Linha / PRIMI) e dados de Monitoramento."""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
from datetime import datetime
import logging
from pathlib import Path
import platform
import re
import sqlite3
from typing import Any, Callable

from flask import current_app, has_app_context, render_template

from backend.relatorio_pdf.renderer import renderizar_pdf_bytes
from backend.utils.database.db_gpkg import get_gpkg_connection, obter_metadados_gpkg

logger = logging.getLogger(__name__)

TEMPLATE_MONITORAMENTO_EMAIL = "car_automatico/monitoramento_email.html"
CSS_MONITORAMENTO_EMAIL = "car_automatico/monitoramento_email.css"

_SITUACOES_CAR_REPROVADAS: set[str] = {
    "SUSPENSO",
    "SUSPENSA",
    "CANCELADO",
    "CANCELADA",
    "INDEFERIDO",
    "INDEFERIDA",
}

_PADROES_CAR_VERMELHO: tuple[str, ...] = (
    "CANCELAD",
    "INDEFERIDO",
    "SUSPENS",
)

_TABELAS_EMBARGOS: tuple[str, ...] = (
    "61010900",
    "61011000",
    "61011100",
    "10020300",
)

_TABELAS_PRODES: tuple[tuple[str, str], ...] = (
    ("10050100", "Amazônia"),
    ("10050300", "Cerrado"),
    ("10050600", "Pantanal"),
)

_DATA_CORTE_PRODES = "2008-07-22"
_AREA_MINIMA_PRODES_KM2 = 0.0625


@dataclass
class ResultadoRelatoriosCar:
    anexos: list[tuple[str, bytes, str]]
    itens_monitoramento: list[dict[str, Any]]
    consultas_executadas: list[str]
    avisos: list[str]

    @property
    def houve_consulta(self) -> bool:
        return bool(self.consultas_executadas)


def obter_data_envio_atual(com_hora: bool = False) -> str:
    """Retorna a data atual formatada para assunto/corpo de e-mails."""
    agora = datetime.now()
    if com_hora:
        return agora.strftime("%d/%m/%Y %H:%M")
    return agora.strftime("%d/%m/%Y")


def _contexto_flask(app: Any = None):
    if has_app_context():
        return nullcontext()
    if app is not None and hasattr(app, "app_context"):
        return app.app_context()
    try:
        return current_app.app_context()
    except RuntimeError:
        return nullcontext()


def _sanitizar_texto(valor: Any, padrao: str = "") -> str:
    if valor is None:
        return padrao
    if isinstance(valor, bytes):
        return valor.decode("utf-8", errors="replace").strip()
    return str(valor).replace("\ufffd", "").strip()


def _slug_arquivo(texto: str, padrao: str = "") -> str:
    limpo = re.sub(r"[^A-Za-z0-9_-]+", "_", (texto or "").strip()).strip("_")
    return limpo or padrao


def _nome_pdf(car_estadual: str, modulo: str, nome_car: str = "") -> str:
    cod = _slug_arquivo(car_estadual, "car")
    nome = _slug_arquivo(nome_car, "")
    base = f"{nome}_{cod}" if nome and nome.lower() != cod.lower() else cod
    return f"{base}_{modulo}.pdf"


def _identificador_car(car_estadual: str, numeroesta: str, nome_prop: str) -> str:
    codigo = car_estadual or numeroesta or "CAR"
    return f"{codigo} ({nome_prop})" if nome_prop else codigo


def _css_uri_modulo(modulo: str) -> str:
    try:
        css_path = (
            Path(current_app.root_path) / "templates" / modulo / "relatorio.css"
        ).resolve()
        if css_path.exists():
            return css_path.as_uri()
    except RuntimeError:
        pass
    return ""


def _dados_base_imovel(
    cur: sqlite3.Cursor, numeroesta: str, car_federal: str
) -> dict[str, Any]:
    cur.execute('SELECT * FROM "61010100" WHERE "NUMEROESTA" = ?', (numeroesta,))
    row_imovel = cur.fetchone()
    if not row_imovel:
        raise ValueError(f"CAR {numeroesta} não encontrado em 61010100.")

    dados = dict(row_imovel)
    if car_federal and not dados.get("CODIGO_CAR"):
        dados["CODIGO_CAR"] = car_federal

    cur.execute('SELECT * FROM "61019900" WHERE "NUMEROESTA" = ?', (numeroesta,))
    row_coord = cur.fetchone()
    if row_coord:
        for k, v in dict(row_coord).items():
            dados[f"coordenada_{k}"] = v
    return dados


def _contexto_isolado_pdf(
    *,
    modulo: str,
    dados: dict[str, Any],
    data_base: str,
    nome_usuario: str,
    produtividade: list[Any],
) -> dict[str, Any]:
    """Monta contexto limpo por CAR sem herdar cálculos de propriedade auxiliar."""
    return {
        "css_href": _css_uri_modulo(modulo),
        "dados": dict(dados),
        "data_atual": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "info_base": f"Base de dados atualizada em {data_base}.",
        "nome_usuario": nome_usuario,
        "calculos_relatorio": [],
        "incluir_no_relatorio": False,
        "propriedade_auxiliar": None,
        "calculos_propriedade_auxiliar": [],
        "distancias_propriedade_auxiliar": [],
        "trabalho_escravo": [],
        "lista_validacoes_trabalho_escravo": [],
        "cnpjcpf": "",
        "resultados": {"PRODUTIVIDADE": list(produtividade)},
        "usar_rodape_no_html": True,
    }


def _gerar_pdf_modulo(
    *,
    modulo: str,
    template_name: str,
    numeroesta: str,
    car_federal: str,
    nome_usuario: str,
    checar_pendencias_fn: Callable[..., dict[str, str]],
    consolidar_status_fn: Callable[[dict[str, Any]], str],
) -> bytes:
    from backend.routes.boi_na_linha.validacoes import (
        consultar_produtividade_boi_na_linha,
        validar_reducao_area_ha,
    )

    meta = obter_metadados_gpkg()
    with get_gpkg_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        try:
            dados = _dados_base_imovel(cur, numeroesta, car_federal)
            mensagens = checar_pendencias_fn(cur, numeroesta, validar_reducao_area_ha)
            dados.update(mensagens)
            dados["status_geral"] = consolidar_status_fn(mensagens)
            produtividade = [
                consultar_produtividade_boi_na_linha(
                    cur, numeroesta, car_federal or dados.get("CODIGO_CAR")
                )
            ]
        finally:
            cur.close()

    return renderizar_pdf_bytes(
        template_name=template_name,
        modulo=modulo,
        is_linux=platform.system() == "Linux",
        contexto=_contexto_isolado_pdf(
            modulo=modulo,
            dados=dados,
            data_base=_sanitizar_texto(meta.get("data_base"), "N/A"),
            nome_usuario=nome_usuario,
            produtividade=produtividade,
        ),
    )


def _pdf_boi_na_linha(numeroesta: str, car_federal: str, nome_usuario: str) -> bytes:
    from backend.routes.boi_na_linha.relatorio.validacoes_camadas import (
        checar_pendencias_car,
        consolidar_status_geral,
    )

    return _gerar_pdf_modulo(
        modulo="boi_na_linha",
        template_name="boi_na_linha/relatorio.html",
        numeroesta=numeroesta,
        car_federal=car_federal,
        nome_usuario=nome_usuario,
        checar_pendencias_fn=checar_pendencias_car,
        consolidar_status_fn=consolidar_status_geral,
    )


def _pdf_protocolo_primi(numeroesta: str, car_federal: str, nome_usuario: str) -> bytes:
    from backend.routes.protocolo_primi.relatorio.validacoes_camadas import (
        checar_pendencias_car,
        consolidar_status_geral,
    )

    return _gerar_pdf_modulo(
        modulo="protocolo_primi",
        template_name="protocolo_primi/relatorio.html",
        numeroesta=numeroesta,
        car_federal=car_federal,
        nome_usuario=nome_usuario,
        checar_pendencias_fn=checar_pendencias_car,
        consolidar_status_fn=consolidar_status_geral,
    )


def _buscar_embargos_gpkg(cur: sqlite3.Cursor, car_estadual: str) -> str:
    total = 0
    for tabela in _TABELAS_EMBARGOS:
        try:
            cur.execute(
                f'SELECT COUNT(*) FROM "{tabela}" WHERE "NUMEROESTA" = ?',
                (car_estadual,),
            )
            row = cur.fetchone()
            total += int(row[0] if row else 0)
        except sqlite3.Error as exc:
            logger.warning("Erro ao buscar embargos em %s: %s", tabela, exc)

    if total > 0:
        return f"{total} OCORRÊNCIA{'S' if total > 1 else ''}"
    return ""


def _buscar_desmatamento_gpkg(cur: sqlite3.Cursor, car_estadual: str) -> str:
    ocorrencias: list[str] = []
    for tabela, bioma in _TABELAS_PRODES:
        try:
            cur.execute(
                f"""
                SELECT COUNT(*) FROM "{tabela}"
                WHERE "NUMEROESTA" = ?
                  AND "image_date" >= ?
                  AND "area_km" >= ?
                """,
                (car_estadual, _DATA_CORTE_PRODES, _AREA_MINIMA_PRODES_KM2),
            )
            row = cur.fetchone()
            qtd = int(row[0] if row else 0)
            if qtd > 0:
                ocorrencias.append(f"{qtd} ({bioma})")
        except sqlite3.Error as exc:
            logger.warning("Erro PRODES %s: %s", bioma, exc)

    if ocorrencias:
        return " + ".join(ocorrencias) + " OCORRÊNCIAS"
    return ""


def _coletar_item_monitoramento(
    car_estadual: str, car_federal: str, nome_fallback: str = ""
) -> dict[str, Any]:
    codigo_exibicao = car_estadual or car_federal or "CAR"
    nome_padrao = _sanitizar_texto(nome_fallback, "")

    with get_gpkg_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        try:
            cur.execute(
                """
                SELECT "SITUACAO", "CODIGO_CAR", "NOMEPROPRI", REQUERIMEN
                FROM "61010100"
                WHERE "NUMEROESTA" = ?
                  AND REQUERIMEN IS NOT NULL
                  AND REQUERIMEN != ''
                ORDER BY CAST(REQUERIMEN AS INTEGER) DESC
                LIMIT 1
                """,
                (codigo_exibicao,),
            )
            dados_car = cur.fetchone()

            if dados_car:
                situacao_raw = _sanitizar_texto(dados_car["SITUACAO"], "N/A")
                codigo_car = _sanitizar_texto(dados_car["CODIGO_CAR"], "")
                nome_prop = (
                    _sanitizar_texto(dados_car["NOMEPROPRI"], "") or nome_padrao
                )
            else:
                situacao_raw = "N/A"
                codigo_car = car_federal
                nome_prop = nome_padrao

            status_car = (
                situacao_raw.replace("[", "").replace("]", "").strip().upper() or "N/A"
            )
            car_federal_vazio = not bool(codigo_car)

            cur.execute(
                """
                SELECT "SITUACAO_A"
                FROM "61010700"
                WHERE "NUMEROESTA" = ?
                ORDER BY "NUMERO_APF" DESC
                LIMIT 1
                """,
                (codigo_exibicao,),
            )
            dados_apf = cur.fetchone()
            apf_raw = (
                _sanitizar_texto(dados_apf["SITUACAO_A"], "N/A")
                if dados_apf and dados_apf["SITUACAO_A"]
                else "N/A"
            )
            status_apf = (
                apf_raw.replace("[", "").replace("]", "").strip().upper() or "N/A"
            )

            embargos = _buscar_embargos_gpkg(cur, codigo_exibicao)
            desmatamento = _buscar_desmatamento_gpkg(cur, codigo_exibicao)
        finally:
            cur.close()

    car_reprovado = (
        status_car == "N/A"
        or status_car in _SITUACOES_CAR_REPROVADAS
        or any(p in status_car for p in _PADROES_CAR_VERMELHO)
    )
    apf_reprovado = status_apf != "REGULAR"
    tem_problema = (
        car_reprovado
        or apf_reprovado
        or bool(embargos)
        or bool(desmatamento)
    )

    return {
        "avaliacao": "❌" if tem_problema else "✅",
        "aprovado": not tem_problema,
        "car_estadual": codigo_exibicao,
        "nome_proprietario": nome_prop or "—",
        "status_car": status_car,
        "car_federal_vazio": car_federal_vazio,
        "car_reprovado": car_reprovado,
        "status_apf": status_apf,
        "apf_reprovado": apf_reprovado,
        "embargos": embargos,
        "desmatamento": desmatamento,
    }


def _ler_css_monitoramento() -> dict[str, str]:
    """Lê monitoramento_email.css via Path e extrai regras simples por seletor."""
    regras: dict[str, str] = {}
    try:
        base_templates = Path(current_app.root_path) / "templates"
        css_path = (base_templates / CSS_MONITORAMENTO_EMAIL).resolve()
        if not css_path.is_file():
            return regras
        raw_css = re.sub(
            r"/\*.*?\*/", "", css_path.read_text(encoding="utf-8"), flags=re.S
        )
        for bloco in re.finditer(r"([^{}]+)\{([^{}]+)\}", raw_css):
            seletor = bloco.group(1).strip()
            corpo = "; ".join(
                parte.strip()
                for parte in bloco.group(2).strip().split(";")
                if parte.strip()
            )
            if seletor and corpo:
                regras[seletor] = corpo
    except Exception as exc:
        logger.warning("Não foi possível ler %s: %s", CSS_MONITORAMENTO_EMAIL, exc)
    return regras


def _injetar_estilos_monitoramento(html_str: str, regras: dict[str, str]) -> str:
    """Aplica regras do monitoramento_email.css como estilo inline para e-mail."""
    if not html_str or not regras:
        return html_str

    def _mesclar_style(tag_html: str, estilo_extra: str) -> str:
        if not estilo_extra:
            return tag_html
        match = re.search(r'\bstyle="([^"]*)"', tag_html)
        if match:
            existente = match.group(1).strip().rstrip(";")
            novo = f"{existente}; {estilo_extra}" if existente else estilo_extra
            return tag_html[: match.start(1)] + novo + tag_html[match.end(1) :]
        return re.sub(
            r"^<([a-zA-Z0-9]+)",
            rf'<\1 style="{estilo_extra}"',
            tag_html,
            count=1,
        )

    mapa_classes: dict[str, str] = {}
    for seletor, estilo in regras.items():
        if seletor.startswith("."):
            classe = seletor.split()[0].lstrip(".")
            if classe:
                mapa_classes[classe] = (
                    f"{mapa_classes[classe]}; {estilo}"
                    if classe in mapa_classes
                    else estilo
                )

    def _tratar_tag(match: re.Match[str]) -> str:
        tag = match.group(0)
        classes_match = re.search(r'\bclass="([^"]*)"', tag)
        estilos_aplicar: list[str] = []
        if classes_match:
            for cls in classes_match.group(1).split():
                if cls in mapa_classes:
                    estilos_aplicar.append(mapa_classes[cls])
        return _mesclar_style(tag, "; ".join(estilos_aplicar))

    return re.sub(r"<[a-zA-Z0-9]+\b[^>]*>", _tratar_tag, html_str)


def formatar_resumo_monitoramento_texto(itens: list[dict[str, Any]]) -> str:
    if not itens:
        return ""
    data_atual = obter_data_envio_atual(com_hora=True)
    linhas = [f"--- Monitoramento Básico de CARs ({data_atual}) ---"]
    for item in itens:
        linhas.append(
            f"{item['avaliacao']} | {item['car_estadual']} | {item['nome_proprietario']} | "
            f"Situação: {item['status_car']} | APF: {item['status_apf']} | "
            f"Embargos: {item['embargos'] or 'SEM EMBARGOS'} | "
            f"Desmatamento: {item['desmatamento'] or 'SEM DESMATAMENTO'}"
        )
    return "\n".join(linhas)


def renderizar_template_monitoramento_email(
    itens: list[dict[str, Any]], app: Any = None
) -> str:
    if not itens:
        return ""
    with _contexto_flask(app):
        if not has_app_context():
            return ""
        html_renderizado = render_template(
            TEMPLATE_MONITORAMENTO_EMAIL,
            itens=itens,
            data_atual=obter_data_envio_atual(com_hora=True),
        )
        regras_css = _ler_css_monitoramento()
        return _injetar_estilos_monitoramento(html_renderizado, regras_css)


def gerar_relatorios_car(
    *,
    car: dict[str, Any],
    nome_usuario: str,
    app: Any = None,
) -> ResultadoRelatoriosCar:
    car_est = _sanitizar_texto(car.get("car_estadual")).upper()
    car_fed = _sanitizar_texto(car.get("car_federal")).upper()
    nome_prop = _sanitizar_texto(car.get("nome_proprietario"))
    numeroesta = car_est or car_fed
    ident = _identificador_car(car_est, numeroesta, nome_prop)

    anexos: list[tuple[str, bytes, str]] = []
    itens_mon: list[dict[str, Any]] = []
    consultas: list[str] = []
    avisos: list[str] = []

    with _contexto_flask(app):
        if int(car.get("consultar_tela_3") or 0) == 1:
            consultas.append("boi_na_linha")
            try:
                pdf_boi = _pdf_boi_na_linha(numeroesta, car_fed, nome_usuario)
                anexos.append(
                    (
                        _nome_pdf(car_est or numeroesta, "boi_na_linha", nome_prop),
                        pdf_boi,
                        "application/pdf",
                    )
                )
            except Exception as exc:
                logger.warning(
                    "Erro ao gerar PDF boi_na_linha para %s: %s", numeroesta, exc
                )
                avisos.append(f"{ident} — Boi na Linha: {exc}")

        if int(car.get("consultar_primi") or 0) == 1:
            consultas.append("protocolo_primi")
            try:
                pdf_primi = _pdf_protocolo_primi(numeroesta, car_fed, nome_usuario)
                anexos.append(
                    (
                        _nome_pdf(car_est or numeroesta, "protocolo_primi", nome_prop),
                        pdf_primi,
                        "application/pdf",
                    )
                )
            except Exception as exc:
                logger.warning(
                    "Erro ao gerar PDF protocolo_primi para %s: %s", numeroesta, exc
                )
                avisos.append(f"{ident} — Protocolo PRIMI: {exc}")

        if int(car.get("consultar_monitoramento") or 0) == 1:
            consultas.append("monitoramento")
            try:
                itens_mon.append(
                    _coletar_item_monitoramento(numeroesta, car_fed, nome_prop)
                )
            except Exception as exc:
                logger.warning(
                    "Erro ao coletar monitoramento para %s: %s", numeroesta, exc
                )
                avisos.append(f"{ident} — Monitoramento: {exc}")

    return ResultadoRelatoriosCar(
        anexos=anexos,
        itens_monitoramento=itens_mon,
        consultas_executadas=consultas,
        avisos=avisos,
    )