# backend/models/auditoria/auditoria_pesquisa.py
"""Definição e inicialização da tabela de auditoria enxuta em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

TABELA_AUDITORIA = "auditoria_pesquisa"


def criar_tabela_auditoria_pesquisa() -> None:
    """Cria a tabela de auditoria com colunas base e detalhes_json."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABELA_AUDITORIA} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                modulo TEXT NOT NULL DEFAULT 'geral',
                acao TEXT NOT NULL DEFAULT 'EVENTO',
                status_geral TEXT,
                detalhes_json TEXT,
                timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                ip_address TEXT,
                user_agent TEXT
            )
            """
        )

        cursor.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{TABELA_AUDITORIA}_user_id ON {TABELA_AUDITORIA}(user_id)"
        )
        cursor.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{TABELA_AUDITORIA}_modulo ON {TABELA_AUDITORIA}(modulo)"
        )
        cursor.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{TABELA_AUDITORIA}_timestamp ON {TABELA_AUDITORIA}(timestamp)"
        )

        conn.commit()