# backend/routes/usuarios/formatters.py
import sqlite3
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from backend.routes.auth.presenca import parse_timestamp_local, usuario_esta_online


def formatar_data_hora_usuario(valor: Any) -> str | None:
    """Converte timestamps locais para DD/MM/YYYY HH:MM, padrão SAFA."""
    dt = parse_timestamp_local(valor)
    if dt is None:
        texto = str(valor or "").strip()
        return texto or None
    return dt.strftime("%d/%m/%Y %H:%M")


def formatar_timestamp_iso(valor: Any) -> str | None:
    """Devolve o timestamp em ISO local (YYYY-MM-DDTHH:MM:SS) ou None."""
    dt = parse_timestamp_local(valor)
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def formatar_tempo_offline(
    *,
    esta_online: bool,
    ultimo_acesso: Any,
    agora: datetime | None = None,
) -> str:
    """Texto amigável de presença para a coluna Último acesso."""
    if esta_online:
        return "Online agora"

    acesso = parse_timestamp_local(ultimo_acesso)
    if acesso is None:
        return "Nunca acessou"

    referencia = agora or datetime.now()
    delta = referencia - acesso
    segundos = max(int(delta.total_seconds()), 0)

    if segundos < 60:
        return "Há menos de 1 min"

    minutos = segundos // 60
    if minutos < 60:
        return f"Há {minutos} min"

    horas = minutos // 60
    if horas < 24 and acesso.date() == referencia.date():
        return f"Há {horas} h"

    if acesso.date() == (referencia.date() - timedelta(days=1)):
        return "Ontem"

    if horas < 24:
        return f"Há {horas} h"

    return acesso.strftime("%d/%m/%Y %H:%M")


def formatar_usuario(
    row: sqlite3.Row | Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    if row is None:
        return None
    data = dict(row)
    ativo_raw = data.get("ativo")
    ativo = True if ativo_raw is None else bool(ativo_raw)
    esta_online = usuario_esta_online(
        ativo=ativo,
        esta_online=data.get("esta_online"),
        ultimo_acesso=data.get("ultimo_acesso"),
    )
    ultimo_acesso_raw = data.get("ultimo_acesso")
    ultimo_login_raw = data.get("ultimo_login")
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
        "esta_online": esta_online,
        "ultimo_acesso": formatar_data_hora_usuario(ultimo_acesso_raw),
        "ultimo_acesso_iso": formatar_timestamp_iso(ultimo_acesso_raw),
        "ultimo_login": formatar_data_hora_usuario(ultimo_login_raw),
        "tempo_offline_texto": formatar_tempo_offline(
            esta_online=esta_online,
            ultimo_acesso=ultimo_acesso_raw,
        ),
    }
