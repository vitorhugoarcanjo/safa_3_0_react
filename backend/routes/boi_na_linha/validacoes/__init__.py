"""Validações específicas do módulo Programa Boi na Linha."""

from backend.routes.boi_na_linha.validacoes.area_ha import validar_reducao_area_ha
from backend.routes.boi_na_linha.validacoes.distancia import (
    avaliar_distancia_entre_fazendas,
    processar_calculos_distancia,
)
from backend.routes.boi_na_linha.validacoes.produtividade import (
    consultar_produtividade_boi_na_linha,
)
from backend.routes.boi_na_linha.validacoes.trabalho_escravo import (
    processar_trabalho_escravo,
)

__all__ = [
    "avaliar_distancia_entre_fazendas",
    "consultar_produtividade_boi_na_linha",
    "processar_calculos_distancia",
    "processar_trabalho_escravo",
    "validar_reducao_area_ha",
]