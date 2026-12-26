# backend/routes/auditoria/routes.py
"""Endpoints HTTP da tela geral de Auditoria."""

from flask import Blueprint, request

from backend.middlewares.auth_middleware import get_current_user, roles_required
from backend.routes.auditoria.service import listar_auditoria_geral
from backend.routes.auditoria.validators import (
    validar_filtro_user_id,
    validar_limite,
    validar_somente_consultas,
)
from backend.utils.responses import api_erro, api_ok

auditoria_bp = Blueprint("auditoria", __name__)


@auditoria_bp.get("/")
@roles_required("master", "gerente")
def consultar_auditoria():
    """Retorna registros de auditoria para master e gerente."""
    user = get_current_user() or {}
    valido_user, filtro_user_id, erro_user = validar_filtro_user_id(request.args.get("user_id"))
    if not valido_user:
        return api_erro(erro_user or "Filtro inválido.", status=400)

    limite = validar_limite(request.args.get("limite", type=int))
    resultado = listar_auditoria_geral(
        user_id=int(user["id"]),
        user_tipo=str(user.get("tipo") or ""),
        filtro_modulo=request.args.get("modulo"),
        filtro_user_id=filtro_user_id,
        busca=request.args.get("busca"),
        limite=limite,
        somente_consultas=validar_somente_consultas(
            request.args.get("somente_consultas")
        ),
    )
    return api_ok(data=resultado)