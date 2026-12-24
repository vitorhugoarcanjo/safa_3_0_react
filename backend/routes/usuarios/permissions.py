# backend\routes\usuarios\permissions.py
from typing import Any, Mapping


def is_master(user: Mapping[str, Any] | None) -> bool:
    return bool(user) and user.get("tipo") == "master"


def is_gerente(user: Mapping[str, Any] | None) -> bool:
    return bool(user) and user.get("tipo") == "gerente"


def can_edit(user: Mapping[str, Any] | None) -> bool:
    return bool(user) and user.get("tipo") in ("master", "gerente")


def can_view_target_role(actor: Mapping[str, Any] | None, target_role: str | None) -> bool:
    if not actor or not target_role:
        return False
    if is_master(actor):
        return target_role in ("master", "gerente", "usuario")
    if is_gerente(actor):
        return target_role in ("gerente", "usuario")
    return False


def can_edit_target(actor: Mapping[str, Any] | None, target_role: str | None) -> bool:
    if not actor or not target_role:
        return False
    if is_master(actor):
        return True
    if is_gerente(actor):
        return target_role == "usuario"
    return False


def can_delete_target(actor: Mapping[str, Any] | None) -> bool:
    return is_master(actor)


def resolve_create_role(actor: Mapping[str, Any] | None, requested_role: str | None) -> str:
    if is_master(actor):
        return requested_role or "usuario"
    return "usuario"


def resolve_update_role(
    actor: Mapping[str, Any] | None,
    current_role: str,
    requested_role: str | None,
) -> str:
    if is_master(actor) and requested_role:
        return requested_role
    return current_role