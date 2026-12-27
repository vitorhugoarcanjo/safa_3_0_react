# backend/routes/car_automatico/__init__.py
"""Pacote do domínio de CAR Automático."""

from backend.routes.car_automatico.routes import car_automatico_bp

# O envio agendado em produção fica no cron (envio_automatico_v2.py),
# como no V1. Não iniciar thread no import: create_app() do Gunicorn
# e do cron dispararia envios em paralelo.
__all__ = ["car_automatico_bp"]