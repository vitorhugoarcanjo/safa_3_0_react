# backend/routes/auth/routes.py
"""Endpoints HTTP de autenticação e sessão do SAFA."""

from flask import Blueprint, request, session

from backend.routes.auth.service import autenticar_usuario
from backend.utils.responses import api_erro, api_ok

############################################
# --- Definição do Blueprint ---
############################################

auth_bp = Blueprint("auth", __name__)

############################################
# --- Rotas de login, logout e sessão ---
############################################


@auth_bp.post("/login")
def login():
    """Autentica o usuário via JSON e grava os dados na sessão."""
    dados = request.get_json(silent=True) or {}
    login_id = dados.get("login_id") or ""
    senha = dados.get("password_hash") or dados.get("password") or ""

    sucesso, dados_sessao, erro = autenticar_usuario(login_id, senha)
    if not sucesso:
        msg_erro = erro or "Falha na autenticação."
        status_http = 403 if "inativo" in msg_erro.lower() else 401
        return api_erro(msg_erro, status=status_http)

    session.permanent = True
    session["user"] = dados_sessao

    return api_ok(
        data={"user": dados_sessao},
        message="Login realizado com sucesso!",
    )


@auth_bp.post("/logout")
def logout():
    """Encerra a sessão atual do usuário."""
    session.clear()
    return api_ok(message="Você saiu do sistema.")


@auth_bp.get("/sessao")
def sessao_atual():
    """Retorna o estado atual da sessão do usuário."""
    usuario = session.get("user")
    if not usuario:
        return api_ok(data={"authenticated": False, "user": None})
    return api_ok(data={"authenticated": True, "user": usuario})