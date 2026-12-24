# backend/routes/mapa_modulos/routes.py
"""Endpoints HTTP internos do módulo Mapa de Módulos (Master)."""

from __future__ import annotations

from flask import Blueprint, current_app

from backend.middlewares.auth_middleware import get_current_user, login_required
from backend.routes.mapa_modulos.service import (
    obter_mapa_modulos_service,
    regenerar_mapa_modulos_service,
    usuario_eh_master,
)
from backend.utils.responses import api_erro, api_ok

mapa_modulos_bp = Blueprint("mapa_modulos", __name__)


def _pode_regenerar_mapa() -> tuple[bool, bool]:
    """Retorna (permitir_em_producao, is_debug) a partir da config Flask."""
    permitir_prod = bool(current_app.config.get("SAFA_ALLOW_MAPA_REGENERATE", False))
    return permitir_prod, bool(current_app.debug)


@mapa_modulos_bp.get("/mapa-modulos")
@login_required
def obter_mapa_modulos():
    """Retorna o manifesto gerado de módulos exclusivamente para perfil master."""
    usuario = get_current_user()
    if not usuario_eh_master(usuario):
        return api_erro("Acesso restrito ao perfil master.", status=403)

    permitir_prod, is_debug = _pode_regenerar_mapa()
    ok, data, erro, status_http = obter_mapa_modulos_service(
        pode_regenerar=bool(is_debug or permitir_prod)
    )
    if not ok:
        if status_http >= 500:
            current_app.logger.error("Erro ao obter mapa de módulos: %s", erro)
        return api_erro(erro or "Falha ao carregar mapa.", status=status_http)

    return api_ok(data=data, message="Mapa de módulos carregado.")


@mapa_modulos_bp.post("/mapa-modulos/regenerar")
@login_required
def regenerar_mapa_modulos():
    """Regenera o module-map.json sob demanda (master + dev/flag explícita)."""
    usuario = get_current_user()
    if not usuario_eh_master(usuario):
        return api_erro("Acesso restrito ao perfil master.", status=403)

    permitir_prod, is_debug = _pode_regenerar_mapa()
    ok, data, erro, status_http = regenerar_mapa_modulos_service(
        permitir_em_producao=permitir_prod,
        is_debug=is_debug,
    )
    if not ok:
        if status_http >= 500:
            current_app.logger.error("Erro ao regenerar mapa de módulos: %s", erro)
        return api_erro(erro or "Falha ao regenerar mapa.", status=status_http)

    return api_ok(data=data, message="Mapa de módulos regenerado com sucesso.")