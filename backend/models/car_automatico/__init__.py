# backend/models/car_automatico/__init__.py
"""Modelos e inicialização de tabelas do módulo CAR Automático (v2)."""

from backend.models.car_automatico.car_auto_configuracoes_table import (
    TABELA_CAR_AUTO_CONFIGURACOES,
    criar_tabela_car_auto_configuracoes,
)
from backend.models.car_automatico.car_envio_automatico_log_table import (
    TABELA_CAR_ENVIO_AUTOMATICO_LOG,
    criar_tabela_car_envio_automatico_log,
)
from backend.models.car_automatico.car_envio_automatico_table import (
    TABELA_CAR_ENVIO_AUTOMATICO,
    criar_tabela_car_envio_automatico,
)
from backend.models.car_automatico.smtp_config_table import (
    TABELA_SMTP_CONFIG,
    criar_tabela_smtp_config,
)


def inicializar_tabelas_car_automatico() -> None:
    """Inicializa de forma idempotente todas as tabelas do CAR Automático."""
    criar_tabela_car_envio_automatico()
    criar_tabela_car_envio_automatico_log()
    criar_tabela_car_auto_configuracoes()
    criar_tabela_smtp_config()


__all__ = [
    "TABELA_CAR_ENVIO_AUTOMATICO",
    "TABELA_CAR_ENVIO_AUTOMATICO_LOG",
    "TABELA_CAR_AUTO_CONFIGURACOES",
    "TABELA_SMTP_CONFIG",
    "criar_tabela_car_envio_automatico",
    "criar_tabela_car_envio_automatico_log",
    "criar_tabela_car_auto_configuracoes",
    "criar_tabela_smtp_config",
    "inicializar_tabelas_car_automatico",
]