# backend/models/car_automatico/car_auto_configuracoes_table.py
"""Criação e verificação incremental da tabela car_auto_configuracoes."""

from __future__ import annotations

from backend.utils.database.db_validacion import get_db_connection, with_retry

TABELA_CAR_AUTO_CONFIGURACOES = "car_auto_configuracoes"


def criar_tabela_car_auto_configuracoes(cursor=None) -> None:
    """Cria a tabela car_auto_configuracoes ou aplica alterações incrementais."""

    def _rodar(cur) -> None:
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_auto_configuracoes'"
        )
        resultado = cur.fetchone()

        if not resultado:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS car_auto_configuracoes(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    email_padrao TEXT DEFAULT '',
                    frequencia_envio TEXT DEFAULT 'semanal',
                    dia_envio INTEGER DEFAULT 0,
                    enviar_auto INTEGER DEFAULT 1,
                    criado_em TEXT,
                    atualizado_em TEXT,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                )
                """
            )
            print("✅ Tabela car_auto_configuracoes criada com sucesso!")
        else:
            cur.execute("PRAGMA table_info(car_auto_configuracoes)")
            colunas = cur.fetchall()
            nomes_colunas = [col[1] for col in colunas]

            if "email_padrao" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN email_padrao TEXT DEFAULT ''"
                )
                print("✅ Coluna 'email_padrao' adicionada.")

            if "frequencia_envio" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN frequencia_envio TEXT DEFAULT 'semanal'"
                )
                print("✅ Coluna 'frequencia_envio' adicionada.")

            if "dia_envio" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN dia_envio INTEGER DEFAULT 0"
                )
                print("✅ Coluna 'dia_envio' adicionada.")

            if "enviar_auto" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN enviar_auto INTEGER DEFAULT 1"
                )
                print("✅ Coluna 'enviar_auto' adicionada.")

            if "criado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN criado_em TEXT"
                )
                print("✅ Coluna 'criado_em' adicionada.")

            if "atualizado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_auto_configuracoes ADD COLUMN atualizado_em TEXT"
                )
                print("✅ Coluna 'atualizado_em' adicionada.")

            print("✅ Tabela car_auto_configuracoes verificada!")

        cur.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_car_auto_config_usuario ON car_auto_configuracoes(usuario_id)"
        )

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