# backend/routes/car_automatico/routes.py
"""Endpoints HTTP do módulo CAR Automático (compatíveis com front e API JSON)."""

from __future__ import annotations

from functools import wraps
from io import BytesIO
import json
import logging
from typing import Any, Callable

from flask import Blueprint, jsonify, request, send_file

from backend.middlewares.auth_middleware import get_current_user, login_required
from backend.routes.car_automatico.service import (
    alternar_ativo_car_service,
    alternar_lote_cars_service,
    avaliar_modo_simplificado_car,
    buscar_car_service,
    cadastrar_car_service,
    editar_car_service,
    executar_envio_car,
    executar_envio_lote_cars,
    excluir_car_service,
    excluir_cars_lote_service,
    gerar_modelo_xlsx_bytes,
    importar_cars_lote_service,
    listar_cars_service,
    obter_configuracao_service,
    processar_envios_automaticos_service,
    salvar_configuracao_service,
)
from backend.routes.car_automatico.validators import (
    usuario_pode_ver_todos_registros,
    usuario_tem_acesso_car_automatico,
)

logger = logging.getLogger(__name__)
car_automatico_bp = Blueprint("car_automatico", __name__)


def _extrair_payload() -> dict[str, Any]:
    json_data = request.get_json(silent=True)
    if isinstance(json_data, dict):
        dados = dict(json_data)
    else:
        dados = {}

    if request.form:
        # Em formulários HTML, checkboxes não marcados não vêm em request.form;
        # mantém chaves já enviadas e adiciona campos de form ausentes.
        for k, v in request.form.items():
            if k not in dados:
                dados[k] = v
    return dados


def _nome_usuario(user: dict[str, Any]) -> str:
    return str(user.get("name") or user.get("login_id") or user.get("id") or "usuario")


def _json_ok(data: dict[str, Any] | None = None, status: int = 200):
    payload: dict[str, Any] = {"status": "success", "success": True}
    if data:
        payload.update(data)
        payload["data"] = data
    return jsonify(payload), status


def _json_erro(mensagem: str, status: int = 400, extra: dict[str, Any] | None = None):
    payload: dict[str, Any] = {
        "status": "error",
        "success": False,
        "message": mensagem,
        "error": mensagem,
    }
    if extra:
        payload.update(extra)
    return jsonify(payload), status


def _requer_acesso_car_auto(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    @login_required
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        user = get_current_user() or {}
        if not usuario_tem_acesso_car_automatico(user):
            return _json_erro("Acesso negado ao CAR Automático.", status=403)
        return fn(*args, **kwargs)

    return wrapper


@car_automatico_bp.get("/cars")
@car_automatico_bp.get("/listar_cars_json")
@_requer_acesso_car_auto
def listar_cars():
    user = get_current_user() or {}
    data = listar_cars_service(
        usuario_id=user["id"],
        ver_todos=usuario_pode_ver_todos_registros(user),
        busca=request.args.get("busca"),
        status=request.args.get("status"),
        status_envio=request.args.get("status_envio"),
    )
    return _json_ok(data=data)


@car_automatico_bp.get("/cars/<int:car_id>")
@car_automatico_bp.get("/buscar_car/<int:car_id>")
@_requer_acesso_car_auto
def buscar_car(car_id: int):
    user = get_current_user() or {}
    status, data = buscar_car_service(
        car_id=car_id,
        usuario_id=user["id"],
        ver_todos=usuario_pode_ver_todos_registros(user),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "CAR não encontrado.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.post("/cars")
@car_automatico_bp.post("/cadastrar_car")
@_requer_acesso_car_auto
def cadastrar_car():
    user = get_current_user() or {}
    payload = _extrair_payload()
    status, data = cadastrar_car_service(
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        payload=payload,
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro ao cadastrar CAR.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.put("/cars/<int:car_id>")
@car_automatico_bp.post("/cars/<int:car_id>")
@car_automatico_bp.post("/editar_car/<int:car_id>")
@_requer_acesso_car_auto
def editar_car(car_id: int):
    user = get_current_user() or {}
    payload = _extrair_payload()
    status, data = editar_car_service(
        car_id=car_id,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        payload=payload,
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro ao editar CAR.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.patch("/cars/<int:car_id>/ativo")
@car_automatico_bp.post("/alternar_car/<int:car_id>")
@_requer_acesso_car_auto
def alternar_ativo_car(car_id: int):
    user = get_current_user() or {}
    payload = _extrair_payload()
    ativo_val = payload["ativo"] if "ativo" in payload else None
    ativo_bool = (
        None
        if ativo_val is None
        else str(ativo_val).strip().lower() in ("1", "true", "sim", "ativo")
    )

    status, data = alternar_ativo_car_service(
        car_id=car_id,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ativo=ativo_bool,
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro ao alterar status.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.post("/cars/alternar-lote")
@car_automatico_bp.post("/alternar_lote")
@_requer_acesso_car_auto
def alternar_lote():
    user = get_current_user() or {}
    payload = _extrair_payload()
    ids_raw = payload.get("ids") or []
    ids = [int(i) for i in ids_raw if str(i).isdigit()]
    acao = str(payload.get("acao") or "").strip().lower()

    status, data = alternar_lote_cars_service(
        ids=ids,
        acao=acao,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro na ação em lote.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.delete("/cars/<int:car_id>")
@car_automatico_bp.post("/excluir_car/<int:car_id>")
@_requer_acesso_car_auto
def excluir_car(car_id: int):
    user = get_current_user() or {}
    status, data = excluir_car_service(
        car_id=car_id,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(
            data.get("erro") or "Erro ao excluir CAR.",
            status=status,
            extra={"detalhe_tecnico": data.get("detalhe_tecnico")}
            if data.get("detalhe_tecnico")
            else None,
        )
    return _json_ok(data=data, status=status)


@car_automatico_bp.post("/cars/excluir-lote")
@car_automatico_bp.post("/excluir_lote")
@_requer_acesso_car_auto
def excluir_cars_lote():
    user = get_current_user() or {}
    payload = _extrair_payload()
    ids_raw = payload.get("ids") or []
    if isinstance(ids_raw, str):
        try:
            ids_raw = json.loads(ids_raw)
        except Exception:
            ids_raw = [x.strip() for x in ids_raw.split(",") if x.strip()]
    ids = [int(i) for i in (ids_raw or []) if str(i).isdigit()]

    status, data = excluir_cars_lote_service(
        ids=ids,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(
            data.get("erro") or "Erro na exclusão em lote.",
            status=status,
            extra={"detalhe_tecnico": data.get("detalhe_tecnico")}
            if data.get("detalhe_tecnico")
            else None,
        )
    return _json_ok(data=data, status=status)


@car_automatico_bp.get("/modelo-xlsx")
@car_automatico_bp.get("/baixar_modelo")
@_requer_acesso_car_auto
def baixar_modelo():
    conteudo = gerar_modelo_xlsx_bytes()
    return send_file(
        BytesIO(conteudo),
        as_attachment=True,
        download_name="modelo_car_automatico.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@car_automatico_bp.post("/cars/importar-lote")
@car_automatico_bp.post("/importar")
@car_automatico_bp.post("/cadastrar_lote")
@_requer_acesso_car_auto
def importar_lote():
    user = get_current_user() or {}
    arquivo = request.files.get("file") or request.files.get("arquivo")
    if not arquivo:
        return _json_erro("Selecione um arquivo (.xlsx, .xls ou .csv).", status=400)

    status, data = importar_cars_lote_service(
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        filename=arquivo.filename or "",
        file_bytes=arquivo.read(),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro na importação.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.get("/configuracoes")
@car_automatico_bp.get("/buscar_email_padrao")
@_requer_acesso_car_auto
def obter_configuracoes():
    user = get_current_user() or {}
    data = obter_configuracao_service(
        user["id"],
        pode_smtp=usuario_pode_ver_todos_registros(user),
    )
    return _json_ok(data=data)


@car_automatico_bp.put("/configuracoes")
@car_automatico_bp.post("/configuracoes")
@car_automatico_bp.post("/salvar_config")
@_requer_acesso_car_auto
def salvar_configuracoes():
    user = get_current_user() or {}
    payload = _extrair_payload()
    status, data = salvar_configuracao_service(
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        payload=payload,
        pode_smtp=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if status >= 400:
        return _json_erro(data.get("erro") or "Erro ao salvar configurações.", status=status)
    return _json_ok(data=data, status=status)


@car_automatico_bp.post("/simplificado")
@_requer_acesso_car_auto
def modo_simplificado():
    payload = _extrair_payload()
    resumo = avaliar_modo_simplificado_car(
        car_estadual=str(payload.get("car_estadual") or ""),
        car_federal=payload.get("car_federal"),
    )
    return _json_ok(data=resumo)


@car_automatico_bp.post("/cars/<int:car_id>/executar")
@car_automatico_bp.post("/enviar_manual/<int:car_id>")
@_requer_acesso_car_auto
def enviar_manual(car_id: int):
    user = get_current_user() or {}
    res = executar_envio_car(
        car_id=car_id,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    if not res.get("ok"):
        return _json_erro(res.get("mensagem") or "Falha no envio.", status=400, extra=res)
    return _json_ok(data=res)


@car_automatico_bp.post("/cars/executar-lote")
@car_automatico_bp.post("/enviar_manual_lote")
@_requer_acesso_car_auto
def enviar_manual_lote():
    user = get_current_user() or {}
    payload = _extrair_payload()
    ids_raw = payload.get("ids") or []
    ids = [int(i) for i in ids_raw if str(i).isdigit()]
    if not ids:
        return _json_erro("Selecione pelo menos um CAR para enviar.", status=400)

    res = executar_envio_lote_cars(
        ids=ids,
        usuario_id=user["id"],
        nome_usuario=_nome_usuario(user),
        ver_todos=usuario_pode_ver_todos_registros(user),
        ip_address=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )
    return _json_ok(data=res)


@car_automatico_bp.post("/cars/executar-automaticos")
@car_automatico_bp.post("/processar_automaticos")
@_requer_acesso_car_auto
def executar_automaticos():
    user = get_current_user() or {}
    ver_todos = usuario_pode_ver_todos_registros(user)
    res = processar_envios_automaticos_service(
        usuario_id=None if ver_todos else user["id"],
        ver_todos=ver_todos,
    )
    return _json_ok(data=res)