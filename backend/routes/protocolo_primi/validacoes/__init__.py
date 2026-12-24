# backend/routes/protocolo_primi/validacoes/__init__.py
"""Validações específicas do módulo Protocolo Primi."""

from backend.routes.protocolo_primi.validacoes.area_ha import validar_reducao_area_ha
from backend.routes.protocolo_primi.validacoes.distancia import (
    avaliar_distancia_entre_fazendas,
    processar_calculos_distancia,
)
from backend.routes.protocolo_primi.validacoes.produtividade import (
    consultar_produtividade_protocolo_primi,
)
from backend.routes.protocolo_primi.validacoes.trabalho_escravo import (
    processar_trabalho_escravo,
)

__all__ = [
    "avaliar_distancia_entre_fazendas",
    "consultar_produtividade_protocolo_primi",
    "processar_calculos_distancia",
    "processar_trabalho_escravo",
    "validar_reducao_area_ha",
]