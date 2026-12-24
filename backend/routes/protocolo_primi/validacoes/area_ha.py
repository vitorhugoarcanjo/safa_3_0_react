# backend/routes/protocolo_primi/validacoes/area_ha.py
"""Validação comparativa de AREA_HA entre 61010100 e 61010101 no Protocolo Primi."""

import math
import sqlite3
from typing import Any

from backend.routes.protocolo_primi.configs import REDUCAO_MAXIMA_AREA_PCT
from backend.routes.protocolo_primi.queries import buscar_areas_comparacao_car


def _converter_area_ha(valor: Any) -> float | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numero):
        return None
    return numero


def _formatar_pct_limite(pct: float) -> str:
    valor = pct * 100.0
    if float(valor).is_integer():
        return str(int(valor))
    return f"{valor:.2f}".rstrip("0").rstrip(".")


def validar_reducao_area_ha(
    cursor: sqlite3.Cursor,
    numeroesta: str | None,
) -> dict[str, Any]:
    """
    Compara AREA_HA da 61010100 com 61010101.
    Reprova se a área em 61010100 for menor que (1 - REDUCAO_MAXIMA_AREA_PCT) da 61010101.
    """
    if not numeroesta:
        return {
            "avaliado": False,
            "aprovado": True,
            "mensagem": None,
        }

    try:
        raw_00, raw_01 = buscar_areas_comparacao_car(cursor, numeroesta)
        area_00 = _converter_area_ha(raw_00)
        area_01 = _converter_area_ha(raw_01)

        if area_00 is None or area_01 is None:
            return {
                "avaliado": False,
                "aprovado": True,
                "mensagem": "Não foi possível localizar AREA_HA nas duas tabelas.",
            }

        limite_minimo = area_01 * (1.0 - REDUCAO_MAXIMA_AREA_PCT)
        pct_texto = _formatar_pct_limite(REDUCAO_MAXIMA_AREA_PCT)

        if area_00 < limite_minimo:
            return {
                "avaliado": True,
                "aprovado": False,
                "area_61010100": area_00,
                "area_61010101": area_01,
                "mensagem": (
                    "✖ REPROVADO: Poligonal do CAR apresenta redução superior a "
                    f"{pct_texto}% no último ano."
                ),
            }

        return {
            "avaliado": True,
            "aprovado": True,
            "area_61010100": area_00,
            "area_61010101": area_01,
            "mensagem": "✔ APROVADO: Área HA sem redução superior ao limite permitido.",
        }
    except sqlite3.Error as exc:
        return {
            "avaliado": False,
            "aprovado": True,
            "mensagem": f"Não foi possível validar redução de área: {exc}",
        }