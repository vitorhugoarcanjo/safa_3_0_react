# backend/models/trabalho_escravo/trabalho_escravo.py
"""Definição e inicialização da tabela trabalho_escravo em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

COLUNAS_ESPERADAS: dict[str, str] = {
    "ano_acao_fiscal": "TEXT",
    "uf": "TEXT",
    "empregador": "TEXT",
    "cnpjcpf": "TEXT",
    "estabelecimento": "TEXT",
    "trabalhadores_envolvidos": "TEXT",
    "cnae": "TEXT",
    "decisao_procedencia": "TEXT",
    "inclusao_cadastro": "TEXT",
}

############################################
# --- Criação e evolução da tabela trabalho_escravo ---
############################################


def criar_tabela_trabalho_escravo() -> None:
    """Cria a tabela trabalho_escravo se não existir e garante as colunas esperadas."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'trabalho_escravo'"
        )
        tabela_existe = cursor.fetchone() is not None

        if not tabela_existe:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS trabalho_escravo (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ano_acao_fiscal TEXT,
                    uf TEXT,
                    empregador TEXT,
                    cnpjcpf TEXT,
                    estabelecimento TEXT,
                    trabalhadores_envolvidos TEXT,
                    cnae TEXT,
                    decisao_procedencia TEXT,
                    inclusao_cadastro TEXT
                )
                """
            )
        else:
            cursor.execute("PRAGMA table_info(trabalho_escravo)")
            colunas_existentes = {col[1] for col in cursor.fetchall()}

            for coluna, tipo_sql in COLUNAS_ESPERADAS.items():
                if coluna not in colunas_existentes:
                    cursor.execute(
                        f"ALTER TABLE trabalho_escravo ADD COLUMN {coluna} {tipo_sql}"
                    )

        conn.commit()