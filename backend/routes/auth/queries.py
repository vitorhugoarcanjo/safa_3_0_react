# backend/routes/auth/queries.py
"""Consultas SQL relacionadas a usuários e autenticação em validacion.db."""

import sqlite3

from backend.utils.database.db_validacion import get_db_connection, with_retry

############################################
# --- Busca de usuário para login ---
############################################


def _garantir_colunas_usuario(cursor: sqlite3.Cursor) -> None:
    cursor.execute("PRAGMA table_info(usuarios)")
    colunas = {col[1] for col in cursor.fetchall()}
    evolucao = (
        ("ativo", "INTEGER NOT NULL DEFAULT 1"),
        ("esta_online", "INTEGER NOT NULL DEFAULT 0"),
        ("ultimo_login", "TEXT"),
        ("ultimo_acesso", "TEXT"),
    )
    for nome, definicao in evolucao:
        if nome not in colunas:
            cursor.execute(
                f"ALTER TABLE usuarios ADD COLUMN {nome} {definicao}"
            )


def buscar_usuario_por_login_id(login_id: str) -> dict | None:
    """Busca um usuário pelo login_id e retorna um dicionário ou None."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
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
        conn.commit()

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


def buscar_status_presenca(user_id: int) -> dict | None:
    """Retorna ativo/presença do usuário ou None se o cadastro não existir."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        cursor.execute(
            """
            SELECT
                id,
                CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END AS ativo,
                CASE WHEN COALESCE(esta_online, 0) = 0 THEN 0 ELSE 1 END AS esta_online,
                ultimo_login,
                ultimo_acesso
            FROM usuarios
            WHERE id = ?
            """,
            (user_id,),
        )
        linha = cursor.fetchone()
        conn.commit()

    if linha is None:
        return None

    return {
        "id": linha["id"],
        "ativo": bool(linha["ativo"]),
        "esta_online": bool(linha["esta_online"]),
        "ultimo_login": linha["ultimo_login"],
        "ultimo_acesso": linha["ultimo_acesso"],
    }


def marcar_login_presenca(user_id: int, agora: str) -> None:
    """Marca o usuário online e grava último login/acesso."""

    def _gravar() -> None:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            _garantir_colunas_usuario(cursor)
            cursor.execute(
                """
                UPDATE usuarios
                SET esta_online = 1,
                    ultimo_login = ?,
                    ultimo_acesso = ?
                WHERE id = ?
                """,
                (agora, agora, user_id),
            )
            conn.commit()

    with_retry(_gravar)


def marcar_presenca_online(user_id: int, agora: str) -> None:
    """Atualiza heartbeat/toque: continua online e renova o último acesso."""

    def _gravar() -> None:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            _garantir_colunas_usuario(cursor)
            cursor.execute(
                """
                UPDATE usuarios
                SET esta_online = 1,
                    ultimo_acesso = ?
                WHERE id = ?
                  AND CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END = 1
                """,
                (agora, user_id),
            )
            conn.commit()

    with_retry(_gravar)


def marcar_logout_presenca(user_id: int, agora: str) -> None:
    """Marca offline na hora, preservando o horário em que saiu."""

    def _gravar() -> None:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            _garantir_colunas_usuario(cursor)
            cursor.execute(
                """
                UPDATE usuarios
                SET esta_online = 0,
                    ultimo_acesso = ?
                WHERE id = ?
                """,
                (agora, user_id),
            )
            conn.commit()

    with_retry(_gravar)
