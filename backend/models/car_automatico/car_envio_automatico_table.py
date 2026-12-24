# backend/models/car_automatico/car_envio_automatico_table.py
"""Criação e verificação incremental da tabela car_envio_automatico."""

from __future__ import annotations

from backend.utils.database.db_validacion import get_db_connection, with_retry

TABELA_CAR_ENVIO_AUTOMATICO = "car_envio_automatico"


def criar_tabela_envio_car_automatico(cursor=None) -> None:
    """Cria a tabela car_envio_automatico ou aplica alterações incrementais."""

    def _rodar(cur) -> None:
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_envio_automatico'"
        )
        resultado = cur.fetchone()

        if not resultado:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS car_envio_automatico(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    car_estadual TEXT NOT NULL,
                    car_federal TEXT,
                    nome_proprietario TEXT,
                    email_destino TEXT NOT NULL,
                    ativo INTEGER DEFAULT 1,
                    data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ultima_consulta TIMESTAMP,
                    status_envio TEXT DEFAULT 'pendente',
                    ultimo_status TEXT,
                    tentativas INTEGER DEFAULT 0,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                    dia_envio INTEGER DEFAULT 0,
                    enviar_auto INTEGER DEFAULT 1,
                    frequencia_envio TEXT DEFAULT 'semanal',
                    consultar_primi INTEGER DEFAULT 0,
                    consultar_tela_3 INTEGER DEFAULT 1,
                    consultar_monitoramento INTEGER DEFAULT 0,
                    ultimo_envio TEXT,
                    ultima_mensagem TEXT,
                    criado_em TEXT,
                    atualizado_em TEXT
                )
                """
            )
            print("✅ Tabela car_envio_automatico criada com sucesso!")
        else:
            cur.execute("PRAGMA table_info(car_envio_automatico)")
            colunas = cur.fetchall()
            nomes_colunas = [col[1] for col in colunas]

            if "consultar_monitoramento" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_envio_automatico ADD COLUMN consultar_monitoramento INTEGER DEFAULT 0"
                )
                print("✅ Coluna 'consultar_monitoramento' adicionada.")

            if "ultimo_envio" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_envio_automatico ADD COLUMN ultimo_envio TEXT"
                )
                print("✅ Coluna 'ultimo_envio' adicionada.")

            if "ultima_mensagem" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_envio_automatico ADD COLUMN ultima_mensagem TEXT"
                )
                print("✅ Coluna 'ultima_mensagem' adicionada.")

            if "criado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_envio_automatico ADD COLUMN criado_em TEXT"
                )
                print("✅ Coluna 'criado_em' adicionada.")

            if "atualizado_em" not in nomes_colunas:
                cur.execute(
                    "ALTER TABLE car_envio_automatico ADD COLUMN atualizado_em TEXT"
                )
                print("✅ Coluna 'atualizado_em' adicionada.")

            print("✅ Tabela car_envio_automatico verificada!")

        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_car_auto_usuario ON car_envio_automatico(usuario_id)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_car_auto_ativo_envio ON car_envio_automatico(ativo, enviar_auto, status_envio)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_car_auto_estadual ON car_envio_automatico(car_estadual)"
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


criar_tabela_car_envio_automatico = criar_tabela_envio_car_automatico