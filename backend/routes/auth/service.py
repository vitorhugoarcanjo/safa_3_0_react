# backend/routes/auth/service.py
"""Regras de negócio de autenticação e sessão do SAFA."""

import sqlite3

from flask import current_app
from werkzeug.security import check_password_hash

from backend.routes.auth.presenca import agora_local_str, limpar_throttle_usuario
from backend.routes.auth.queries import (
    buscar_status_presenca,
    buscar_usuario_por_login_id,
    marcar_login_presenca,
    marcar_logout_presenca,
    marcar_presenca_online,
)

############################################
# --- Validação de credenciais ---
############################################


def autenticar_usuario(login_id: str, senha: str) -> tuple[bool, dict | None, str | None]:
    """Valida login_id e senha e retorna (sucesso, dados_sessao, mensagem_erro)."""
    login_limpo = (login_id or "").strip()
    senha_bruta = senha or ""

    if not login_limpo or not senha_bruta:
        return False, None, "Informe Login ID e senha."

    usuario = buscar_usuario_por_login_id(login_limpo)
    if not usuario or not check_password_hash(usuario["password_hash"], senha_bruta):
        return False, None, "Login ou senha inválidos."

    if not usuario.get("ativo", True):
        return False, None, "Usuário inativo. Entre em contato com o administrador."

    try:
        marcar_login_presenca(int(usuario["id"]), agora_local_str())
        limpar_throttle_usuario(int(usuario["id"]))
    except (sqlite3.Error, RuntimeError) as exc:
        # Login não deve falhar se o toque de presença atrasar.
        current_app.logger.warning("Falha ao registrar presença no login: %s", exc)

    dados_sessao = {
        "id": usuario["id"],
        "tipo": usuario["tipo"],
        "name": usuario["name"],
        "acesso_car_automatico": usuario["acesso_car_automatico"],
        "login_id": usuario["login_id"],
    }
    return True, dados_sessao, None


def registrar_logout_presenca(user_id: int | None) -> None:
    """Marca o usuário offline antes de limpar a sessão."""
    if user_id is None:
        return
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return
    try:
        marcar_logout_presenca(uid, agora_local_str())
        limpar_throttle_usuario(uid)
    except (sqlite3.Error, RuntimeError) as exc:
        current_app.logger.warning("Falha ao registrar presença no logout: %s", exc)


def registrar_heartbeat(user_id: int) -> tuple[bool, str | None, int]:
    """Renova presença. Conta inativa ou inexistente encerra o heartbeat."""
    status = buscar_status_presenca(user_id)
    if not status:
        return False, "Sessão não autenticada ou expirada.", 401
    if not status.get("ativo"):
        return False, "Usuário inativo. Entre em contato com o administrador.", 403

    marcar_presenca_online(user_id, agora_local_str())
    return True, None, 200
