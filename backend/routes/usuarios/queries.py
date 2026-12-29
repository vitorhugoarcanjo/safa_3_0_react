# backend/routes/usuarios/queries.py
import sqlite3
from typing import Any

from backend.routes.auth.presenca import JANELA_ONLINE_SEGUNDOS
from backend.utils.database.db_validacion import get_db_connection

SQL_ONLINE = """
    CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END = 1
    AND COALESCE(esta_online, 0) = 1
    AND ultimo_acesso IS NOT NULL
    AND datetime(ultimo_acesso) >= datetime('now', 'localtime', ?)
"""

JANELA_SQL = f"-{JANELA_ONLINE_SEGUNDOS} seconds"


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


def _aplicar_filtros_listagem(
    sql: str,
    params: list[Any],
    *,
    actor_role: str,
    filtro_tipo: str,
    busca: str,
    car_auto: str,
    status: str,
    presenca: str,
) -> tuple[str, list[Any], bool]:
    """Aplica filtros comuns. Retorna (sql, params, deve_retornar_vazio)."""
    if actor_role == "gerente":
        sql += " AND tipo IN ('gerente', 'usuario')"

    tipo_limpo = (filtro_tipo or "").strip().lower()
    if tipo_limpo in ("master", "gerente", "usuario"):
        if actor_role == "gerente" and tipo_limpo == "master":
            return sql, params, True
        sql += " AND tipo = ?"
        params.append(tipo_limpo)

    car_limpo = (car_auto or "").strip().lower()
    if car_limpo in ("1", "true", "sim"):
        sql += " AND COALESCE(acesso_car_automatico, 0) = 1"
    elif car_limpo in ("0", "false", "nao", "não"):
        sql += " AND COALESCE(acesso_car_automatico, 0) = 0"

    status_limpo = (status or "ativo").strip().lower()
    if status_limpo == "ativo":
        sql += " AND CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END = 1"
    elif status_limpo == "inativo":
        sql += " AND CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END = 0"

    presenca_limpa = (presenca or "").strip().lower()
    if presenca_limpa == "online":
        sql += f" AND ({SQL_ONLINE})"
        params.append(JANELA_SQL)
    elif presenca_limpa == "offline":
        sql += f" AND NOT ({SQL_ONLINE})"
        params.append(JANELA_SQL)

    busca_limpa = (busca or "").strip()
    if busca_limpa:
        sql += (
            " AND (LOWER(login_id) LIKE LOWER(?)"
            " OR LOWER(name) LIKE LOWER(?)"
            " OR LOWER(COALESCE(email, '')) LIKE LOWER(?))"
        )
        like = f"%{busca_limpa}%"
        params.extend([like, like, like])

    return sql, params, False


def listar_usuarios_query(
    actor_role: str,
    filtro_tipo: str = "",
    busca: str = "",
    car_auto: str = "",
    status: str = "ativo",
    presenca: str = "",
    limite: int = 50,
) -> list[sqlite3.Row]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)

        sql = """
            SELECT
                id,
                login_id,
                name,
                email,
                telefone,
                endereco,
                tipo,
                acesso_car_automatico,
                CASE WHEN COALESCE(ativo, 1) = 0 THEN 0 ELSE 1 END AS ativo,
                CASE WHEN COALESCE(esta_online, 0) = 0 THEN 0 ELSE 1 END AS esta_online,
                ultimo_login,
                ultimo_acesso
            FROM usuarios
            WHERE 1=1
        """
        params: list[Any] = []
        sql, params, vazio = _aplicar_filtros_listagem(
            sql,
            params,
            actor_role=actor_role,
            filtro_tipo=filtro_tipo,
            busca=busca,
            car_auto=car_auto,
            status=status,
            presenca=presenca,
        )
        if vazio:
            return []

        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limite)

        cursor.execute(sql, params)
        linhas = cursor.fetchall()
        conn.commit()
        return linhas


def contar_usuarios_online_query(
    actor_role: str,
    filtro_tipo: str = "",
    busca: str = "",
    car_auto: str = "",
    status: str = "ativo",
    presenca: str = "",
) -> int:
    """Conta usuários online no mesmo recorte da listagem, sem o LIMIT."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)

        sql = "SELECT COUNT(*) AS total FROM usuarios WHERE 1=1"
        params: list[Any] = []
        sql, params, vazio = _aplicar_filtros_listagem(
            sql,
            params,
            actor_role=actor_role,
            filtro_tipo=filtro_tipo,
            busca=busca,
            car_auto=car_auto,
            status=status,
            presenca=presenca,
        )
        if vazio:
            return 0

        sql += f" AND ({SQL_ONLINE})"
        params.append(JANELA_SQL)
        cursor.execute(sql, params)
        linha = cursor.fetchone()
        conn.commit()
        return int(linha["total"] if linha else 0)


def buscar_usuario_por_id(user_id: int) -> sqlite3.Row | None:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        cursor.execute(
            """
            SELECT
                id,
                login_id,
                name,
                email,
                telefone,
                endereco,
                tipo,
                acesso_car_automatico,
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
        return linha


def existe_login_ou_nome(login_id: str, name: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM usuarios WHERE login_id = ? OR name = ?",
            (login_id, name),
        )
        return cursor.fetchone() is not None


def inserir_usuario_query(dados: dict[str, Any]) -> int:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        cursor.execute(
            """
            INSERT INTO usuarios (
                login_id, name, password_hash, tipo, email, telefone,
                endereco, acesso_car_automatico, ativo, esta_online
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                dados["login_id"],
                dados["name"],
                dados["password_hash"],
                dados["tipo"],
                dados["email"],
                dados["telefone"],
                dados["endereco"],
                dados["acesso_car_automatico"],
                1 if dados.get("ativo", 1) else 0,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def atualizar_usuario_query(user_id: int, dados: dict[str, Any]) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        if dados.get("password_hash"):
            cursor.execute(
                """
                UPDATE usuarios
                SET name = ?, email = ?, telefone = ?, endereco = ?,
                    password_hash = ?, tipo = ?, acesso_car_automatico = ?, ativo = ?
                WHERE id = ?
                """,
                (
                    dados["name"],
                    dados["email"],
                    dados["telefone"],
                    dados["endereco"],
                    dados["password_hash"],
                    dados["tipo"],
                    dados["acesso_car_automatico"],
                    1 if dados.get("ativo", 1) else 0,
                    user_id,
                ),
            )
        else:
            cursor.execute(
                """
                UPDATE usuarios
                SET name = ?, email = ?, telefone = ?, endereco = ?,
                    tipo = ?, acesso_car_automatico = ?, ativo = ?
                WHERE id = ?
                """,
                (
                    dados["name"],
                    dados["email"],
                    dados["telefone"],
                    dados["endereco"],
                    dados["tipo"],
                    dados["acesso_car_automatico"],
                    1 if dados.get("ativo", 1) else 0,
                    user_id,
                ),
            )
        conn.commit()
        return cursor.rowcount > 0


def inativar_usuario_query(user_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        cursor.execute(
            "UPDATE usuarios SET ativo = 0, esta_online = 0 WHERE id = ?",
            (user_id,),
        )
        conn.commit()
        return cursor.rowcount > 0


def reativar_usuario_query(user_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _garantir_colunas_usuario(cursor)
        cursor.execute("UPDATE usuarios SET ativo = 1 WHERE id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount > 0
