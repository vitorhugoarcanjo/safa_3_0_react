# backend/routes/auditoria/queries.py
"""Consultas e inserções SQL de auditoria em validacion.db."""

import re
from typing import Any

from backend.models.auditoria.auditoria_pesquisa import criar_tabela_auditoria_pesquisa
from backend.routes.auditoria.formatters import (
    ACOES_CONSULTA,
    MODULOS_CONSULTA,
    resolver_modulos_filtro,
)
from backend.utils.database.db_validacion import get_db_connection

############################################
# --- Inserção de registro de auditoria ---
############################################


def inserir_auditoria(
    *,
    user_id: int | None,
    modulo: str,
    acao: str = "EVENTO",
    status_geral: str = "OK",
    detalhes_json: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    timestamp: str,
) -> None:
    """Insere um evento na tabela auditoria_pesquisa."""
    criar_tabela_auditoria_pesquisa()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO auditoria_pesquisa (
                user_id,
                modulo,
                acao,
                status_geral,
                detalhes_json,
                timestamp,
                ip_address,
                user_agent
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                modulo,
                acao,
                status_geral,
                detalhes_json,
                timestamp,
                ip_address,
                user_agent,
            ),
        )
        conn.commit()


############################################
# --- Últimas consultas por módulo ---
############################################


def buscar_ultimas_consultas_modulo(
    *,
    modulo: str,
    user_id: int | None = None,
    limite: int = 8,
    status_geral_in: tuple[str, ...] | None = None,
) -> list[dict[str, Any]]:
    """
    Busca os registros mais recentes de um módulo.

    status_geral_in (opcional): restringe aos status informados
    (ex.: só consultas concluídas, ignorando tentativas com erro).
    """
    criar_tabela_auditoria_pesquisa()

    condicoes = ["modulo = ?"]
    params: list[Any] = [modulo]

    if user_id is not None:
        condicoes.append("user_id = ?")
        params.append(user_id)

    if status_geral_in:
        placeholders = ",".join("?" for _ in status_geral_in)
        condicoes.append(f"status_geral IN ({placeholders})")
        params.extend(status_geral_in)

    params.append(limite)

    sql = f"""
        SELECT
            id,
            user_id,
            modulo,
            acao,
            status_geral,
            detalhes_json,
            timestamp
        FROM auditoria_pesquisa
        WHERE {" AND ".join(condicoes)}
        ORDER BY id DESC
        LIMIT ?
    """

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))
        return [dict(row) for row in cursor.fetchall()]


############################################
# --- Consulta geral (tela de auditoria) ---
############################################


def buscar_usuarios_permitidos_auditoria(
    *,
    user_id: int,
    user_tipo: str,
) -> list[dict[str, Any]]:
    """Busca usuários permitidos para filtro conforme o perfil."""
    tipo = (user_tipo or "").strip().lower()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if tipo == "master":
            cursor.execute(
                """
                SELECT id, login_id, name, tipo
                FROM usuarios
                ORDER BY name ASC
                """
            )
        elif tipo == "gerente":
            cursor.execute(
                """
                SELECT id, login_id, name, tipo
                FROM usuarios
                WHERE id = ? OR LOWER(tipo) = 'usuario'
                ORDER BY name ASC
                """,
                (user_id,),
            )
        else:
            return []

        return [dict(row) for row in cursor.fetchall()]


def buscar_registros_auditoria_geral(
    *,
    ids_permitidos: list[int] | None,
    filtro_modulo: str | None = None,
    filtro_user_id: int | None = None,
    busca: str | None = None,
    limite: int = 200,
    somente_consultas: bool = False,
) -> list[dict[str, Any]]:
    """Busca registros de auditoria para a tela geral com filtros."""
    criar_tabela_auditoria_pesquisa()
    condicoes: list[str] = []
    params: list[Any] = []

    if somente_consultas:
        placeholders_acoes = ",".join("?" for _ in ACOES_CONSULTA)
        placeholders_modulos = ",".join("?" for _ in MODULOS_CONSULTA)
        condicoes.append(f"a.acao IN ({placeholders_acoes})")
        condicoes.append(f"a.modulo IN ({placeholders_modulos})")
        params.extend(ACOES_CONSULTA)
        params.extend(MODULOS_CONSULTA)

    if ids_permitidos is not None:
        if not ids_permitidos:
            return []
        placeholders = ",".join("?" for _ in ids_permitidos)
        condicoes.append(f"a.user_id IN ({placeholders})")
        params.extend(ids_permitidos)

    modulos_filtro = resolver_modulos_filtro(filtro_modulo)
    if modulos_filtro:
        placeholders = ",".join("?" for _ in modulos_filtro)
        condicoes.append(f"a.modulo IN ({placeholders})")
        params.extend(modulos_filtro)

    if filtro_user_id is not None:
        condicoes.append("a.user_id = ?")
        params.append(int(filtro_user_id))

    if busca and busca.strip():
        termo_limpo = busca.strip()
        termo = f"%{termo_limpo}%"
        condicoes_busca = [
            "COALESCE(u.login_id, '') LIKE ?",
            "COALESCE(u.name, '') LIKE ?",
            "COALESCE(a.modulo, '') LIKE ?",
            "COALESCE(a.acao, '') LIKE ?",
            "COALESCE(a.status_geral, '') LIKE ?",
            "COALESCE(a.detalhes_json, '') LIKE ?",
        ]
        params_busca: list[Any] = [termo] * 6
        digitos = re.sub(r"\D", "", termo_limpo)
        if len(digitos) >= 11 and digitos != termo_limpo:
            condicoes_busca.append("COALESCE(a.detalhes_json, '') LIKE ?")
            params_busca.append(f"%{digitos}%")
        condicoes.append(f"({' OR '.join(condicoes_busca)})")
        params.extend(params_busca)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT
                a.id,
                a.user_id,
                u.login_id,
                COALESCE(u.name, 'Usuário #' || a.user_id) AS usuario_nome,
                COALESCE(u.tipo, '') AS usuario_tipo,
                a.modulo,
                a.acao,
                a.status_geral,
                a.detalhes_json,
                a.timestamp,
                a.ip_address
            FROM auditoria_pesquisa a
            LEFT JOIN usuarios u ON u.id = a.user_id
            {where_sql}
            ORDER BY a.id DESC
            LIMIT ?
            """,
            params,
        )
        return [dict(row) for row in cursor.fetchall()]