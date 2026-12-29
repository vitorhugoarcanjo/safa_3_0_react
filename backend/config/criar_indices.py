"""ÍNDICES AUTOMÁTICOS — otimização de queries em validacion.db."""

from __future__ import annotations

import sqlite3

from backend.utils.database.db_validacion import get_db_connection


def _tabela_existe(cursor: sqlite3.Cursor, tabela: str) -> bool:
    cursor.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (tabela,),
    )
    return cursor.fetchone() is not None


def _colunas_da_tabela(cursor: sqlite3.Cursor, tabela: str) -> set[str]:
    cursor.execute(f"PRAGMA table_info({tabela})")
    return {col[1] for col in cursor.fetchall()}


def _tem_duplicidade(
    cursor: sqlite3.Cursor,
    tabela: str,
    colunas: str,
) -> bool:
    """Detecta duplicidade que impediria um UNIQUE INDEX.

    No SQLite, NULL não entra na regra de unicidade. Por isso a checagem
    ignora linhas com qualquer coluna nula, igual ao UNIQUE INDEX.
    """
    partes = [parte.strip() for parte in colunas.split(",")]
    nao_nulos = " AND ".join(f"{coluna} IS NOT NULL" for coluna in partes)
    agrupamento = ", ".join(partes)
    cursor.execute(
        f"""
        SELECT 1
        FROM {tabela}
        WHERE {nao_nulos}
        GROUP BY {agrupamento}
        HAVING COUNT(*) > 1
        LIMIT 1
        """
    )
    return cursor.fetchone() is not None


def criar_indices(cursor: sqlite3.Cursor | None = None) -> None:
    """Cria índices para otimizar consultas por módulo em validacion.db."""
    print("📊 Criando índices...")

    # nome, tabela, colunas, unique
    # idx_pesquisas_te_user_modulo_cnpjcpf e idx_pesquisas_te_user_modulo_doc
    # cobrem as mesmas colunas. O primeiro é índice de consulta; o segundo
    # aplica a regra UNIQUE. Os dois permanecem: se houver duplicidade antiga,
    # o UNIQUE é adiado e a consulta continua indexada.
    indices: list[tuple[str, str, str, bool]] = [
        # AUDITORIA
        ("idx_auditoria_pesquisa_user_id", "auditoria_pesquisa", "user_id", False),
        ("idx_auditoria_pesquisa_modulo", "auditoria_pesquisa", "modulo", False),
        ("idx_auditoria_pesquisa_acao", "auditoria_pesquisa", "acao", False),
        ("idx_auditoria_pesquisa_timestamp", "auditoria_pesquisa", "timestamp", False),
        (
            "idx_auditoria_pesquisa_modulo_timestamp",
            "auditoria_pesquisa",
            "modulo, timestamp",
            False,
        ),
        (
            "idx_auditoria_pesquisa_user_timestamp",
            "auditoria_pesquisa",
            "user_id, timestamp",
            False,
        ),
        # USUÁRIOS
        ("idx_usuarios_tipo", "usuarios", "tipo", False),
        ("idx_usuarios_ativo", "usuarios", "ativo", False),
        ("idx_usuarios_email", "usuarios", "email", False),
        (
            "idx_usuarios_online_acesso",
            "usuarios",
            "esta_online, ultimo_acesso",
            False,
        ),
        # PESQUISAS DE CÁLCULOS DE DISTÂNCIA
        (
            "idx_pesquisas_dist_user_id",
            "pesquisas_calculos_distancia",
            "user_id",
            False,
        ),
        (
            "idx_pesquisas_dist_user_modulo",
            "pesquisas_calculos_distancia",
            "user_id, modulo",
            False,
        ),
        (
            "idx_pesquisas_dist_origem_destino",
            "pesquisas_calculos_distancia",
            "origem, destino",
            False,
        ),
        (
            "idx_pesquisas_dist_user_modulo_origem_destino",
            "pesquisas_calculos_distancia",
            "user_id, modulo, origem, destino",
            True,
        ),
        # TRABALHO ESCRAVO E PESQUISAS
        ("idx_trabalho_escravo_cnpjcpf", "trabalho_escravo", "cnpjcpf", False),
        ("idx_trabalho_escravo_uf", "trabalho_escravo", "uf", False),
        (
            "idx_pesquisas_te_user_modulo",
            "pesquisas_trabalho_escravo",
            "user_id, modulo",
            False,
        ),
        (
            "idx_pesquisas_te_user_modulo_cnpjcpf",
            "pesquisas_trabalho_escravo",
            "user_id, modulo, cnpjcpf",
            False,
        ),
        (
            "idx_pesquisas_te_user_modulo_doc",
            "pesquisas_trabalho_escravo",
            "user_id, modulo, cnpjcpf",
            True,
        ),
        # CONTEXTO CAR ESTADUAL/FEDERAL
        (
            "idx_pesquisas_car_estadual_federal_user_modulo",
            "pesquisas_car_estadual_federal",
            "user_id, modulo",
            True,
        ),
        # CONTROLE BASE GPKG
        ("idx_controle_base_gpkg_ativo", "controle_base_gpkg", "ativo", False),
        ("idx_controle_base_gpkg_origem", "controle_base_gpkg", "origem", False),
        # CAR AUTOMÁTICO
        ("idx_smtp_config_usuario", "smtp_config", "usuario_id", False),
        (
            "idx_car_auto_config_usuario",
            "car_auto_configuracoes",
            "usuario_id",
            True,
        ),
        ("idx_car_auto_usuario", "car_envio_automatico", "usuario_id", False),
        (
            "idx_car_auto_ativo_envio",
            "car_envio_automatico",
            "ativo, enviar_auto, status_envio",
            False,
        ),
        ("idx_car_auto_estadual", "car_envio_automatico", "car_estadual", False),
    ]

    def _aplicar(cur: sqlite3.Cursor) -> None:
        for nome, tabela, colunas, unico in indices:
            if not _tabela_existe(cur, tabela):
                print(f"  ⚠️ Tabela {tabela} ausente; índice {nome} adiado.")
                continue

            existentes = _colunas_da_tabela(cur, tabela)
            necessarias = [parte.strip() for parte in colunas.split(",")]
            faltando = [coluna for coluna in necessarias if coluna not in existentes]
            if faltando:
                print(
                    f"  ⚠️ Índice {nome} adiado; faltam colunas: {', '.join(faltando)}"
                )
                continue

            if unico and _tem_duplicidade(cur, tabela, colunas):
                print(
                    f"  ⚠️ Índice UNIQUE {nome} adiado; há registros duplicados em {tabela}({colunas})."
                )
                continue

            tipo = "UNIQUE INDEX" if unico else "INDEX"
            cur.execute(
                f"CREATE {tipo} IF NOT EXISTS {nome} ON {tabela}({colunas})"
            )
            print(f"  ✅ Índice {nome}")

    if cursor is not None:
        _aplicar(cursor)
    else:
        with get_db_connection() as conn:
            _aplicar(conn.cursor())
            conn.commit()

    print("✅ Índices criados/verificados!")
