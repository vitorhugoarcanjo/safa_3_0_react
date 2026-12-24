# backend/routes/car_automatico/__init__.py
"""Pacote do domínio de CAR Automático."""

from backend.routes.car_automatico.routes import car_automatico_bp
from backend.routes.car_automatico.service import iniciar_scheduler_car_automatico

iniciar_scheduler_car_automatico()

__all__ = ["car_automatico_bp"]