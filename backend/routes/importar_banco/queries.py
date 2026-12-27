# backend/routes/importar_banco/queries.py
"""Consultas SQL em validacion.db (controle de atualizações) e leitura de schema em .gpkg."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.models.importar_banco.controle_base_gpkg import TABELA_CONTROLE_BASE_GPKG
from backend.utils.database.db_validacion import get_db_connection


def buscar_controle_ativo_db() -> sqlite3.Row | None:
    """Retorna o registro ativo mais recente de controle_base_gpkg em validacion.db."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT *
                FROM {TABELA_CONTROLE_BASE_GPKG}
                WHERE ativo = 1
                ORDER BY id DESC
                LIMIT 1
                """
            )
            return cursor.fetchone()
        finally:
            cursor.close()


def listar_historico_atualizacoes_db(
    *,
    origem: str | None = None,
    busca: str | None = None,
    limite: int = 100,
) -> list[sqlite3.Row]:
    """Lista histórico de atualizações/ajustes da base GeoPackage em validacion.db."""
    clausulas: list[str] = []
    params: list[Any] = []

    if origem:
        clausulas.append("LOWER(origem) = ?")
        params.append(origem.strip().lower())

    if busca:
        termo = f"%{busca.strip().lower()}%"
        clausulas.append(
            "("
            "LOWER(arquivo_nome) LIKE ? OR "
            "LOWER(arquivo_original) LIKE ? OR "
            "LOWER(COALESCE(usuario_nome, '')) LIKE ? OR "
            "LOWER(COALESCE(observacao, '')) LIKE ?"
            ")"
        )
        params.extend([termo, termo, termo, termo])

    where_sql = f"WHERE {' AND '.join(clausulas)}" if clausulas else ""
    limite_seguro = max(1, min(int(limite), 200))

    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT *
                FROM {TABELA_CONTROLE_BASE_GPKG}
                {where_sql}
                ORDER BY id DESC
                LIMIT ?
                """,
                [*params, limite_seguro],
            )
            return cursor.fetchall()
        finally:
            cursor.close()


def registrar_atualizacao_base_db(
    *,
    arquivo_nome: str,
    arquivo_original: str,
    caminho_arquivo: str,
    tamanho_bytes: int,
    origem: str,
    status: str,
    data_referencia_base: str,
    total_tabelas: int,
    total_avisos: int,
    resumo: dict[str, Any],
    observacao: str | None,
    usuario_id: Any,
    usuario_nome: str | None,
) -> int:
    """Inativa registros anteriores e grava a nova atualização ativa da base .gpkg."""
    resumo_json = json.dumps(resumo, ensure_ascii=False)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                UPDATE {TABELA_CONTROLE_BASE_GPKG}
                SET ativo = 0,
                    status = CASE WHEN status = 'ATIVO' THEN 'HISTORICO' ELSE status END,
                    atualizado_em = datetime('now', 'localtime')
                WHERE ativo = 1
                """
            )
            cursor.execute(
                f"""
                INSERT INTO {TABELA_CONTROLE_BASE_GPKG} (
                    arquivo_nome,
                    arquivo_original,
                    caminho_arquivo,
                    tamanho_bytes,
                    origem,
                    status,
                    ativo,
                    data_referencia_base,
                    total_tabelas,
                    total_avisos,
                    resumo_json,
                    observacao,
                    usuario_id,
                    usuario_nome,
                    criado_em,
                    atualizado_em
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?,
                    datetime('now', 'localtime'),
                    datetime('now', 'localtime')
                )
                """,
                (
                    arquivo_nome,
                    arquivo_original,
                    caminho_arquivo,
                    int(tamanho_bytes),
                    origem,
                    status,
                    data_referencia_base,
                    int(total_tabelas),
                    int(total_avisos),
                    resumo_json,
                    observacao,
                    usuario_id,
                    usuario_nome,
                ),
            )
            conn.commit()
            return int(cursor.lastrowid or 0)
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def atualizar_data_referencia_ativa_db(
    *,
    registro_id: int,
    data_referencia_base: str,
    observacao: str | None,
) -> None:
    """Atualiza somente a data de referência (e observação opcional) do registro ativo."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            if observacao is not None:
                cursor.execute(
                    f"""
                    UPDATE {TABELA_CONTROLE_BASE_GPKG}
                    SET data_referencia_base = ?,
                        observacao = ?,
                        atualizado_em = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (data_referencia_base, observacao, registro_id),
                )
            else:
                cursor.execute(
                    f"""
                    UPDATE {TABELA_CONTROLE_BASE_GPKG}
                    SET data_referencia_base = ?,
                        atualizado_em = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (data_referencia_base, registro_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def listar_tabelas_e_colunas_gpkg(caminho_banco: str) -> dict[str, set[str]]:
    """Lê todas as tabelas não internas e seus respectivos conjuntos de colunas em um .gpkg."""
    conn = sqlite3.connect(f"file:{caminho_banco}?mode=ro", uri=True, timeout=30)
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )
            tabelas = [str(row[0]) for row in cursor.fetchall()]
            mapa: dict[str, set[str]] = {}
            for tabela in tabelas:
                tabela_segura = tabela.replace('"', '""')
                cursor.execute(f'PRAGMA table_info("{tabela_segura}")')
                mapa[tabela] = {str(col[1]) for col in cursor.fetchall()}
            return mapa
        finally:
            cursor.close()
    finally:
        conn.close()


def contar_ocorrencias_encoding_corrompido(
    caminho_banco: str,
    tabela: str,
    coluna: str,
) -> int:
    """Conta registros que contêm caractere de substituição U+FFFD ('')."""
    conn = sqlite3.connect(f"file:{caminho_banco}?mode=ro", uri=True, timeout=30)
    try:
        cursor = conn.cursor()
        try:
            tabela_segura = tabela.replace('"', '""')
            coluna_segura = coluna.replace('"', '""')
            cursor.execute(
                f'SELECT COUNT(*) FROM "{tabela_segura}" WHERE "{coluna_segura}" LIKE ?',
                ("%\ufffd%",),
            )
            row = cursor.fetchone()
            return int(row[0] if row else 0)
        finally:
            cursor.close()
    finally:
        conn.close()


def contar_registros_municipios_gpkg(caminho_banco: str) -> int:
    """Retorna quantos registros existem na tabela municipios (ou 0 se não existir)."""
    conn = sqlite3.connect(f"file:{caminho_banco}?mode=ro", uri=True, timeout=30)
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='municipios' LIMIT 1"
            )
            if cursor.fetchone() is None:
                return 0
            cursor.execute("SELECT COUNT(*) FROM municipios")
            row = cursor.fetchone()
            return int(row[0] if row else 0)
        finally:
            cursor.close()
    finally:
        conn.close()