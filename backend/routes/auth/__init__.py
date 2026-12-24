# backend/routes/auth/__init__.py
"""Pacote do domínio de autenticação e sessão."""

from backend.routes.auth.routes import auth_bp

__all__ = ["auth_bp"]