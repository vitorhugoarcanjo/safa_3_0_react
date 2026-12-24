# backend\routes\analise_imovel_rural\queries.py
"""Consultas SQL puras sobre a base GeoPackage (.gpkg) de Análise Ambiental."""

import re
import sqlite3
from typing import Any

from backend.routes.analise_imovel_rural.configs import COLUNAS_PREVIEW, NOMES_TABELAS
from backend.utils.database.db_gpkg import get_gpkg_connection

_IDENTIFICADOR_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _validar_identificador(nome: str, rotulo: str) -> str:
    if not nome or not _IDENTIFICADOR_RE.match(nome):
        raise ValueError(f"{rotulo} inválido: {nome!r}")
    return nome


def _colunas_permitidas_tabela(tabela: str) -> set[str]:
    permitidas = set(COLUNAS_PREVIEW.get(tabela, []))
    if tabela == "61010100":
        permitidas.add("REQUERIMEN")
    return permitidas


def montar_where(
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
    """Verifica se NUMEROESTA e CODIGO_CAR pertencem ao mesmo registro na tabela 61010100."""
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
    total = linha[0] if linha else 0
    return total > 0


def contar_registros(
    cursor: sqlite3.Cursor,
    tabela: str,
    where_sql: str | None,
    params: list[Any],
) -> int:
    """Conta registros da tabela filtrados por where_sql."""
    if not where_sql:
        return 0
    tabela_segura = _validar_identificador(tabela, "Tabela")
    cursor.execute(
        f'SELECT COUNT(*) FROM "{tabela_segura}" WHERE {where_sql}',
        params,
    )
    linha = cursor.fetchone()
    return int(linha[0]) if linha else 0


def contar_registros_dla(
    cursor: sqlite3.Cursor,
    tabela: str,
    where_sql: str | None,
    params: list[Any],
) -> int:
    """Conta registros únicos da DLA (61010500) agrupados por AREA e CODDLA."""
    if not where_sql:
        return 0
    tabela_segura = _validar_identificador(tabela, "Tabela")
    cursor.execute(
        f"""
        SELECT COUNT(*) FROM (
            SELECT MIN(rowid)
            FROM "{tabela_segura}"
            WHERE {where_sql}
            GROUP BY "AREA", "CODDLA"
        )
        """,
        params,
    )
    linha = cursor.fetchone()
    return int(linha[0]) if linha else 0


def buscar_preview(
    cursor: sqlite3.Cursor,
    tabela: str,
    colunas: list[str],
    where_sql: str | None,
    params: list[Any],
) -> list[tuple[Any, ...]]:
    """Busca linhas de prévia para as colunas informadas."""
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

    colunas_sql = ", ".join(f'"{col}"' for col in colunas_seguras)
    cursor.execute(
        f'SELECT {colunas_sql} FROM "{tabela_segura}" WHERE {where_sql}',
        params,
    )
    return cursor.fetchall()


def buscar_preview_dla_sem_duplicidade(
    cursor: sqlite3.Cursor,
    tabela: str,
    colunas: list[str],
    where_sql: str | None,
    params: list[Any],
) -> list[tuple[Any, ...]]:
    """Busca prévia da DLA (61010500) removendo duplicidades por AREA + CODDLA via MIN(rowid)."""
    if not where_sql or not colunas:
        return []
    if tabela != "61010500":
        return buscar_preview(cursor, tabela, colunas, where_sql, params)

    tabela_segura = _validar_identificador(tabela, "Tabela")
    permitidas = _colunas_permitidas_tabela(tabela_segura)
    colunas_seguras = [
        _validar_identificador(col, "Coluna")
        for col in colunas
        if col in permitidas
    ]
    if not colunas_seguras:
        return []

    colunas_sql = ", ".join(f'a."{col}"' for col in colunas_seguras)
    cursor.execute(
        f"""
        SELECT {colunas_sql}
        FROM "{tabela_segura}" AS a
        WHERE rowid = (
            SELECT MIN(rowid)
            FROM "{tabela_segura}" AS b
            WHERE b."AREA" = a."AREA"
              AND b."CODDLA" = a."CODDLA"
        )
        AND {where_sql}
        """,
        params,
    )
    return cursor.fetchall()


def buscar_preview_atp_ordenado(
    cursor: sqlite3.Cursor,
    tabela: str,
    colunas: list[str],
    where_sql: str | None,
    params: list[Any],
) -> list[tuple[Any, ...]]:
    """Busca prévia da ATP SIMCAR (61010100) ordenada por REQUERIMEN DESC."""
    if not where_sql or not colunas:
        return []
    if tabela != "61010100":
        return buscar_preview(cursor, tabela, colunas, where_sql, params)

    tabela_segura = _validar_identificador(tabela, "Tabela")
    permitidas = _colunas_permitidas_tabela(tabela_segura)
    colunas_seguras = [
        _validar_identificador(col, "Coluna")
        for col in colunas
        if col in permitidas
    ]
    if not colunas_seguras:
        return []

    colunas_sql = ", ".join(f'"{col}"' for col in colunas_seguras)
    cursor.execute(
        f'SELECT {colunas_sql} FROM "{tabela_segura}" WHERE {where_sql} ORDER BY "REQUERIMEN" DESC',
        params,
    )
    return cursor.fetchall()


def obter_nome_tabela(tabela: str) -> str:
    """Retorna nome amigável configurado ou o próprio código da tabela."""
    return NOMES_TABELAS.get(tabela, tabela)


def abrir_conexao_gpkg() -> sqlite3.Connection:
    """Abre conexão com a base GeoPackage (.gpkg) configurada no projeto."""
    return get_gpkg_connection()