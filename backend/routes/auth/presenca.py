"""Presença em tempo real: janela online, timestamps locais e throttle de escrita."""

from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime
from typing import Any

from flask import Flask, current_app, request, session

from backend.routes.auth.queries import (
    buscar_status_presenca,
    marcar_presenca_online,
)

# Mesmo padrão da auditoria: horário local do servidor, sem conversão UTC.
JANELA_ONLINE_SEGUNDOS = 180
THROTTLE_ACESSO_SEGUNDOS = 45

_ultimo_toque: dict[int, float] = {}
_toque_lock = threading.Lock()

CAMINHOS_SEM_TOQUE = frozenset(
    {
        "/api/auth/login",
        "/api/auth/logout",
        "/api/auth/heartbeat",
        "/api/health",
    }
)


def agora_local_str() -> str:
    """Retorna o timestamp local no mesmo formato da auditoria."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_timestamp_local(valor: Any) -> datetime | None:
    """Interpreta timestamps ISO/SQLite gravados em horário local."""
    texto = str(valor or "").strip()
    if not texto:
        return None

    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
    ):
        try:
            return datetime.strptime(texto[:19], fmt)
        except ValueError:
            continue
    return None


def usuario_esta_online(
    *,
    ativo: Any,
    esta_online: Any,
    ultimo_acesso: Any,
    agora: datetime | None = None,
) -> bool:
    """Online só com conta ativa, flag ligada e acesso dentro da janela."""
    if not bool(ativo) or not bool(esta_online):
        return False

    acesso = parse_timestamp_local(ultimo_acesso)
    if acesso is None:
        return False

    referencia = agora or datetime.now()
    return (referencia - acesso).total_seconds() <= JANELA_ONLINE_SEGUNDOS


def _deve_atualizar_acesso(user_id: int) -> bool:
    """Evita UPDATE a cada request simultâneo do mesmo usuário."""
    agora = time.monotonic()
    with _toque_lock:
        ultimo = _ultimo_toque.get(user_id, 0.0)
        if agora - ultimo < THROTTLE_ACESSO_SEGUNDOS:
            return False
        _ultimo_toque[user_id] = agora
        return True


def limpar_throttle_usuario(user_id: int) -> None:
    """Remove o throttle ao sair, para o próximo login gravar na hora."""
    with _toque_lock:
        _ultimo_toque.pop(user_id, None)


def _caminho_normalizado(path: str) -> str:
    return (path or "").rstrip("/") or "/"


def atualizar_presenca_requisicao() -> None:
    """Toque leve em requests autenticados, sem marcar online no logout."""
    if request.method == "OPTIONS":
        return

    caminho = _caminho_normalizado(request.path)
    if caminho in CAMINHOS_SEM_TOQUE or caminho.endswith("/logout"):
        return

    usuario = session.get("user")
    if not isinstance(usuario, dict):
        return

    try:
        user_id = int(usuario.get("id"))
    except (TypeError, ValueError):
        return

    if not _deve_atualizar_acesso(user_id):
        return

    try:
        status = buscar_status_presenca(user_id)
        if not status or not status.get("ativo"):
            return
        marcar_presenca_online(user_id, agora_local_str())
    except (sqlite3.Error, RuntimeError) as exc:
        # Falha de presença não pode derrubar a request principal.
        current_app.logger.warning("Falha ao atualizar presença: %s", exc)


def registrar_before_request_presenca(flask_app: Flask) -> None:
    """Liga o throttle de último acesso no ciclo da aplicação."""
    flask_app.before_request(atualizar_presenca_requisicao)
