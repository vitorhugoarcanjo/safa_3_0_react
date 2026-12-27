"""ÍNDICES AUTOMÁTICOS — otimização de queries em validacion.db."""

from __future__ import annotations

import sqlite3

from backend.utils.database.db_validacion import get_db_connection


def criar_indices(cursor: sqlite3.Cursor | None = None) -> None:
    """Cria índices para otimizar consultas por módulo em validacion.db."""
    print("📊 Criando índices...")

    indices: list[tuple[str, str, str]] = [
        # AUDITORIA
        ("idx_auditoria_pesquisa_user_id", "auditoria_pesquisa", "user_id"),
        ("idx_auditoria_pesquisa_modulo", "auditoria_pesquisa", "modulo"),
        ("idx_auditoria_pesquisa_acao", "auditoria_pesquisa", "acao"),
        ("idx_auditoria_pesquisa_timestamp", "auditoria_pesquisa", "timestamp"),
        (
            "idx_auditoria_pesquisa_modulo_timestamp",
            "auditoria_pesquisa",
            "modulo, timestamp",
        ),
        (
            "idx_auditoria_pesquisa_user_timestamp",
            "auditoria_pesquisa",
            "user_id, timestamp",
        ),
        # USUÁRIOS
        ("idx_usuarios_tipo", "usuarios", "tipo"),
        ("idx_usuarios_ativo", "usuarios", "ativo"),
        ("idx_usuarios_email", "usuarios", "email"),
        # PESQUISAS DE CÁLCULOS DE DISTÂNCIA
        (
            "idx_pesquisas_dist_user_id",
            "pesquisas_calculos_distancia",
            "user_id",
        ),
        (
            "idx_pesquisas_dist_user_modulo",
            "pesquisas_calculos_distancia",
            "user_id, modulo",
        ),
        (
            "idx_pesquisas_dist_origem_destino",
            "pesquisas_calculos_distancia",
            "origem, destino",
        ),
        # TRABALHO ESCRAVO E PESQUISAS
        ("idx_trabalho_escravo_cnpjcpf", "trabalho_escravo", "cnpjcpf"),
        ("idx_trabalho_escravo_uf", "trabalho_escravo", "uf"),
        (
            "idx_pesquisas_te_user_modulo",
            "pesquisas_trabalho_escravo",
            "user_id, modulo",
        ),
        (
            "idx_pesquisas_te_user_modulo_cnpjcpf",
            "pesquisas_trabalho_escravo",
            "user_id, modulo, cnpjcpf",
        ),

        # CONTROLE BASE GPKG
        ("idx_controle_base_gpkg_ativo", "controle_base_gpkg", "ativo"),
        ("idx_controle_base_gpkg_origem", "controle_base_gpkg", "origem"),
    ]

    def _aplicar(cur: sqlite3.Cursor) -> None:
        for nome, tabela, colunas in indices:
            try:
                cur.execute(
                    f"CREATE INDEX IF NOT EXISTS {nome} ON {tabela}({colunas})"
                )
                print(f"  ✅ Índice {nome}")
            except Exception as e:
                print(f"  ⚠️ Erro ao criar {nome}: {e}")

    if cursor is not None:
        _aplicar(cursor)
    else:
        with get_db_connection() as conn:
            _aplicar(conn.cursor())
            conn.commit()

    print("✅ Índices criados/verificados!")