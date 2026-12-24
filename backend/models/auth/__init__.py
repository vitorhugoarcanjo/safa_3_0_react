# backend/models/auth/__init__.py
"""Pacote de modelos do domínio de autenticação."""

from backend.models.auth.usuario import criar_tabela_usuarios

__all__ = ["criar_tabela_usuarios"]