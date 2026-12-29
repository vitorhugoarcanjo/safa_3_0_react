# backend/models/auth/usuario.py
"""Definição e inicialização da tabela de usuários em validacion.db."""

from backend.utils.database.db_validacion import get_db_connection

############################################
# --- Criação e evolução da tabela usuarios ---
############################################

COLUNAS_EVOLUCAO: tuple[tuple[str, str], ...] = (
    ("acesso_car_automatico", "INTEGER NOT NULL DEFAULT 0"),
    ("ativo", "INTEGER NOT NULL DEFAULT 1"),
    ("esta_online", "INTEGER NOT NULL DEFAULT 0"),
    ("ultimo_login", "TEXT"),
    ("ultimo_acesso", "TEXT"),
)


def criar_tabela_usuarios() -> None:
    """Cria a tabela usuarios se não existir e garante colunas de evolução."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                tipo TEXT NOT NULL,
                email TEXT,
                telefone TEXT,
                endereco TEXT,
                acesso_car_automatico INTEGER NOT NULL DEFAULT 0,
                ativo INTEGER NOT NULL DEFAULT 1,
                esta_online INTEGER NOT NULL DEFAULT 0,
                ultimo_login TEXT,
                ultimo_acesso TEXT
            )
            """
        )

        cursor.execute("PRAGMA table_info(usuarios)")
        colunas = {col[1] for col in cursor.fetchall()}

        for nome, definicao in COLUNAS_EVOLUCAO:
            if nome not in colunas:
                cursor.execute(
                    f"ALTER TABLE usuarios ADD COLUMN {nome} {definicao}"
                )

        conn.commit()
