# backend/routes/car_automatico/formatters.py
"""Formatação de registros e payloads do módulo CAR Automático."""

from __future__ import annotations

from typing import Any


def formatar_car_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "usuario_id": row.get("usuario_id"),
        "car_estadual": row.get("car_estadual") or "",
        "car_federal": row.get("car_federal") or "",
        "nome_proprietario": row.get("nome_proprietario") or "",
        "email_destino": row.get("email_destino") or "",
        "ativo": int(row.get("ativo") if row.get("ativo") is not None else 1),
        "enviar_auto": int(row.get("enviar_auto") if row.get("enviar_auto") is not None else 1),
        "frequencia_envio": row.get("frequencia_envio") or "semanal",
        "dia_envio": int(row.get("dia_envio") or 0),
        "consultar_tela_3": int(
            row.get("consultar_tela_3") if row.get("consultar_tela_3") is not None else 1
        ),
        "consultar_primi": int(row.get("consultar_primi") or 0),
        "consultar_monitoramento": int(row.get("consultar_monitoramento") or 0),
        "status_envio": (row.get("status_envio") or "pendente").strip().lower(),
        "ultima_consulta": row.get("ultima_consulta") or "",
        "ultimo_envio": row.get("ultimo_envio") or "",
        "ultima_mensagem": row.get("ultima_mensagem") or row.get("ultimo_status") or "",
        "criado_em": row.get("criado_em") or "",
        "atualizado_em": row.get("atualizado_em") or "",
    }


def formatar_config_row(row: dict[str, Any] | None) -> dict[str, Any]:
    if not row:
        return {
            "email_padrao": "",
            "frequencia_envio": "semanal",
            "dia_envio": 0,
            "enviar_auto": 1,
        }
    return {
        "email_padrao": row.get("email_padrao") or "",
        "frequencia_envio": row.get("frequencia_envio") or "semanal",
        "dia_envio": int(row.get("dia_envio") or 0),
        "enviar_auto": int(row.get("enviar_auto") if row.get("enviar_auto") is not None else 1),
    }


def formatar_smtp_row(row: dict[str, Any] | None) -> dict[str, Any]:
    if not row:
        return {
            "server": "smtp.gmail.com",
            "port": 587,
            "email": "",
            "password": "",
            "enabled": 1,
            "has_password": False,
        }
    senha = row.get("smtp_password") or row.get("password") or ""
    return {
        "server": row.get("smtp_server") or row.get("server") or "smtp.gmail.com",
        "port": int(row.get("smtp_port") or row.get("port") or 587),
        "email": row.get("smtp_email") or row.get("email") or "",
        "password": "",
        "enabled": int(
            row.get("smtp_enabled")
            if row.get("smtp_enabled") is not None
            else (row.get("enabled") if row.get("enabled") is not None else 1)
        ),
        "has_password": bool(senha),
    }