# backend/routes/importar_banco/permissions.py
"""Regras de autorização do módulo Importar Banco de Dados."""

from typing import Any

PERFIS_GERENCIA_BANCO: frozenset[str] = frozenset({"master", "gerente"})


def usuario_pode_gerenciar_banco(usuario: dict[str, Any] | None) -> bool:
    """Somente usuários com perfil master ou gerente podem gerenciar bases."""
    if not isinstance(usuario, dict):
        return False
    perfil = str(usuario.get("tipo") or "").strip().lower()
    return perfil in PERFIS_GERENCIA_BANCO