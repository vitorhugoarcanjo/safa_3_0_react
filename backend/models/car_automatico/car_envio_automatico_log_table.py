"""Criação e verificação incremental da tabela car_envio_automatico_log."""

from __future__ import annotations

from backend.utils.database.db_validacion import get_db_connection, with_retry

TABELA_CAR_ENVIO_AUTOMATICO_LOG = "car_envio_automatico_log"


def criar_tabela_car_envio_automatico_log(cursor=None) -> None:
    """Cria a tabela de log do V1 se não existir e adiciona usuario_id quando faltar."""

    def _rodar(cur) -> None:
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_envio_automatico_log'"
        )
        resultado = cur.fetchone()

        if not resultado:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS car_envio_automatico_log(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    car_envio_automatico_id INTEGER NOT NULL,
                    usuario_id INTEGER,
                    data_envio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT,
                    mensagem TEXT,
                    FOREIGN KEY (car_envio_automatico_id) REFERENCES car_envio_automatico(id)
                )
                """
            )
            print("✅ Tabela car_envio_automatico_log criada com sucesso!")
            return

        cur.execute("PRAGMA table_info(car_envio_automatico_log)")
        nomes_colunas = [col[1] for col in cur.fetchall()]
        if "usuario_id" not in nomes_colunas:
            cur.execute(
                "ALTER TABLE car_envio_automatico_log ADD COLUMN usuario_id INTEGER"
            )
            print("✅ Coluna 'usuario_id' adicionada em car_envio_automatico_log.")
        print("✅ Tabela car_envio_automatico_log verificada!")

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
