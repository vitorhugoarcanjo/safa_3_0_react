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
                    dia_envio INTEGER DEFAULT 0,
                    enviar_auto INTEGER DEFAULT 1,
                    frequencia_envio TEXT DEFAULT 'semanal',
                    consultar_primi INTEGER DEFAULT 0,
                    consultar_tela_3 INTEGER DEFAULT 1,
                    consultar_monitoramento INTEGER DEFAULT 0,
                    ultimo_envio TEXT,
                    ultima_mensagem TEXT,
                    criado_em TEXT,
                    atualizado_em TEXT,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                )
                """
            )
            print("✅ Tabela car_envio_automatico criada com sucesso!")
        else:
            cur.execute("PRAGMA table_info(car_envio_automatico)")
            colunas = cur.fetchall()
            nomes_colunas = [col[1] for col in colunas]

            colunas_faltantes = {
                "car_federal": "TEXT",
                "nome_proprietario": "TEXT",
                "data_cadastro": "TIMESTAMP",
                "ultima_consulta": "TIMESTAMP",
                "ultimo_status": "TEXT",
                "tentativas": "INTEGER",
                "consultar_monitoramento": "INTEGER",
                "ultimo_envio": "TEXT",
                "ultima_mensagem": "TEXT",
                "criado_em": "TEXT",
                "atualizado_em": "TEXT",
                "dia_envio": "INTEGER",
                "enviar_auto": "INTEGER",
                "frequencia_envio": "TEXT",
                "consultar_primi": "INTEGER",
                "consultar_tela_3": "INTEGER",
                "ativo": "INTEGER",
                "status_envio": "TEXT",
            }
            for coluna, tipo_sql in colunas_faltantes.items():
                if coluna not in nomes_colunas:
                    cur.execute(
                        f"ALTER TABLE car_envio_automatico ADD COLUMN {coluna} {tipo_sql}"
                    )
                    print(f"✅ Coluna '{coluna}' adicionada.")
                    nomes_colunas.append(coluna)

            print("✅ Tabela car_envio_automatico verificada!")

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