# backend/models/car_automatico/smtp_config_table.py
"""Criação e verificação incremental da tabela smtp_config."""

from __future__ import annotations

from backend.utils.database.db_validacion import get_db_connection, with_retry

TABELA_SMTP_CONFIG = "smtp_config"


def criar_tabela_smtp_config(cursor=None) -> None:
    """Cria a tabela smtp_config ou aplica alterações incrementais."""

    def _rodar(cur) -> None:
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='smtp_config'"
        )
        resultado = cur.fetchone()

        if not resultado:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS smtp_config(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER,
                    server TEXT DEFAULT 'smtp.gmail.com',
                    port INTEGER DEFAULT 587,
                    email TEXT,
                    password TEXT,
                    from_email TEXT,
                    enabled INTEGER DEFAULT 1,
                    smtp_server TEXT DEFAULT 'smtp.gmail.com',
                    smtp_port INTEGER DEFAULT 587,
                    smtp_email TEXT,
                    smtp_password TEXT,
                    smtp_enabled INTEGER DEFAULT 1,
                    criado_em TEXT,
                    atualizado_em TEXT
                )
                """
            )
            print("✅ Tabela smtp_config criada com sucesso!")
        else:
            cur.execute("PRAGMA table_info(smtp_config)")
            colunas = cur.fetchall()
            nomes_colunas = [col[1] for col in colunas]

            if "smtp_server" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN smtp_server TEXT"
                )
                print("✅ Coluna 'smtp_server' adicionada.")

            if "smtp_port" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN smtp_port INTEGER"
                )
                print("✅ Coluna 'smtp_port' adicionada.")

            if "smtp_email" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN smtp_email TEXT"
                )
                print("✅ Coluna 'smtp_email' adicionada.")

            if "smtp_password" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN smtp_password TEXT"
                )
                print("✅ Coluna 'smtp_password' adicionada.")

            if "smtp_enabled" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN smtp_enabled INTEGER"
                )
                print("✅ Coluna 'smtp_enabled' adicionada.")

            if "criado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN criado_em TEXT"
                )
                print("✅ Coluna 'criado_em' adicionada.")

            if "atualizado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN atualizado_em TEXT"
                )
                print("✅ Coluna 'atualizado_em' adicionada.")

            if "usuario_id" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE smtp_config ADD COLUMN usuario_id INTEGER"
                )
                print("✅ Coluna 'usuario_id' adicionada.")

            print("✅ Tabela smtp_config verificada!")

    if cursor is not None:
        _rodar(cursor)
        return

    def _op() -> None:
        with get_db_connection() as conn:
            cur = conn.cursor()
            try:
                _rodar(cur)
                conn.commit()
            finally:
                cur.close()

    with_retry(_op)