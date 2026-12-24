import base64
import html as html_lib
import platform
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

import pdfkit
from flask import current_app, make_response, render_template

from backend.routes.boi_na_linha.relatorio.validacoes_camadas import (
    checar_pendencias_car,
    consolidar_status_geral,
)
from backend.utils.database.db_gpkg import get_gpkg_connection, obter_metadados_gpkg
from backend.utils.database.db_validacion import get_db_connection

MODULO_BOI_NA_LINHA = "boi_na_linha"

RODAPE_HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {
    margin: 0;
    padding: 0;
    background: #ffffff;
  }
  body {
    padding-top: 4px;
    font-family: Arial, sans-serif;
    font-size: 10px;
    line-height: 1.3;
    color: #555;
    border-top: 1px solid #ccc;
    text-align: center;
  }
  .base {
    font-size: 9px;
    color: #666;
  }
</style>
<script>
  function substituir() {
    var valores = {};
    var partes = document.location.search.substring(1).split("&");
    for (var i = 0; i < partes.length; i++) {
      var kv = partes[i].split("=", 2);
      valores[kv[0]] = decodeURIComponent(kv[1]);
    }
    var campos = ["page", "topage"];
    for (var j = 0; j < campos.length; j++) {
      var els = document.getElementsByClassName(campos[j]);
      for (var k = 0; k < els.length; k++) {
        els[k].textContent = valores[campos[j]];
      }
    }
  }
</script>
</head>
<body onload="substituir()">
  <div>Gerado em: __DATA_ATUAL__, Usuário: __NOME_USUARIO__</div>
  <div class="base">__INFO_BASE__</div>
  <div>Página <span class="page"></span> de <span class="topage"></span></div>
</body>
</html>"""


def _config_pdfkit() -> tuple[Any, dict[str, Any]]:
    if platform.system() == "Windows":
        config = pdfkit.configuration(
            wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
        )
        options = {
            "enable-local-file-access": None,
            "encoding": "UTF-8",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-bottom": "25mm",
            "margin-left": "15mm",
            "margin-right": "15mm",
            "disable-smart-shrinking": "",
            "zoom": "1.0",
        }
    else:
        config = pdfkit.configuration(wkhtmltopdf="/usr/bin/wkhtmltopdf")
        options = {
            "enable-local-file-access": None,
            "encoding": "UTF-8",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-bottom": "25mm",
            "margin-left": "10mm",
            "margin-right": "10mm",
            "disable-smart-shrinking": "",
            "zoom": "1.3",
        }
    return config, options


@lru_cache(maxsize=4)
def _wkhtmltopdf_suporta_rodape_nativo(caminho: str) -> bool:
    """Rodapé nativo (footer-html) só funciona com wkhtmltopdf com Qt patched."""
    try:
        saida = subprocess.run(
            [caminho, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    texto = f"{saida.stdout} {saida.stderr}".lower()
    return "with patched qt" in texto


def _caminho_wkhtmltopdf(config: Any) -> str:
    caminho = getattr(config, "wkhtmltopdf", "")
    if isinstance(caminho, bytes):
        caminho = caminho.decode("utf-8", errors="ignore")
    return str(caminho)


def _resolver_arquivo_backend(*partes: str) -> Path:
    candidatos = [
        Path(current_app.root_path) / Path(*partes),
        Path(current_app.root_path).parent / Path(*partes),
    ]
    for caminho in candidatos:
        resolvido = caminho.resolve()
        if resolvido.exists():
            return resolvido
    return candidatos[0].resolve()


def _carregar_logo_base64() -> str | None:
    candidatos = [
        _resolver_arquivo_backend("static", "boi_na_linha", "logo.png"),
        _resolver_arquivo_backend("static", "logo.png"),
        _resolver_arquivo_backend("app", "static", "boi_na_linha", "logo.png"),
    ]
    for img_path in candidatos:
        if img_path.exists() and img_path.is_file():
            return base64.b64encode(img_path.read_bytes()).decode("utf-8")
    return None


def _obter_css_href() -> str:
    css_path = _resolver_arquivo_backend(
        "templates", "boi_na_linha", "relatorio.css"
    )
    if not css_path.exists():
        raise FileNotFoundError(f"CSS não encontrado em: {css_path}")
    return css_path.as_uri()


def _tabela_existe(cursor: sqlite3.Cursor, tabela: str) -> bool:
    row = cursor.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type IN ('table', 'view') AND name = ?
        LIMIT 1
        """,
        (tabela,),
    ).fetchone()
    return row is not None


def _coluna_existe(cursor: sqlite3.Cursor, tabela: str, coluna: str) -> bool:
    if not _tabela_existe(cursor, tabela):
        return False
    rows = cursor.execute(f'PRAGMA table_info("{tabela}")').fetchall()
    return any(str(row[1]) == coluna for row in rows)


def _formatar_doc(doc: str) -> str:
    digitos = "".join(ch for ch in (doc or "") if ch.isdigit())
    if len(digitos) == 11:
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    if len(digitos) == 14:
        return (
            f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/"
            f"{digitos[8:12]}-{digitos[12:]}"
        )
    return doc


def _para_float_seguro(valor: Any, padrao: float = 0.0) -> float:
    try:
        if valor is None or isinstance(valor, bool):
            return padrao
        numero = float(valor)
        return numero if numero == numero else padrao
    except (TypeError, ValueError):
        return padrao


def _montar_rodape_html(data_atual: str, nome_usuario: str, info_base: str) -> str:
    return (
        RODAPE_HTML_TEMPLATE.replace("__DATA_ATUAL__", html_lib.escape(data_atual))
        .replace("__NOME_USUARIO__", html_lib.escape(nome_usuario or ""))
        .replace("__INFO_BASE__", html_lib.escape(info_base))
    )


def gerar_pdf_boi_na_linha(
    *,
    car_estadual: str,
    car_federal: str,
    cnpjcpf: str,
    user_id: Any,
    nome_usuario: str,
    ip_address: str | None,
    user_agent: str | None,
    buscar_produtividade_fn: Callable[
        [sqlite3.Cursor, str | None, str | None], dict[str, Any]
    ],
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]],
    avaliar_distancia_fn: Callable[
        [sqlite3.Cursor, str, str], tuple[dict[str, Any] | None, str | None]
    ],
    processar_trabalho_escravo_fn: Callable[..., dict[str, Any]],
    registrar_auditoria_fn: Callable[..., Any],
    template_name: str = "boi_na_linha/relatorio.html",
):
    numeroesta = (car_estadual or car_federal or "").strip().upper()
    if not numeroesta:
        return (
            "Informe o CAR Estadual ou Federal antes de gerar o relatório.",
            400,
        )

    metadados_gpkg = obter_metadados_gpkg()
    info_base = f"Base de dados atualizada em {metadados_gpkg['data_base']}."
    data_atual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    dados: dict[str, Any] = {}
    resultados: dict[str, Any] = {}
    calculos_relatorio: list[tuple[Any, ...]] = []
    todos_cnpjs: list[str] = []
    trabalho_escravo: list[tuple[Any, ...]] = []
    lista_validacoes_te: list[dict[str, Any]] = []
    reprova_te = False
    reprova_distancia = False

    with get_gpkg_connection() as conn_gpkg:
        conn_gpkg.row_factory = sqlite3.Row
        cur_gpkg = conn_gpkg.cursor()

        cur_gpkg.execute(
            'SELECT * FROM "61010100" WHERE "NUMEROESTA" = ?', (numeroesta,)
        )
        row_imovel = cur_gpkg.fetchone()
        if not row_imovel:
            return ("Nenhum dado encontrado para o CAR informado.", 404)

        dados = dict(row_imovel)
        if car_federal and not dados.get("CODIGO_CAR"):
            dados["CODIGO_CAR"] = car_federal

        cur_gpkg.execute(
            'SELECT * FROM "61019900" WHERE "NUMEROESTA" = ?', (numeroesta,)
        )
        row_coord = cur_gpkg.fetchone()
        if row_coord:
            for chave, valor in dict(row_coord).items():
                dados[f"coordenada_{chave}"] = valor

        # Pendências do CAR de origem (mesmas checagens usadas no destino).
        mensagens = checar_pendencias_car(cur_gpkg, numeroesta, validar_area_fn)

        codigo_car = car_federal or dados.get("CODIGO_CAR")
        resultados["PRODUTIVIDADE"] = [
            buscar_produtividade_fn(cur_gpkg, numeroesta, codigo_car)
        ]

        if user_id is not None:
            with get_db_connection() as conn_val:
                cur_val = conn_val.cursor()

                if _tabela_existe(cur_val, "pesquisas_calculos_distancia"):
                    tem_modulo_dist = _coluna_existe(
                        cur_val, "pesquisas_calculos_distancia", "modulo"
                    )
                    if tem_modulo_dist:
                        cur_val.execute(
                            """
                            SELECT origem, destino, distancia
                            FROM pesquisas_calculos_distancia
                            WHERE user_id = ? AND modulo = ? AND incluir_no_relatorio = 1
                            ORDER BY data_calculo DESC
                            """,
                            (user_id, MODULO_BOI_NA_LINHA),
                        )
                    else:
                        cur_val.execute(
                            """
                            SELECT origem, destino, distancia
                            FROM pesquisas_calculos_distancia
                            WHERE user_id = ? AND incluir_no_relatorio = 1
                            ORDER BY data_calculo DESC
                            """,
                            (user_id,),
                        )

                    for origem, destino, distancia in cur_val.fetchall():
                        # A regra (< 10 km E pendência no destino) fica dentro de
                        # avaliar_distancia_fn; aqui só usamos o resultado.
                        res_dist, erro_dist = avaliar_distancia_fn(
                            cur_gpkg, str(origem), str(destino)
                        )
                        if erro_dist:
                            calculos_relatorio.append(
                                (
                                    origem,
                                    destino,
                                    _para_float_seguro(distancia),
                                    f"⚠ Erro: {erro_dist}",
                                    False,
                                )
                            )
                        elif res_dist:
                            aprovado_dist = bool(res_dist.get("aprovado"))
                            if not aprovado_dist:
                                reprova_distancia = True
                            calculos_relatorio.append(
                                (
                                    origem,
                                    destino,
                                    _para_float_seguro(
                                        res_dist.get("distancia_km", distancia)
                                    ),
                                    str(res_dist.get("status") or ""),
                                    aprovado_dist,
                                )
                            )

                if _tabela_existe(cur_val, "pesquisas_trabalho_escravo"):
                    tem_modulo_pte = _coluna_existe(
                        cur_val, "pesquisas_trabalho_escravo", "modulo"
                    )
                    if tem_modulo_pte:
                        cur_val.execute(
                            """
                            SELECT DISTINCT cnpjcpf
                            FROM pesquisas_trabalho_escravo
                            WHERE user_id = ? AND modulo = ?
                            ORDER BY data_pesquisa DESC
                            """,
                            (user_id, MODULO_BOI_NA_LINHA),
                        )
                    else:
                        cur_val.execute(
                            """
                            SELECT DISTINCT cnpjcpf
                            FROM pesquisas_trabalho_escravo
                            WHERE user_id = ?
                            ORDER BY data_pesquisa DESC
                            """,
                            (user_id,),
                        )

                    todos_cnpjs = [row[0] for row in cur_val.fetchall() if row[0]]
                    cnpj_limpo = "".join(ch for ch in (cnpjcpf or "") if ch.isdigit())
                    if cnpj_limpo and cnpj_limpo not in todos_cnpjs:
                        todos_cnpjs.insert(0, cnpj_limpo)

                    for doc in todos_cnpjs:
                        doc_limpo = "".join(ch for ch in str(doc) if ch.isdigit())
                        res_te = processar_trabalho_escravo_fn(
                            conn_val,
                            user_id=user_id,
                            cnpjcpf_limpo=doc_limpo,
                            modulo=MODULO_BOI_NA_LINHA,
                        )
                        aprovado_te = bool(res_te.get("aprovado", True))
                        msg_te = str(res_te.get("mensagem") or "")
                        lista_validacoes_te.append(
                            {
                                "cnpj": _formatar_doc(doc_limpo or str(doc)),
                                "mensagem": msg_te,
                                "aprovado": aprovado_te,
                            }
                        )
                        if not aprovado_te:
                            reprova_te = True

                    if _tabela_existe(cur_val, "trabalho_escravo"):
                        if tem_modulo_pte:
                            cur_val.execute(
                                """
                                SELECT te.ano_acao_fiscal, te.uf, te.empregador, te.cnpjcpf,
                                       te.estabelecimento, te.trabalhadores_envolvidos,
                                       te.cnae, te.decisao_procedencia, te.inclusao_cadastro
                                FROM trabalho_escravo te
                                JOIN pesquisas_trabalho_escravo pte
                                  ON pte.cnpjcpf = REPLACE(
                                    REPLACE(REPLACE(te.cnpjcpf, '.', ''), '-', ''), '/', ''
                                  )
                                WHERE pte.user_id = ? AND pte.modulo = ?
                                ORDER BY pte.data_pesquisa DESC
                                LIMIT 10
                                """,
                                (user_id, MODULO_BOI_NA_LINHA),
                            )
                        else:
                            cur_val.execute(
                                """
                                SELECT te.ano_acao_fiscal, te.uf, te.empregador, te.cnpjcpf,
                                       te.estabelecimento, te.trabalhadores_envolvidos,
                                       te.cnae, te.decisao_procedencia, te.inclusao_cadastro
                                FROM trabalho_escravo te
                                JOIN pesquisas_trabalho_escravo pte
                                  ON pte.cnpjcpf = REPLACE(
                                    REPLACE(REPLACE(te.cnpjcpf, '.', ''), '-', ''), '/', ''
                                  )
                                WHERE pte.user_id = ?
                                ORDER BY pte.data_pesquisa DESC
                                LIMIT 10
                                """,
                                (user_id,),
                            )
                        trabalho_escravo = cur_val.fetchall()

        # Restrições que também reprovam o fornecedor (distância e trabalho escravo).
        # Entram na mesma consolidação das demais validações.
        restricoes: dict[str, str] = {}
        if reprova_distancia:
            restricoes["mensagem_distancia"] = (
                "✖ REPROVADO na validação de distância"
            )
        if reprova_te:
            restricoes["mensagem_restricao_te"] = (
                "✖ REPROVADO - Restrição por trabalho escravo"
            )

        dados.update(mensagens)
        dados["status_geral"] = consolidar_status_geral({**mensagens, **restricoes})

    img_base64 = _carregar_logo_base64()
    imagem_html = (
        f'<img src="data:image/png;base64,{img_base64}" alt="Logo">'
        if img_base64
        else ""
    )
    css_href = _obter_css_href()
    is_linux = platform.system() == "Linux"
    pdf_config, pdf_options = _config_pdfkit()

    # Rodapé nativo (todas as páginas) só com wkhtmltopdf patched.
    # Caso contrário, usa o rodapé "fixed" dentro do HTML como alternativa.
    rodape_nativo = _wkhtmltopdf_suporta_rodape_nativo(
        _caminho_wkhtmltopdf(pdf_config)
    )

    html = render_template(
        template_name,
        css_href=css_href,
        imagem_base64=imagem_html,
        dados=dados,
        data_atual=data_atual,
        info_base=info_base,
        nome_usuario=nome_usuario,
        is_linux=is_linux,
        calculos_relatorio=calculos_relatorio,
        incluir_no_relatorio=len(calculos_relatorio) > 0,
        trabalho_escravo=trabalho_escravo,
        lista_validacoes_trabalho_escravo=lista_validacoes_te,
        cnpjcpf=cnpjcpf,
        resultados=resultados,
        usar_rodape_no_html=not rodape_nativo,
    )

    footer_path: Path | None = None
    try:
        options_final = dict(pdf_options)
        if rodape_nativo:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".html", encoding="utf-8", delete=False
            ) as tmp_footer:
                tmp_footer.write(
                    _montar_rodape_html(data_atual, nome_usuario, info_base)
                )
                footer_path = Path(tmp_footer.name)

            options_final["footer-html"] = str(footer_path)
            options_final["footer-spacing"] = "4"

        pdf_bytes = pdfkit.from_string(
            html, False, configuration=pdf_config, options=options_final
        )
    finally:
        if footer_path and footer_path.exists():
            try:
                footer_path.unlink()
            except OSError:
                pass

    registrar_auditoria_fn(
        user_id=user_id,
        modulo=MODULO_BOI_NA_LINHA,
        acao="GERAR_RELATORIO_PDF_BOI_NA_LINHA",
        status_geral="REPROVADO"
        if "REPROVADO" in str(dados.get("status_geral") or "").upper()
        else "APROVADO",
        detalhes={
            "car_estadual": car_estadual or numeroesta,
            "car_federal": car_federal or dados.get("CODIGO_CAR"),
            "cnpjcpf": todos_cnpjs,
            "fazendas_destino": [d for _, d, *_ in calculos_relatorio],
            "status_geral": dados.get("status_geral"),
            "arquivo_gpkg": metadados_gpkg["arquivo"],
            "data_base": metadados_gpkg["data_base"],
        },
        ip_address=ip_address,
        user_agent=user_agent,
    )

    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = (
        "inline; filename=relatorio_boi_na_linha.pdf"
    )
    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, max-age=0"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response