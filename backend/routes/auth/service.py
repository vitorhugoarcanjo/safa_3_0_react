# backend/routes/auth/service.py
"""Regras de negócio de autenticação e sessão do SAFA."""

from werkzeug.security import check_password_hash

from backend.routes.auth.queries import buscar_usuario_por_login_id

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

    dados_sessao = {
        "id": usuario["id"],
        "tipo": usuario["tipo"],
        "name": usuario["name"],
        "acesso_car_automatico": usuario["acesso_car_automatico"],
        "login_id": usuario["login_id"],
    }
    return True, dados_sessao, None