"""Definição e inicialização da tabela pesquisas_calculos_distancia em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

COLUNAS_PESQUISA_DISTANCIA_ESPERADAS: dict[str, str] = {
    "user_id": "INTEGER NOT NULL",
    "modulo": "TEXT NOT NULL DEFAULT 'boi_na_linha'",
    "origem": "TEXT NOT NULL",
    "destino": "TEXT NOT NULL",
    "distancia": "REAL NOT NULL",
    "incluir_no_relatorio": "INTEGER NOT NULL DEFAULT 1",
    "status": "TEXT",
    "aprovado": "INTEGER NOT NULL DEFAULT 1",
    "data_calculo": "TEXT NOT NULL DEFAULT (datetime('now'))",
}


def criar_tabela_calculos_distancia() -> None:
    """Cria a tabela pesquisas_calculos_distancia se não existir e garante as colunas esperadas."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS pesquisas_calculos_distancia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                modulo TEXT NOT NULL DEFAULT 'boi_na_linha',
                origem TEXT NOT NULL,
                destino TEXT NOT NULL,
                distancia REAL NOT NULL,
                incluir_no_relatorio INTEGER NOT NULL DEFAULT 1,
                status TEXT,
                aprovado INTEGER NOT NULL DEFAULT 1,
                data_calculo TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, modulo, origem, destino),
                FOREIGN KEY(user_id) REFERENCES usuarios(id)
            )
            """
        )

        cursor.execute("PRAGMA table_info(pesquisas_calculos_distancia)")
        colunas_existentes = {col[1] for col in cursor.fetchall()}

        for coluna, tipo_sql in COLUNAS_PESQUISA_DISTANCIA_ESPERADAS.items():
            if coluna not in colunas_existentes:
                cursor.execute(
                    f"ALTER TABLE pesquisas_calculos_distancia ADD COLUMN {coluna} {tipo_sql}"
                )

        cursor.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_pesquisas_dist_user_modulo_origem_destino
            ON pesquisas_calculos_distancia (user_id, modulo, origem, destino)
            """
        )

        conn.commit()