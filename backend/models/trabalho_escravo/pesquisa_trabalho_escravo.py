"""Definição e inicialização da tabela pesquisas_trabalho_escravo em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

COLUNAS_PESQUISA_ESPERADAS: dict[str, str] = {
    "user_id": "INTEGER NOT NULL",
    "modulo": "TEXT NOT NULL DEFAULT 'boi_na_linha'",
    "cnpjcpf": "TEXT NOT NULL",
    "data_pesquisa": "TEXT NOT NULL DEFAULT (datetime('now'))",
}


def criar_tabela_pesquisas_trabalho_escravo() -> None:
    """Cria a tabela unificada pesquisas_trabalho_escravo por user_id, modulo e cnpjcpf."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS pesquisas_trabalho_escravo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                modulo TEXT NOT NULL DEFAULT 'boi_na_linha',
                cnpjcpf TEXT NOT NULL,
                data_pesquisa TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, modulo, cnpjcpf),
                FOREIGN KEY(user_id) REFERENCES usuarios(id)
            )
            """
        )

        cursor.execute("PRAGMA table_info(pesquisas_trabalho_escravo)")
        colunas_existentes = {col[1] for col in cursor.fetchall()}

        for coluna, tipo_sql in COLUNAS_PESQUISA_ESPERADAS.items():
            if coluna not in colunas_existentes:
                cursor.execute(
                    f"ALTER TABLE pesquisas_trabalho_escravo ADD COLUMN {coluna} {tipo_sql}"
                )

        cursor.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_pesquisas_te_user_modulo_doc
            ON pesquisas_trabalho_escravo (user_id, modulo, cnpjcpf)
            """
        )

        conn.commit()