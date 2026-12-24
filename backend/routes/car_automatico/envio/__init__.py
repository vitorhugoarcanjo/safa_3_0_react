# backend/routes/car_automatico/envio/__init__.py
"""Subpacote de geração de relatórios e envio do CAR Automático."""

from backend.routes.car_automatico.envio.dispatch import (
    _car_elegivel_envio_automatico,
    executar_envio_car,
    executar_envio_lote_cars,
    iniciar_scheduler_car_automatico,
    processar_envios_automaticos_service,
)
from backend.routes.car_automatico.envio.relatorios import (
    TEMPLATE_MONITORAMENTO_EMAIL,
    formatar_resumo_monitoramento_texto,
    gerar_relatorios_car,
    renderizar_template_monitoramento_email,
)

__all__ = [
    "TEMPLATE_MONITORAMENTO_EMAIL",
    "_car_elegivel_envio_automatico",
    "executar_envio_car",
    "executar_envio_lote_cars",
    "formatar_resumo_monitoramento_texto",
    "gerar_relatorios_car",
    "iniciar_scheduler_car_automatico",
    "processar_envios_automaticos_service",
    "renderizar_template_monitoramento_email",
]