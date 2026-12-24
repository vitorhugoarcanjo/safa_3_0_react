# backend/routes/car_automatico/service.py
"""Serviços do CAR Automático (CRUD, importação, config e reexportação de envio)."""

from __future__ import annotations

import csv
from io import BytesIO
import logging
import sqlite3
import time
from typing import Any

from openpyxl import Workbook, load_workbook

from backend.routes.car_automatico.envio.dispatch import (
    _auditar as _registrar_auditoria_car,
    _car_elegivel_envio_automatico,
    _to_int as _to_int_or_none,
    executar_envio_car,
    executar_envio_lote_cars,
    iniciar_scheduler_car_automatico,
    processar_envios_automaticos_service,
)
from backend.routes.car_automatico.formatters import (
    formatar_car_row,
    formatar_config_row,
    formatar_smtp_row,
)
from backend.routes.car_automatico.queries import (
    alternar_ativo_car_db,
    alternar_lote_cars_db,
    atualizar_car_db,
    buscar_car_por_id_db,
    excluir_car_db,
    excluir_lote_cars_db,
    inserir_car_db,
    listar_cars_db,
    obter_configuracao_usuario_db,
    obter_smtp_db,
    salvar_configuracao_usuario_db,
    salvar_smtp_db,
    verificar_car_duplicado_db,
)
from backend.routes.car_automatico.validators import (
    parse_flag_bool,
    validar_payload_cadastro_car,
    validar_payload_configuracao,
)
from backend.utils.database.db_gpkg import get_gpkg_connection, obter_metadados_gpkg

logger = logging.getLogger(__name__)


def _erro_sqlite_legivel(exc: sqlite3.Error, contexto: str) -> tuple[int, dict[str, Any]]:
    logger.exception("Falha SQLite em %s: %s", contexto, exc)
    return 500, {
        "erro": f"Erro de banco de dados ({contexto}): {exc}",
        "detalhe_tecnico": str(exc),
    }


def _obter_flag_planilha(
    norm: dict[str, Any], chaves: tuple[str, ...], padrao: int
) -> int:
    for chave in chaves:
        if chave in norm:
            valor = norm[chave]
            if valor is not None and str(valor).strip() != "":
                return parse_flag_bool(valor, padrao)
    return padrao


def listar_cars_service(
    *,
    usuario_id: Any,
    ver_todos: bool = False,
    busca: str | None = None,
    status: str | None = None,
    status_envio: str | None = None,
) -> dict[str, Any]:
    rows = listar_cars_db(
        usuario_id=usuario_id,
        ver_todos=ver_todos,
        busca=busca,
        status=status,
        status_envio=status_envio,
    )
    cars = [formatar_car_row(r) for r in rows]
    return {"cars": cars, "total": len(cars)}


def buscar_car_service(
    *,
    car_id: int,
    usuario_id: Any,
    ver_todos: bool = False,
) -> tuple[int, dict[str, Any]]:
    row = buscar_car_por_id_db(car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos)
    if not row:
        return 404, {"erro": "CAR não encontrado."}
    formatado = formatar_car_row(row)
    return 200, {"car": formatado, **formatado}


def cadastrar_car_service(
    *,
    usuario_id: Any,
    nome_usuario: str,
    payload: dict[str, Any],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    cfg = obter_configuracao_usuario_db(usuario_id) or {}
    valido, erro, dados = validar_payload_cadastro_car(
        payload,
        email_padrao_fallback=cfg.get("email_padrao"),
    )
    if not valido:
        return 400, {"erro": erro}

    if verificar_car_duplicado_db(
        usuario_id=usuario_id, car_estadual=dados["car_estadual"]
    ):
        return 409, {"erro": f"O CAR {dados['car_estadual']} já está cadastrado."}

    try:
        novo_id = inserir_car_db(usuario_id=usuario_id, dados=dados)
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "cadastrar_car")

    _registrar_auditoria_car(
        acao="cadastrar_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        car_estadual=dados["car_estadual"],
        detalhes={"id": novo_id, "email_destino": dados["email_destino"]},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 201, {"id": novo_id, "mensagem": "CAR cadastrado com sucesso!"}


def editar_car_service(
    *,
    car_id: int,
    usuario_id: Any,
    nome_usuario: str,
    payload: dict[str, Any],
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    existente = buscar_car_por_id_db(
        car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos
    )
    if not existente:
        return 404, {"erro": "CAR não encontrado."}

    dono_id = existente["usuario_id"]
    cfg = obter_configuracao_usuario_db(dono_id) or {}
    merged = {**existente, **payload}
    valido, erro, dados = validar_payload_cadastro_car(
        merged,
        email_padrao_fallback=cfg.get("email_padrao"),
    )
    if not valido:
        return 400, {"erro": erro}

    if verificar_car_duplicado_db(
        usuario_id=dono_id,
        car_estadual=dados["car_estadual"],
        ignorar_id=car_id,
    ):
        return 409, {
            "erro": f"Já existe outro registro com o CAR {dados['car_estadual']}."
        }

    try:
        atualizar_car_db(car_id=car_id, dados=dados)
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "editar_car")

    _registrar_auditoria_car(
        acao="editar_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        car_estadual=dados["car_estadual"],
        detalhes={"id": car_id},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {"id": car_id, "mensagem": "CAR atualizado com sucesso!"}


def alternar_ativo_car_service(
    *,
    car_id: int,
    usuario_id: Any,
    nome_usuario: str,
    ativo: bool | None = None,
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    existente = buscar_car_por_id_db(
        car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos
    )
    if not existente:
        return 404, {"erro": "CAR não encontrado."}

    novo_ativo = (
        (1 if ativo else 0)
        if ativo is not None
        else (0 if int(existente.get("ativo") or 0) == 1 else 1)
    )
    try:
        alternar_ativo_car_db(car_id=car_id, ativo=novo_ativo)
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "alternar_ativo_car")

    _registrar_auditoria_car(
        acao="alternar_ativo_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        car_estadual=existente.get("car_estadual") or "",
        detalhes={"id": car_id, "ativo": novo_ativo},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {
        "id": car_id,
        "ativo": novo_ativo,
        "mensagem": "Status atualizado com sucesso!",
    }


def alternar_lote_cars_service(
    *,
    ids: list[int],
    acao: str,
    usuario_id: Any,
    nome_usuario: str,
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    acao_limpa = (acao or "").strip().lower()
    if acao_limpa not in ("ativar", "inativar"):
        return 400, {"erro": "Ação de lote inválida. Use 'ativar' ou 'inativar'."}
    if not ids:
        return 400, {"erro": "Nenhum CAR selecionado."}

    novo_ativo = 1 if acao_limpa == "ativar" else 0
    try:
        alterados = alternar_lote_cars_db(
            ids=ids,
            ativo=novo_ativo,
            usuario_id=usuario_id,
            ver_todos=ver_todos,
        )
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, f"lote_{acao_limpa}_car")

    _registrar_auditoria_car(
        acao=f"lote_{acao_limpa}_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        detalhes={"ids": ids, "alterados": alterados, "ativo": novo_ativo},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {
        "alterados": alterados,
        "ativo": novo_ativo,
        "mensagem": f"{alterados} CAR(s) processado(s) com sucesso!",
    }


def excluir_car_service(
    *,
    car_id: int,
    usuario_id: Any,
    nome_usuario: str,
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    existente = buscar_car_por_id_db(
        car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos
    )
    if not existente:
        return 404, {"erro": "CAR não encontrado."}

    try:
        excluiu = excluir_car_db(car_id=car_id)
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "excluir_car")

    if not excluiu:
        return 404, {"erro": "CAR não encontrado ou já removido."}

    _registrar_auditoria_car(
        acao="excluir_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        car_estadual=existente.get("car_estadual") or "",
        detalhes={"id": car_id},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {"id": car_id, "mensagem": "CAR excluído com sucesso!"}


def excluir_cars_lote_service(
    *,
    ids: list[int],
    usuario_id: Any,
    nome_usuario: str,
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    ids_validos = [int(i) for i in (ids or []) if str(i).isdigit()]
    if not ids_validos:
        return 400, {"erro": "Nenhum CAR selecionado para exclusão."}

    try:
        excluidos, ids_removidos = excluir_lote_cars_db(
            ids=ids_validos,
            usuario_id=usuario_id,
            ver_todos=ver_todos,
        )
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "excluir_lote_car")

    _registrar_auditoria_car(
        acao="excluir_lote_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        detalhes={"ids": ids_removidos, "excluidos": excluidos},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {
        "excluidos": excluidos,
        "ids": ids_removidos,
        "mensagem": f"{excluidos} CAR(s) excluído(s) com sucesso!",
    }


def gerar_modelo_xlsx_bytes() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "CAR_Automatico"
    ws.append([
        "CAR Estadual",
        "CAR Federal",
        "Proprietario",
        "E-mail Destino",
        "Boi na Linha",
        "Protocolo PRIMI",
        "Monitoramento",
    ])
    ws.append(
        ["MT75801/2018", "5101234567890", "João Silva", "joao@email.com", 1, 1, 0]
    )
    ws.append(["MT164909/2019", "", "Maria Souza", "maria@email.com", 1, 0, 0])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _ler_linhas_planilha(filename: str, file_bytes: bytes) -> list[dict[str, Any]]:
    nome = (filename or "").lower()
    if nome.endswith(".csv"):
        texto = file_bytes.decode("utf-8-sig", errors="replace")
        linhas_texto = texto.splitlines()
        if not linhas_texto:
            return []
        delimitador = ";" if ";" in linhas_texto[0] else ","
        reader = csv.DictReader(linhas_texto, delimiter=delimitador)
        return [dict(r) for r in reader]

    wb = load_workbook(filename=BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not rows:
        return []
    cabecalhos = [str(c or "").strip().lower() for c in rows[0]]
    resultado: list[dict[str, Any]] = []
    for r in rows[1:]:
        if not r or all(v is None or str(v).strip() == "" for v in r):
            continue
        resultado.append(
            {cabecalhos[i]: r[i] for i in range(min(len(cabecalhos), len(r)))}
        )
    return resultado


def importar_cars_lote_service(
    *,
    usuario_id: Any,
    nome_usuario: str,
    filename: str,
    file_bytes: bytes,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    if not file_bytes:
        return 400, {"erro": "Arquivo vazio ou não enviado."}

    try:
        brutas = _ler_linhas_planilha(filename, file_bytes)
    except Exception as exc:
        logger.exception(
            "Falha ao ler planilha %s na importação em lote: %s", filename, exc
        )
        return 400, {"erro": f"Não foi possível ler a planilha: {exc}"}

    cfg = obter_configuracao_usuario_db(usuario_id) or {}
    email_padrao = cfg.get("email_padrao")

    importados = 0
    ignorados_duplicados = 0
    ignorados_invalidos = 0

    for _idx, row in enumerate(brutas, start=2):
        try:
            norm = {str(k or "").strip().lower(): v for k, v in row.items()}
            payload = {
                "car_estadual": norm.get("car estadual")
                or norm.get("car_estadual")
                or norm.get("car"),
                "car_federal": norm.get("car federal") or norm.get("car_federal"),
                "nome_proprietario": (
                    norm.get("proprietario")
                    or norm.get("proprietário")
                    or norm.get("nome_proprietario")
                ),
                "email_destino": (
                    norm.get("e-mail destino")
                    or norm.get("email destino")
                    or norm.get("email_destino")
                    or norm.get("email")
                ),
                "consultar_tela_3": _obter_flag_planilha(
                    norm,
                    ("boi na linha", "programa boi na linha", "consultar_tela_3"),
                    1,
                ),
                "consultar_primi": _obter_flag_planilha(
                    norm,
                    ("protocolo primi", "primi", "consultar_primi"),
                    0,
                ),
                "consultar_monitoramento": _obter_flag_planilha(
                    norm,
                    ("monitoramento", "consultar_monitoramento"),
                    0,
                ),
                "ativo": 1,
                "enviar_auto": 1,
            }

            valido, _erro, dados = validar_payload_cadastro_car(
                payload,
                email_padrao_fallback=email_padrao,
            )
            if not valido:
                ignorados_invalidos += 1
                continue

            if verificar_car_duplicado_db(
                usuario_id=usuario_id, car_estadual=dados["car_estadual"]
            ):
                ignorados_duplicados += 1
                continue

            inserir_car_db(usuario_id=usuario_id, dados=dados)
            importados += 1

            if importados % 25 == 0:
                time.sleep(0.05)
        except Exception:
            ignorados_invalidos += 1

    resumo = {
        "total_lidas": len(brutas),
        "importados": importados,
        "ignorados_duplicados": ignorados_duplicados,
        "ignorados_invalidos": ignorados_invalidos,
        "mensagem": (
            f"Importação concluída: {importados} importado(s), "
            f"{ignorados_duplicados} duplicado(s), {ignorados_invalidos} inválido(s)."
        ),
    }
    _registrar_auditoria_car(
        acao="importar_lote_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        detalhes={**resumo, "arquivo": filename},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, resumo


def obter_configuracao_service(
    usuario_id: Any, *, pode_smtp: bool = False
) -> dict[str, Any]:
    cfg = formatar_config_row(obter_configuracao_usuario_db(usuario_id))
    resultado: dict[str, Any] = {
        "config": cfg,
        "email_padrao": cfg["email_padrao"],
    }
    if pode_smtp:
        resultado["smtp"] = formatar_smtp_row(
            obter_smtp_db(None) or obter_smtp_db(usuario_id)
        )
    return resultado


def salvar_configuracao_service(
    *,
    usuario_id: Any,
    nome_usuario: str,
    payload: dict[str, Any],
    pode_smtp: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[int, dict[str, Any]]:
    valido, erro, dados_cfg = validar_payload_configuracao(payload)
    if not valido:
        return 400, {"erro": erro}

    try:
        salvar_configuracao_usuario_db(usuario_id, dados_cfg)

        campos_smtp = {
            "smtp_server",
            "smtp_port",
            "smtp_email",
            "smtp_password",
            "smtp_enabled",
        }
        if pode_smtp and any(k in payload for k in campos_smtp):
            servidor = str(payload.get("smtp_server") or "smtp.gmail.com").strip()
            try:
                porta = int(payload.get("smtp_port") or 587)
            except (TypeError, ValueError):
                porta = 587
            email_smtp = str(payload.get("smtp_email") or "").strip().lower()
            senha_smtp = payload.get("smtp_password")
            enabled_smtp = parse_flag_bool(payload.get("smtp_enabled"), 1)
            salvar_smtp_db(
                usuario_id=None,
                smtp_server=servidor,
                smtp_port=porta,
                smtp_email=email_smtp,
                smtp_password=str(senha_smtp) if senha_smtp is not None else None,
                smtp_enabled=enabled_smtp,
            )
    except sqlite3.Error as exc:
        return _erro_sqlite_legivel(exc, "salvar_configuracao")

    _registrar_auditoria_car(
        acao="salvar_configuracao",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        detalhes={
            "frequencia_envio": dados_cfg["frequencia_envio"],
            "enviar_auto": dados_cfg["enviar_auto"],
        },
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return 200, {"mensagem": "Configurações salvas com sucesso!"}


def avaliar_modo_simplificado_car(
    car_estadual: str, car_federal: str | None = None
) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    try:
        meta = obter_metadados_gpkg()
    except Exception:
        meta = {}

    car_est = (car_estadual or "").strip().upper()
    car_fed = (car_federal or "").strip().upper()
    encontrado_gpkg = False

    if car_est or car_fed:
        try:
            with get_gpkg_connection() as conn:
                cur = conn.cursor()
                try:
                    cur.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' LIMIT 1"
                    )
                    encontrado_gpkg = cur.fetchone() is not None
                finally:
                    cur.close()
        except Exception:
            encontrado_gpkg = False

    return {
        "modo": "simplificado",
        "car_estadual": car_est,
        "car_federal": car_fed,
        "base_gpkg_disponivel": encontrado_gpkg,
        "metadados_gpkg": meta,
    }