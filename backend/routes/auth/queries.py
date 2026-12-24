# backend/routes/auth/queries.py
"""Consultas SQL relacionadas a usuários e autenticação em validacion.db."""

import sqlite3

from backend.utils.database.db_validacion import get_db_connection

############################################
# --- Busca de usuário para login ---
############################################


def _garantir_coluna_ativo(cursor: sqlite3.Cursor) -> None:
    cursor.execute("PRAGMA table_info(usuarios)")
    colunas = [col[1] for col in cursor.fetchall()]
    if "ativo" not in colunas:
        cursor.execute(
            "ALTER TABLE usuarios ADD COLUMN ativo INTEGER NOT NULL DEFAULT 1"
        )


def buscar_usuario_por_login_id(login_id: str) -> dict | None:
    """Busca um usuário pelo login_id e retorna um dicionário ou None."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_coluna_ativo(cursor)
        cursor.execute(
            """
            SELECT
                id,
                login_id,
                password_hash,
                tipo,
                name,
                acesso_car_automatico,
                CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END AS ativo
            FROM usuarios
            WHERE login_id = ?
            """,
            (login_id,),
        )
        linha = cursor.fetchone()

    if linha is None:
        return None

    return {
        "id": linha["id"],
        "login_id": linha["login_id"],
        "password_hash": linha["password_hash"],
        "tipo": linha["tipo"],
        "name": linha["name"],
        "acesso_car_automatico": linha["acesso_car_automatico"],
        "ativo": bool(linha["ativo"]),
    }