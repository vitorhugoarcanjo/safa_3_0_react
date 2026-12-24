# backend/routes/car_automatico/validators.py
"""Validação de permissões, payloads e múltiplos e-mails do CAR Automático."""

from __future__ import annotations

import re
from typing import Any

FREQUENCIAS_VALIDAS = {"diario", "semanal", "quinzenal", "mensal", "personalizado"}
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_PERFIS_GESTAO = {"master", "gerente"}


def normalizar_car(valor: Any) -> str:
    return str(valor or "").strip().upper()


def parse_emails(valor: Any) -> list[str]:
    texto = str(valor or "").strip()
    if not texto:
        return []
    return [parte.strip().lower() for parte in re.split(r"[,;]", texto) if parte.strip()]


def validar_lista_emails(valor: Any) -> tuple[bool, str, list[str]]:
    emails = parse_emails(valor)
    if not emails:
        return False, "Informe ao menos um e-mail válido.", []
    invalidos = [e for e in emails if not _EMAIL_RE.match(e)]
    if invalidos:
        return False, f"E-mail(s) inválido(s): {', '.join(invalidos)}", []
    return True, "", emails


def parse_flag_bool(valor: Any, padrao: int = 0) -> int:
    if valor is None:
        return padrao
    if isinstance(valor, bool):
        return 1 if valor else 0
    if isinstance(valor, (int, float)):
        return 1 if int(valor) != 0 else 0
    texto = str(valor).strip().lower()
    if texto in {"1", "true", "sim", "s", "yes", "y", "on"}:
        return 1
    if texto in {"0", "false", "nao", "não", "n", "no", "off", ""}:
        return 0
    return padrao


def usuario_tem_acesso_car_automatico(user: dict[str, Any] | None) -> bool:
    if not user:
        return False
    tipo = str(user.get("tipo") or "").strip().lower()
    if tipo in _PERFIS_GESTAO:
        return True
    acesso = user.get("acesso_car_automatico")
    return acesso in (1, True, "1", "true", "sim")


def usuario_pode_ver_todos_registros(user: dict[str, Any] | None) -> bool:
    if not user:
        return False
    tipo = str(user.get("tipo") or "").strip().lower()
    return tipo in _PERFIS_GESTAO


def validar_payload_cadastro_car(
    payload: dict[str, Any],
    *,
    email_padrao_fallback: str | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    car_estadual = normalizar_car(payload.get("car_estadual"))
    car_federal = normalizar_car(payload.get("car_federal")) or None
    nome_proprietario = str(payload.get("nome_proprietario") or "").strip() or None

    email_bruto = str(payload.get("email_destino") or "").strip()
    if not email_bruto and email_padrao_fallback:
        email_bruto = str(email_padrao_fallback).strip()

    if not car_estadual:
        return False, "Informe o CAR Estadual.", {}

    ok_email, msg_email, emails_validos = validar_lista_emails(email_bruto)
    if not ok_email:
        return False, msg_email, {}

    frequencia = str(payload.get("frequencia_envio") or "semanal").strip().lower()
    if frequencia not in FREQUENCIAS_VALIDAS:
        frequencia = "semanal"

    try:
        dia_envio = int(payload.get("dia_envio", 0) or 0)
    except (TypeError, ValueError):
        dia_envio = 0

    dados_limpos = {
        "car_estadual": car_estadual,
        "car_federal": car_federal,
        "nome_proprietario": nome_proprietario,
        "email_destino": ", ".join(emails_validos),
        "ativo": parse_flag_bool(payload.get("ativo"), 1),
        "enviar_auto": parse_flag_bool(payload.get("enviar_auto"), 1),
        "frequencia_envio": frequencia,
        "dia_envio": dia_envio,
        "consultar_tela_3": parse_flag_bool(payload.get("consultar_tela_3"), 1),
        "consultar_primi": parse_flag_bool(payload.get("consultar_primi"), 0),
        "consultar_monitoramento": parse_flag_bool(payload.get("consultar_monitoramento"), 0),
    }
    return True, "", dados_limpos


def validar_payload_configuracao(payload: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
    email_padrao_bruto = str(payload.get("email_padrao") or "").strip()
    email_padrao_normalizado = ""
    if email_padrao_bruto:
        ok_email, msg_email, emails_validos = validar_lista_emails(email_padrao_bruto)
        if not ok_email:
            return False, f"E-mail padrão inválido: {msg_email}", {}
        email_padrao_normalizado = ", ".join(emails_validos)

    frequencia = str(payload.get("frequencia_envio") or "semanal").strip().lower()
    if frequencia not in FREQUENCIAS_VALIDAS:
        return False, "Frequência de envio inválida.", {}

    try:
        dia_envio = int(payload.get("dia_envio", 0) or 0)
    except (TypeError, ValueError):
        return False, "Dia de envio inválido.", {}

    enviar_auto = parse_flag_bool(payload.get("enviar_auto"), 1)
    return True, "", {
        "email_padrao": email_padrao_normalizado,
        "frequencia_envio": frequencia,
        "dia_envio": dia_envio,
        "enviar_auto": enviar_auto,
    }