# backend/middlewares/auth_middleware.py
############################################
# --- Middleware de sessão e permissões ---
############################################

from functools import wraps
from flask import jsonify, session


def get_current_user():
    """Retorna o usuário autenticado na sessão ou None."""
    user = session.get("user")
    return user if isinstance(user, dict) else None


def login_required(fn):
    """Bloqueia acesso sem sessão ativa na API."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({
                "success": False,
                "error": "Sessão não autenticada ou expirada."
            }), 401
        return fn(*args, **kwargs)
    return wrapper


def roles_required(*allowed_roles):
    """Base pronta para restringir por tipo de usuário (master, gerente, usuario)."""
    normalized_roles = {r.strip().lower() for r in allowed_roles if r}

    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            user = get_current_user() or {}
            user_tipo = (user.get("tipo") or "").strip().lower()

            if normalized_roles and user_tipo not in normalized_roles:
                return jsonify({
                    "success": False,
                    "error": "Você não tem permissão para acessar este recurso."
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator