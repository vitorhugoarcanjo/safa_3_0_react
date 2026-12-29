# backend\routes\usuarios\routes.py
from flask import Blueprint, jsonify, request, session
from .service import (
    criar_usuario_service,
    editar_usuario_service,
    excluir_usuario_service,
    listar_usuarios_service,
    reativar_usuario_service,
)

usuarios_bp = Blueprint("usuarios", __name__)


def _usuario_sessao() -> dict | None:
    user = session.get("user")
    return user if isinstance(user, dict) else None


@usuarios_bp.get("/")
def listar():
    actor = _usuario_sessao()
    if not actor:
        return jsonify({"ok": False, "error": "Não autenticado."}), 401

    filtro_tipo = request.args.get("tipo", "")
    busca = request.args.get("busca", "")
    car_auto = request.args.get("car_auto", "")
    status_filtro = request.args.get("status", "ativo")
    presenca_filtro = request.args.get("presenca", "")

    payload, status = listar_usuarios_service(
        actor,
        filtro_tipo=filtro_tipo,
        busca=busca,
        car_auto=car_auto,
        status=status_filtro,
        presenca=presenca_filtro,
    )
    return jsonify(payload), status


@usuarios_bp.post("/")
def criar():
    actor = _usuario_sessao()
    if not actor:
        return jsonify({"ok": False, "error": "Não autenticado."}), 401

    data = request.get_json(silent=True) or {}
    payload, status = criar_usuario_service(actor, data)
    return jsonify(payload), status


@usuarios_bp.put("/<int:user_id>")
def editar(user_id: int):
    actor = _usuario_sessao()
    if not actor:
        return jsonify({"ok": False, "error": "Não autenticado."}), 401

    data = request.get_json(silent=True) or {}
    payload, status = editar_usuario_service(actor, user_id, data)
    return jsonify(payload), status


@usuarios_bp.delete("/<int:user_id>")
def excluir(user_id: int):
    actor = _usuario_sessao()
    if not actor:
        return jsonify({"ok": False, "error": "Não autenticado."}), 401

    payload, status = excluir_usuario_service(actor, user_id)
    return jsonify(payload), status

@usuarios_bp.patch("/<int:user_id>/reativar")
def reativar(user_id: int):
    actor = _usuario_sessao()
    if not actor:
        return jsonify({"ok": False, "error": "Não autenticado."}), 401

    payload, status = reativar_usuario_service(actor, user_id)
    return jsonify(payload), status