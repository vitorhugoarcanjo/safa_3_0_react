# backend/routes/protocolo_primi/queries.py
"""Consultas SQL puras sobre o GeoPackage (.gpkg) e base de validação do Protocolo Primi."""

from __future__ import annotations

import logging
import re
import sqlite3
from contextlib import contextmanager
from typing import Any, Iterator

from backend.routes.protocolo_primi.configs import COLUNAS_PREVIEW_PROTOCOLO_PRIMI
from backend.utils.database.db_gpkg import get_gpkg_connection
from backend.utils.database.db_validacion import get_db_connection

logger = logging.getLogger(__name__)

MODULO_PROTOCOLO_PRIMI = "protocolo_primi"
_IDENTIFICADOR_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _validar_identificador(nome: str, rotulo: str) -> str:
    if not nome or not _IDENTIFICADOR_RE.match(nome):
        raise ValueError(f"{rotulo} inválido: {nome!r}")
    return nome


def _colunas_permitidas_tabela(tabela: str) -> set[str]:
    permitidas = set(COLUNAS_PREVIEW_PROTOCOLO_PRIMI.get(tabela, []))
    if tabela == "61010100":
        permitidas.add("REQUERIMEN")
    return permitidas


def tabela_existe_db(cursor: sqlite3.Cursor, tabela: str) -> bool:
    """Verifica se uma tabela ou view existe na conexão SQLite."""
    row = cursor.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type IN ('table', 'view') AND name = ?
        LIMIT 1
        """,
        (tabela,),
    ).fetchone()
    return row is not None


def coluna_existe_db(cursor: sqlite3.Cursor, tabela: str, coluna: str) -> bool:
    """Verifica se uma coluna existe na tabela informada."""
    if not tabela_existe_db(cursor, tabela):
        return False
    tabela_segura = _validar_identificador(tabela, "Tabela")
    rows = cursor.execute(f'PRAGMA table_info("{tabela_segura}")').fetchall()
    return any(str(row[1]) == coluna for row in rows)


@contextmanager
def conexao_validacao_db() -> Iterator[sqlite3.Connection]:
    """Abre conexão segura com validacion.db usando a configuração central do projeto."""
    with get_db_connection() as conn:
        yield conn


@contextmanager
def abrir_gpkg() -> Iterator[sqlite3.Connection]:
    """Abre conexão com a base GeoPackage (.gpkg) via get_gpkg_connection()."""
    with get_gpkg_connection() as conexao:
        yield conexao


def montar_where_car(
    car_estadual: str | None = None,
    car_federal: str | None = None,
) -> tuple[str | None, list[str]]:
    """Monta cláusula WHERE parametrizada para NUMEROESTA e/ou CODIGO_CAR."""
    clausulas: list[str] = []
    params: list[str] = []

    if car_estadual:
        clausulas.append('"NUMEROESTA" = ?')
        params.append(car_estadual)

    if car_federal:
        clausulas.append('"CODIGO_CAR" = ?')
        params.append(car_federal)

    if not clausulas:
        return None, []

    return " AND ".join(clausulas), params


def verificar_correspondencia_car(
    cursor: sqlite3.Cursor,
    car_estadual: str,
    car_federal: str,
) -> bool:
    """Verifica se NUMEROESTA e CODIGO_CAR pertencem ao mesmo registro em 61010100."""
    if not car_estadual or not car_federal:
        return True

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM "61010100"
        WHERE "NUMEROESTA" = ? AND "CODIGO_CAR" = ?
        """,
        (car_estadual, car_federal),
    )
    linha = cursor.fetchone()
    return int(linha[0] if linha else 0) > 0


def contar_registros(
    cursor: sqlite3.Cursor,
    tabela: str,
    where_sql: str | None,
    params: list[Any],
) -> int:
    """Conta registros na tabela filtrada por where_sql."""
    if not where_sql:
        return 0
    tabela_segura = _validar_identificador(tabela, "Tabela")
    cursor.execute(
        f'SELECT COUNT(*) FROM "{tabela_segura}" WHERE {where_sql}',
        params,
    )
    linha = cursor.fetchone()
    return int(linha[0] if linha else 0)


def buscar_preview(
    cursor: sqlite3.Cursor,
    tabela: str,
    colunas: list[str],
    where_sql: str | None,
    params: list[Any],
    order_by_sql: str | None = None,
) -> list[tuple[Any, ...]]:
    """Busca linhas de prévia aplicando whitelist de colunas."""
    if not where_sql or not colunas:
        return []
    tabela_segura = _validar_identificador(tabela, "Tabela")
    permitidas = _colunas_permitidas_tabela(tabela_segura)
    colunas_seguras = [
        _validar_identificador(col, "Coluna")
        for col in colunas
        if col in permitidas
    ]
    if not colunas_seguras:
        return []

    if order_by_sql and "REQUERIMEN" in order_by_sql and "REQUERIMEN" not in colunas_seguras:
        if coluna_existe_db(cursor, tabela_segura, "REQUERIMEN"):
            colunas_seguras.append("REQUERIMEN")

    colunas_sql = ", ".join(f'"{col}"' for col in colunas_seguras)
    sql = f'SELECT {colunas_sql} FROM "{tabela_segura}" WHERE {where_sql}'
    if order_by_sql:
        sql += f" {order_by_sql}"

    cursor.execute(sql, params)
    return cursor.fetchall()


def buscar_areas_comparacao_car(
    cursor: sqlite3.Cursor,
    numeroesta: str,
) -> tuple[Any, Any]:
    """Busca AREA_HA vigente/mais recente em 61010100 e AREA_HA em 61010101."""
    cursor.execute(
        """
        SELECT "AREA_HA"
        FROM "61010100"
        WHERE "NUMEROESTA" = ?
        ORDER BY
            CASE
                WHEN "REQUERIMEN" IS NULL OR TRIM(CAST("REQUERIMEN" AS TEXT)) = '' THEN 0
                ELSE 1
            END DESC,
            CAST("REQUERIMEN" AS INTEGER) DESC,
            rowid DESC
        LIMIT 1
        """,
        (numeroesta,),
    )
    row_00 = cursor.fetchone()

    cursor.execute(
        'SELECT "AREA_HA" FROM "61010101" WHERE "NUMEROESTA" = ? LIMIT 1',
        (numeroesta,),
    )
    row_01 = cursor.fetchone()

    return (
        row_00[0] if row_00 else None,
        row_01[0] if row_01 else None,
    )


def buscar_registros_produtividade_apf(
    cursor: sqlite3.Cursor,
    car_estadual: str | None,
    car_federal: str | None,
) -> list[tuple[Any, Any]]:
    """Busca registros de APF em 61010700."""
    query = """
        SELECT "AREA_HECTA", "NUMERO_APF"
        FROM "61010700"
        WHERE 1=1
    """
    params: list[Any] = []

    if car_estadual and car_federal:
        query += ' AND ("NUMEROESTA" = ? OR "CODIGO_CAR" = ?)'
        params.extend([car_estadual, car_federal])
    elif car_estadual:
        query += ' AND "NUMEROESTA" = ?'
        params.append(car_estadual)
    elif car_federal:
        query += ' AND "CODIGO_CAR" = ?'
        params.append(car_federal)
    else:
        return []

    query += (
        " ORDER BY CASE WHEN instr(\"NUMERO_APF\", '/') > 0 "
        "THEN CAST(substr(\"NUMERO_APF\", instr(\"NUMERO_APF\", '/') + 1) AS INTEGER) "
        "ELSE 0 END DESC LIMIT 1"
    )

    cursor.execute(query, params)
    return cursor.fetchall()


def buscar_vertices_car(
    cursor: sqlite3.Cursor,
    car: str,
) -> list[tuple[Any, Any]]:
    """Busca pares (LATITUDE, LONGITUDE) da tabela 61019900 para um CAR."""
    cursor.execute(
        'SELECT "LATITUDE", "LONGITUDE" FROM "61019900" WHERE "NUMEROESTA" = ?',
        (car,),
    )
    return cursor.fetchall()


def salvar_calculo_distancia_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    origem: str,
    destino: str,
    distancia_km: float,
    status: str,
    aprovado: bool,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> tuple[int | None, bool]:
    """
    Salva ou atualiza cálculo de distância para (user_id, modulo, origem, destino).
    Retorna (id_registro, ja_existia).
    """
    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT id
            FROM pesquisas_calculos_distancia
            WHERE user_id = ? AND modulo = ? AND origem = ? AND destino = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, modulo, origem, destino),
        )
        existente = cursor.fetchone()
        aprovado_int = 1 if aprovado else 0

        if existente:
            calc_id = int(existente[0])
            cursor.execute(
                """
                UPDATE pesquisas_calculos_distancia
                SET distancia = ?,
                    status = ?,
                    aprovado = ?,
                    data_calculo = datetime('now')
                WHERE id = ? AND user_id = ? AND modulo = ?
                """,
                (distancia_km, status, aprovado_int, calc_id, user_id, modulo),
            )
            conn_val.commit()
            return calc_id, True

        cursor.execute(
            """
            INSERT INTO pesquisas_calculos_distancia (
                user_id,
                modulo,
                origem,
                destino,
                distancia,
                incluir_no_relatorio,
                status,
                aprovado,
                data_calculo
            ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, datetime('now'))
            """,
            (
                user_id,
                modulo,
                origem,
                destino,
                distancia_km,
                status,
                aprovado_int,
            ),
        )
        conn_val.commit()
        return int(cursor.lastrowid) if cursor.lastrowid else None, False
    finally:
        cursor.close()


def listar_calculos_distancia_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    origem: str | None = None,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> list[tuple[Any, ...]]:
    cursor = conn_val.cursor()
    try:
        if origem:
            cursor.execute(
                """
                SELECT id, origem, destino, distancia, incluir_no_relatorio, status, aprovado
                FROM pesquisas_calculos_distancia
                WHERE user_id = ? AND modulo = ? AND origem = ?
                ORDER BY id DESC
                """,
                (user_id, modulo, origem),
            )
        else:
            cursor.execute(
                """
                SELECT id, origem, destino, distancia, incluir_no_relatorio, status, aprovado
                FROM pesquisas_calculos_distancia
                WHERE user_id = ? AND modulo = ?
                ORDER BY id DESC
                """,
                (user_id, modulo),
            )
        return cursor.fetchall()
    finally:
        cursor.close()


def listar_distancias_relatorio_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> list[tuple[Any, Any, Any]]:
    """Lista (origem, destino, distancia) marcados para incluir no relatório."""
    cursor = conn_val.cursor()
    try:
        tabela_alvo = (
            "pesquisas_calculos_distancia"
            if tabela_existe_db(cursor, "pesquisas_calculos_distancia")
            else "calculos_distancia"
            if tabela_existe_db(cursor, "calculos_distancia")
            else None
        )
        if not tabela_alvo:
            return []

        if coluna_existe_db(cursor, tabela_alvo, "modulo"):
            cursor.execute(
                f"""
                SELECT origem, destino, distancia
                FROM {tabela_alvo}
                WHERE user_id = ? AND modulo = ? AND incluir_no_relatorio = 1
                ORDER BY rowid DESC
                """,
                (user_id, modulo),
            )
        else:
            cursor.execute(
                f"""
                SELECT origem, destino, distancia
                FROM {tabela_alvo}
                WHERE user_id = ? AND incluir_no_relatorio = 1
                ORDER BY rowid DESC
                """,
                (user_id,),
            )
        return cursor.fetchall()
    finally:
        cursor.close()


def excluir_calculo_distancia_db(
    conn_val: sqlite3.Connection,
    *,
    calculo_id: int | str,
    user_id: Any = None,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> int:
    """Remove um cálculo de distância específico (com ou sem filtro de user_id)."""
    cursor = conn_val.cursor()
    try:
        if user_id is not None:
            cursor.execute(
                """
                DELETE FROM pesquisas_calculos_distancia
                WHERE id = ? AND user_id = ? AND modulo = ?
                """,
                (calculo_id, user_id, modulo),
            )
        else:
            cursor.execute(
                """
                DELETE FROM pesquisas_calculos_distancia
                WHERE id = ? AND modulo = ?
                """,
                (calculo_id, modulo),
            )
        conn_val.commit()
        return int(cursor.rowcount or 0)
    finally:
        cursor.close()


def registrar_pesquisa_trabalho_escravo_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    cnpjcpf_limpo: str,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> bool:
    """
    Registra ou atualiza a consulta do CPF/CNPJ para (user_id, modulo).
    Retorna True se o CPF/CNPJ já estava salvo neste módulo para este usuário.
    """
    if not user_id or not cnpjcpf_limpo:
        return False

    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT id
            FROM pesquisas_trabalho_escravo
            WHERE user_id = ? AND modulo = ? AND cnpjcpf = ?
            LIMIT 1
            """,
            (user_id, modulo, cnpjcpf_limpo),
        )
        existente = cursor.fetchone()

        if existente:
            cursor.execute(
                """
                UPDATE pesquisas_trabalho_escravo
                SET data_pesquisa = datetime('now')
                WHERE id = ? AND user_id = ? AND modulo = ?
                """,
                (existente[0], user_id, modulo),
            )
            conn_val.commit()
            return True

        cursor.execute(
            """
            INSERT INTO pesquisas_trabalho_escravo (user_id, modulo, cnpjcpf, data_pesquisa)
            VALUES (?, ?, ?, datetime('now'))
            """,
            (user_id, modulo, cnpjcpf_limpo),
        )
        conn_val.commit()
        return False
    finally:
        cursor.close()


def listar_pesquisas_trabalho_escravo_usuario_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> list[str]:
    """Lista os CPFs/CNPJs já consultados e ainda não limpos pelo usuário no módulo."""
    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT cnpjcpf
            FROM pesquisas_trabalho_escravo
            WHERE user_id = ? AND modulo = ?
            ORDER BY data_pesquisa DESC, id DESC
            """,
            (user_id, modulo),
        )
        return [str(row[0]) for row in cursor.fetchall() if row and row[0]]
    finally:
        cursor.close()


def excluir_pesquisa_trabalho_escravo_db(
    conn_val: sqlite3.Connection,
    *,
    cnpjcpf_limpo: str,
    user_id: Any = None,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> int:
    """Remove registros da tabela pesquisas_trabalho_escravo para o CPF/CNPJ, usuário e módulo."""
    cursor = conn_val.cursor()
    try:
        if user_id is not None:
            cursor.execute(
                """
                DELETE FROM pesquisas_trabalho_escravo
                WHERE cnpjcpf = ? AND user_id = ? AND modulo = ?
                """,
                (cnpjcpf_limpo, user_id, modulo),
            )
        else:
            cursor.execute(
                """
                DELETE FROM pesquisas_trabalho_escravo
                WHERE cnpjcpf = ? AND modulo = ?
                """,
                (cnpjcpf_limpo, modulo),
            )
        conn_val.commit()
        return int(cursor.rowcount or 0)
    finally:
        cursor.close()


def buscar_casos_trabalho_escravo_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    cnpjcpf_limpo: str,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> list[tuple[Any, ...]]:
    """Busca registros de trabalho escravo filtrando por user_id, modulo e CNPJ/CPF consultado."""
    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT DISTINCT
                te.ano_acao_fiscal,
                te.uf,
                te.empregador,
                te.cnpjcpf,
                te.estabelecimento,
                te.trabalhadores_envolvidos,
                te.cnae,
                te.decisao_procedencia,
                te.inclusao_cadastro
            FROM trabalho_escravo te
            JOIN pesquisas_trabalho_escravo pte
              ON REPLACE(REPLACE(REPLACE(te.cnpjcpf, '.', ''), '-', ''), '/', '') = pte.cnpjcpf
            WHERE pte.user_id = ?
              AND pte.modulo = ?
              AND pte.cnpjcpf = ?
            ORDER BY pte.data_pesquisa DESC
            """,
            (user_id, modulo, cnpjcpf_limpo),
        )
        return cursor.fetchall()
    finally:
        cursor.close()


def contar_ocorrencias_trabalho_escravo_db(
    conn_val: sqlite3.Connection,
    *,
    cnpjcpf_limpo: str,
) -> int:
    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM trabalho_escravo
            WHERE REPLACE(REPLACE(REPLACE(cnpjcpf, '.', ''), '-', ''), '/', '') = ?
            """,
            (cnpjcpf_limpo,),
        )
        linha = cursor.fetchone()
        return int(linha[0] if linha else 0)
    finally:
        cursor.close()


def limpar_dados_protocolo_primi_usuario_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> dict[str, int]:
    """Remove pesquisas de distância, trabalho escravo e contexto do usuário no módulo."""
    cursor = conn_val.cursor()
    try:
        cursor.execute(
            "DELETE FROM pesquisas_calculos_distancia WHERE user_id = ? AND modulo = ?",
            (user_id, modulo),
        )
        removidos_distancia = int(cursor.rowcount or 0)

        cursor.execute(
            "DELETE FROM pesquisas_trabalho_escravo WHERE user_id = ? AND modulo = ?",
            (user_id, modulo),
        )
        removidos_trabalho_escravo = int(cursor.rowcount or 0)

        cursor.execute(
            "DELETE FROM pesquisas_car_estadual_federal WHERE user_id = ? AND modulo = ?",
            (user_id, modulo),
        )
        removidos_contexto = int(cursor.rowcount or 0)

        conn_val.commit()
        return {
            "calculos_distancia": removidos_distancia,
            "pesquisas_trabalho_escravo": removidos_trabalho_escravo,
            "contexto_pesquisa": removidos_contexto,
        }
    finally:
        cursor.close()


def salvar_contexto_car_usuario_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    car_estadual: str = "",
    car_federal: str = "",
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> None:
    """Salva ou atualiza o último CAR pesquisado para (user_id, modulo)."""
    if user_id is None or str(user_id).strip() == "":
        return

    car_est = (car_estadual or "").strip().upper()
    car_fed = (car_federal or "").strip().upper()
    if not car_est and not car_fed:
        return

    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT id, car_estadual, car_federal
            FROM pesquisas_car_estadual_federal
            WHERE user_id = ? AND modulo = ?
            LIMIT 1
            """,
            (user_id, modulo),
        )
        existente = cursor.fetchone()

        if existente:
            est_final = car_est or str(existente[1] or "")
            fed_final = car_fed or str(existente[2] or "")
            cursor.execute(
                """
                UPDATE pesquisas_car_estadual_federal
                SET car_estadual = ?,
                    car_federal = ?,
                    atualizado_em = datetime('now')
                WHERE id = ? AND user_id = ? AND modulo = ?
                """,
                (est_final, fed_final, existente[0], user_id, modulo),
            )
        else:
            cursor.execute(
                """
                INSERT INTO pesquisas_car_estadual_federal (
                    user_id,
                    modulo,
                    car_estadual,
                    car_federal,
                    atualizado_em
                ) VALUES (?, ?, ?, ?, datetime('now'))
                """,
                (user_id, modulo, car_est, car_fed),
            )

        conn_val.commit()
    finally:
        cursor.close()


def buscar_contexto_car_usuario_db(
    conn_val: sqlite3.Connection,
    *,
    user_id: Any,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
) -> tuple[str, str]:
    """Retorna (car_estadual, car_federal) salvos para (user_id, modulo)."""
    if user_id is None or str(user_id).strip() == "":
        return "", ""

    cursor = conn_val.cursor()
    try:
        cursor.execute(
            """
            SELECT car_estadual, car_federal
            FROM pesquisas_car_estadual_federal
            WHERE user_id = ? AND modulo = ?
            LIMIT 1
            """,
            (user_id, modulo),
        )
        row = cursor.fetchone()
        if not row:
            return "", ""
        return (
            str(row[0] or "").strip().upper(),
            str(row[1] or "").strip().upper(),
        )
    finally:
        cursor.close()