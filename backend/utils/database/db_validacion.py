# backend/utils/database/db_validacion.py
"""Acesso ao banco SQLite fixo do sistema (validacion.db)."""

from contextlib import contextmanager
import functools
from pathlib import Path
import sqlite3
import time

from flask import current_app, g

from backend.config.settings import settings

############################################
# --- Resolução de caminho e configuração do banco ---
############################################

_G_KEY = "validacion_db_conn"


def _obter_caminho_banco() -> str:
    """Resolve o caminho de validacion.db priorizando current_app.config."""
    caminho = None
    try:
        caminho = current_app.config.get("VALIDACION_DB_PATH")
    except RuntimeError:
        caminho = None

    resolvido = Path(caminho or settings.VALIDACION_DB_PATH)
    resolvido.parent.mkdir(parents=True, exist_ok=True)
    return str(resolvido)


def _obter_timeout() -> int:
    """Resolve o timeout de lock do SQLite em segundos."""
    try:
        valor = current_app.config.get("DB_TIMEOUT")
        if valor is not None:
            return int(valor)
    except RuntimeError:
        pass
    return int(settings.DB_TIMEOUT)


def _abrir_conexao() -> sqlite3.Connection:
    """Cria uma conexão SQLite configurada para leitura/escrita segura."""
    conn = sqlite3.connect(_obter_caminho_banco(), timeout=_obter_timeout())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


############################################
# --- Context manager para operações isoladas ---
############################################

@contextmanager
def get_db_connection():
    """Abre e fecha automaticamente uma conexão com validacion.db."""
    conn = None
    try:
        conn = _abrir_conexao()
        yield conn
    except sqlite3.OperationalError as exc:
        if "database is locked" in str(exc).lower():
            raise RuntimeError(
                f"Banco de dados validacion.db ocupado. Tente novamente em instantes: {exc}"
            ) from exc
        raise
    finally:
        if conn is not None:
            conn.close()


############################################
# --- Conexão por requisição (Flask g) e teardown ---
############################################

def get_db() -> sqlite3.Connection:
    """Retorna a conexão de validacion.db vinculada à requisição atual."""
    if _G_KEY not in g:
        g[_G_KEY] = _abrir_conexao()
    return g[_G_KEY]


def close_db(exception=None) -> None:
    """Fecha a conexão de validacion.db armazenada em g ao fim da requisição."""
    conn = g.pop(_G_KEY, None)
    if conn is not None:
        conn.close()


############################################
# --- Decorator de transação e retry de lock ---
############################################

def transactional(func):
    """Executa a função em transação com commit automático ou rollback em erro."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        conn = get_db()
        try:
            resultado = func(*args, **kwargs)
            conn.commit()
            return resultado
        except Exception:
            conn.rollback()
            raise

    return wrapper


def with_retry(func, max_retries: int = 3, delay: float = 0.5):
    """Repete uma operação em caso de contenção ('database is locked') no SQLite."""
    for tentativa in range(max_retries):
        try:
            return func()
        except sqlite3.OperationalError as exc:
            if "database is locked" in str(exc).lower() and tentativa < max_retries - 1:
                time.sleep(delay * (tentativa + 1))
                continue
            raise
    return None