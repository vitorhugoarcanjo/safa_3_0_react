"""Cálculo e formatação da produtividade estimada (APF / 61010700)."""

import sqlite3
from typing import Any

from backend.routes.boi_na_linha.queries import buscar_registros_produtividade_apf

HECTARES_POR_CABECA = 3.0


def consultar_produtividade_boi_na_linha(
    cursor: sqlite3.Cursor,
    car_estadual: str | None,
    car_federal: str | None,
) -> dict[str, Any]:
    """Retorna bloco de produtividade deduplicado e formatado."""
    try:
        registros = buscar_registros_produtividade_apf(cursor, car_estadual, car_federal)
    except sqlite3.OperationalError:
        return {
            "codigo": "61010700",
            "tabela": "PRODUTIVIDADE - APF",
            "total": 0,
            "colunas": ["Área de Pasto (ha)", "Cabeças de Gado Estimada"],
            "preview": [],
        }

    if not registros:
        return {
            "codigo": "61010700",
            "tabela": "PRODUTIVIDADE - APF",
            "total": 0,
            "colunas": ["Área de Pasto (ha)", "Cabeças de Gado Estimada"],
            "preview": [],
        }

    preview_unicos: list[list[str]] = []
    for valor_area, _numero_apf in registros:
        try:
            area_float = float(valor_area)
            cabecas = area_float / HECTARES_POR_CABECA
            linha = [f"{area_float:,.2f}", f"{cabecas:,.2f}"]
        except (TypeError, ValueError):
            linha = ["Dado inválido", "N/A"]

        if linha not in preview_unicos:
            preview_unicos.append(linha)

    return {
        "codigo": "61010700",
        "tabela": "PRODUTIVIDADE - APF",
        "total": len(preview_unicos),
        "colunas": ["Área de Pasto (ha)", "Cabeças de Gado Estimada"],
        "preview": preview_unicos,
    }