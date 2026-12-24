# backend/routes/usuarios/formatters.py
import sqlite3
from typing import Any, Mapping


def formatar_usuario(row: sqlite3.Row | Mapping[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    data = dict(row)
    ativo_raw = data.get("ativo")
    ativo = True if ativo_raw is None else bool(ativo_raw)
    return {
        "id": data.get("id"),
        "login_id": data.get("login_id"),
        "name": data.get("name"),
        "email": data.get("email") or "",
        "telefone": data.get("telefone") or "",
        "endereco": data.get("endereco") or "",
        "tipo": data.get("tipo"),
        "acesso_car_automatico": bool(data.get("acesso_car_automatico")),
        "ativo": ativo,
    }