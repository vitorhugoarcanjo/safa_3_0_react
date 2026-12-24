"""Validação comparativa de AREA_HA entre 61010100 e 61010101."""

import sqlite3
from typing import Any

from backend.routes.boi_na_linha.configs import REDUCAO_MAXIMA_AREA_PCT
from backend.routes.boi_na_linha.queries import buscar_areas_comparacao_car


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
        if raw_00 is None or raw_01 is None:
            return {
                "avaliado": False,
                "aprovado": True,
                "mensagem": "Não foi possível localizar AREA_HA nas duas tabelas.",
            }

        area_00 = float(raw_00)
        area_01 = float(raw_01)
        limite_minimo = area_01 * (1.0 - REDUCAO_MAXIMA_AREA_PCT)

        if area_00 < limite_minimo:
            return {
                "avaliado": True,
                "aprovado": False,
                "area_61010100": area_00,
                "area_61010101": area_01,
                "mensagem": (
                    "✖ REPROVADO: Poligonal do CAR apresenta redução superior a "
                    f"{int(REDUCAO_MAXIMA_AREA_PCT * 100)}% no último ano."
                ),
            }

        return {
            "avaliado": True,
            "aprovado": True,
            "area_61010100": area_00,
            "area_61010101": area_01,
            "mensagem": "✔ APROVADO: Área HA sem redução superior ao limite permitido.",
        }
    except (sqlite3.Error, TypeError, ValueError) as exc:
        return {
            "avaliado": False,
            "aprovado": True,
            "mensagem": f"Não foi possível validar redução de área: {exc}",
        }