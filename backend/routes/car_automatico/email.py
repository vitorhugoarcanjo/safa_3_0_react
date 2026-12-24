# backend/routes/car_automatico/email.py
"""Envio de e-mail SMTP com anexos em memória para o CAR Automático."""

from __future__ import annotations

from email.message import EmailMessage
import smtplib
import ssl
from typing import Any

from backend.routes.car_automatico.queries import obter_smtp_db
from backend.routes.car_automatico.validators import parse_emails


def _normalizar_html_email(corpo_html: str) -> str:
    limpo = corpo_html.strip()
    if not limpo:
        return ""
    if "<html" in limpo.lower():
        return limpo
    return (
        "<!DOCTYPE html>"
        '<html lang="pt-BR">'
        "<head><meta charset=\"UTF-8\"></head>"
        f"<body>{limpo}</body>"
        "</html>"
    )


def _obter_config_smtp(usuario_id: Any) -> dict[str, Any] | None:
    cfg = obter_smtp_db(usuario_id)
    if cfg:
        return cfg
    if usuario_id is not None:
        return obter_smtp_db(None)
    return None


def enviar_email_car_automatico(
    *,
    usuario_id: Any,
    destinatarios_raw: str,
    assunto: str,
    corpo_texto: str,
    corpo_html: str | None = None,
    anexos: list[tuple[str, bytes, str]] | None = None,
) -> tuple[bool, str]:
    """Envia e-mail usando SMTP do usuário com fallback para SMTP global."""
    smtp_cfg = _obter_config_smtp(usuario_id)
    if not smtp_cfg:
        return False, "Configuração SMTP não encontrada."

    smtp_ativo = smtp_cfg.get("smtp_enabled")
    if int(smtp_ativo if smtp_ativo is not None else 1) == 0:
        return False, "Envio de e-mail SMTP desativado na configuração."

    servidor = (smtp_cfg.get("smtp_server") or "").strip()
    porta = int(smtp_cfg.get("smtp_port") or 587)
    remetente = (smtp_cfg.get("smtp_email") or "").strip()
    senha = smtp_cfg.get("smtp_password") or ""

    if not servidor or not remetente:
        return False, "Servidor SMTP ou e-mail remetente não configurado."

    destinatarios = parse_emails(destinatarios_raw)
    if not destinatarios:
        return False, "Nenhum destinatário válido informado."

    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = remetente
    msg["To"] = ", ".join(destinatarios)
    msg.set_content(corpo_texto)

    html_pronto = _normalizar_html_email(corpo_html) if corpo_html else ""
    if html_pronto:
        msg.add_alternative(html_pronto, subtype="html")

    for nome_arquivo, conteudo, mime in (anexos or []):
        maintype, subtype = (mime.split("/", 1) + ["octet-stream"])[:2]
        msg.add_attachment(
            conteudo,
            maintype=maintype,
            subtype=subtype,
            filename=nome_arquivo,
        )

    try:
        if porta == 465:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(
                servidor, porta, timeout=30, context=context
            ) as server:
                if senha:
                    server.login(remetente, senha)
                server.send_message(msg)
        else:
            with smtplib.SMTP(servidor, porta, timeout=30) as server:
                server.ehlo()
                try:
                    context = ssl.create_default_context()
                    server.starttls(context=context)
                    server.ehlo()
                except smtplib.SMTPException:
                    pass
                if senha:
                    server.login(remetente, senha)
                server.send_message(msg)
        return True, f"E-mail enviado para {', '.join(destinatarios)}."
    except Exception as exc:
        return False, f"Falha no envio SMTP: {exc}"