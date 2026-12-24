"""Definição e inicialização da tabela de contexto de pesquisa por usuário e módulo."""

from backend.utils.database.db_validacion import get_db_connection

TABELA_CONTEXTO_PESQUISA = "pesquisas_car_estadual_federal"

COLUNAS_CONTEXTO_ESPERADAS: dict[str, str] = {
    "user_id": "INTEGER NOT NULL",
    "modulo": "TEXT NOT NULL",
    "car_estadual": "TEXT NOT NULL DEFAULT ''",
    "car_federal": "TEXT NOT NULL DEFAULT ''",
    "atualizado_em": "TEXT NOT NULL DEFAULT (datetime('now'))",
}


def criar_tabela_contexto_pesquisa() -> None:
    """Cria a tabela de último contexto/CAR por (user_id, modulo) e garante colunas."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABELA_CONTEXTO_PESQUISA} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                modulo TEXT NOT NULL,
                car_estadual TEXT NOT NULL DEFAULT '',
                car_federal TEXT NOT NULL DEFAULT '',
                atualizado_em TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, modulo),
                FOREIGN KEY(user_id) REFERENCES usuarios(id)
            )
            """
        )

        cursor.execute(f"PRAGMA table_info({TABELA_CONTEXTO_PESQUISA})")
        colunas_existentes = {col[1] for col in cursor.fetchall()}

        for coluna, tipo_sql in COLUNAS_CONTEXTO_ESPERADAS.items():
            if coluna not in colunas_existentes:
                cursor.execute(
                    f"ALTER TABLE {TABELA_CONTEXTO_PESQUISA} ADD COLUMN {coluna} {tipo_sql}"
                )

        cursor.execute(
            f"""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_pesquisas_car_estadual_federal_user_modulo
            ON {TABELA_CONTEXTO_PESQUISA} (user_id, modulo)
            """
        )

        conn.commit()