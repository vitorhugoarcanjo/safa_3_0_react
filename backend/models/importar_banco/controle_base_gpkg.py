# backend/models/importar_banco/controle_base_gpkg.py
"""Definição e inicialização da tabela controle_base_gpkg em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

TABELA_CONTROLE_BASE_GPKG = "controle_base_gpkg"

COLUNAS_ESPERADAS: dict[str, str] = {
    "arquivo_nome": "TEXT NOT NULL",
    "arquivo_original": "TEXT NOT NULL",
    "caminho_arquivo": "TEXT NOT NULL",
    "tamanho_bytes": "INTEGER NOT NULL DEFAULT 0",
    "origem": "TEXT NOT NULL DEFAULT 'manual'",
    "status": "TEXT NOT NULL DEFAULT 'ATIVO'",
    "ativo": "INTEGER NOT NULL DEFAULT 1",
    "data_referencia_base": "TEXT NOT NULL",
    "total_tabelas": "INTEGER NOT NULL DEFAULT 0",
    "total_avisos": "INTEGER NOT NULL DEFAULT 0",
    "resumo_json": "TEXT",
    "observacao": "TEXT",
    "usuario_id": "INTEGER",
    "usuario_nome": "TEXT",
    "criado_em": "TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))",
    "atualizado_em": "TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))",
}


def criar_tabela_controle_base_gpkg() -> None:
    """Cria a tabela controle_base_gpkg se não existir e garante as colunas esperadas."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABELA_CONTROLE_BASE_GPKG} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                arquivo_nome TEXT NOT NULL,
                arquivo_original TEXT NOT NULL,
                caminho_arquivo TEXT NOT NULL,
                tamanho_bytes INTEGER NOT NULL DEFAULT 0,
                origem TEXT NOT NULL DEFAULT 'manual',
                status TEXT NOT NULL DEFAULT 'ATIVO',
                ativo INTEGER NOT NULL DEFAULT 1,
                data_referencia_base TEXT NOT NULL,
                total_tabelas INTEGER NOT NULL DEFAULT 0,
                total_avisos INTEGER NOT NULL DEFAULT 0,
                resumo_json TEXT,
                observacao TEXT,
                usuario_id INTEGER,
                usuario_nome TEXT,
                criado_em TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                atualizado_em TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
            )
            """
        )

        cursor.execute(f"PRAGMA table_info({TABELA_CONTROLE_BASE_GPKG})")
        colunas_existentes = {col[1] for col in cursor.fetchall()}

        for coluna, tipo_sql in COLUNAS_ESPERADAS.items():
            if coluna not in colunas_existentes:
                cursor.execute(
                    f"ALTER TABLE {TABELA_CONTROLE_BASE_GPKG} ADD COLUMN {coluna} {tipo_sql}"
                )

        conn.commit()