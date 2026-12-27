# backend/models/auditoria/auditoria_pesquisa.py
"""Definição e inicialização da tabela de auditoria enxuta em validacion.db."""

from __future__ import annotations

import sqlite3
import time

from backend.config.settings import settings
from backend.utils.database.db_validacion import get_db_connection

TABELA_AUDITORIA = "auditoria_pesquisa"

# Colunas de evolução: ao incluir coluna nova, acrescente aqui.
# Migração de tabela antiga é só estrutural: ADD COLUMN sem DEFAULT,
# para não gravar valor fictício nos registros históricos.
COLUNAS_AUDITORIA_ESPERADAS: dict[str, str] = {
    "user_id": "INTEGER",
    "modulo": "TEXT",
    "acao": "TEXT",
    "status_geral": "TEXT",
    "detalhes_json": "TEXT",
    "timestamp": "DATETIME",
    "ip_address": "TEXT",
    "user_agent": "TEXT",
}

COLUNAS_INDICE_AUDITORIA = ("user_id", "modulo", "acao", "timestamp")


def _colunas_existentes(cursor: sqlite3.Cursor) -> set[str]:
    cursor.execute(f"PRAGMA table_info({TABELA_AUDITORIA})")
    return {col[1] for col in cursor.fetchall()}


def _adicionar_coluna_se_ausente(
    cursor: sqlite3.Cursor,
    coluna: str,
    tipo_sql: str,
) -> None:
    if coluna in _colunas_existentes(cursor):
        return
    try:
        cursor.execute(
            f"ALTER TABLE {TABELA_AUDITORIA} ADD COLUMN {coluna} {tipo_sql}"
        )
    except sqlite3.OperationalError as exc:
        # Outro processo pode ter criado a coluna entre o PRAGMA e o ALTER.
        if "duplicate column name" not in str(exc).lower():
            raise


def _banco_ocupado(exc: BaseException) -> bool:
    texto = str(exc).lower()
    return "database is locked" in texto or "ocupado" in texto


def _criar_ou_atualizar_tabela() -> None:
    with get_db_connection() as conn:
        timeout_ms = max(int(settings.DB_TIMEOUT), 1) * 1000
        conn.execute(f"PRAGMA busy_timeout = {timeout_ms}")
        cursor = conn.cursor()
        # Serializa a migração se Gunicorn e o cron subirem juntos.
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (TABELA_AUDITORIA,),
        )
        tabela_existe = cursor.fetchone() is not None

        if not tabela_existe:
            cursor.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {TABELA_AUDITORIA} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    modulo TEXT NOT NULL DEFAULT 'geral',
                    acao TEXT NOT NULL DEFAULT 'EVENTO',
                    status_geral TEXT,
                    detalhes_json TEXT,
                    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT,
                    user_agent TEXT
                )
                """
            )
        else:
            for coluna, tipo_sql in COLUNAS_AUDITORIA_ESPERADAS.items():
                _adicionar_coluna_se_ausente(cursor, coluna, tipo_sql)

        colunas = _colunas_existentes(cursor)
        faltando = [coluna for coluna in COLUNAS_INDICE_AUDITORIA if coluna not in colunas]
        if faltando:
            raise RuntimeError(
                "auditoria_pesquisa ainda sem colunas obrigatórias: "
                + ", ".join(faltando)
            )

        conn.commit()


def criar_tabela_auditoria_pesquisa() -> None:
    """Cria a tabela se não existir e garante colunas de evolução."""
    ultima_falha: BaseException | None = None
    for tentativa in range(5):
        try:
            _criar_ou_atualizar_tabela()
            return
        except (sqlite3.OperationalError, RuntimeError) as exc:
            if not _banco_ocupado(exc) or tentativa == 4:
                raise
            ultima_falha = exc
            time.sleep(0.4 * (tentativa + 1))
    if ultima_falha is not None:
        raise ultima_falha
