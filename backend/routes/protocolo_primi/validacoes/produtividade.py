# backend/routes/protocolo_primi/validacoes/produtividade.py
"""Cálculo e formatação da produtividade estimada (APF / 61010700) no Protocolo Primi."""

import math
import sqlite3
from typing import Any

from backend.routes.protocolo_primi.queries import buscar_registros_produtividade_apf

HECTARES_POR_CABECA = 3.0


def _converter_area_valida(valor: Any) -> float | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numero) or numero < 0:
        return None
    return numero


def consultar_produtividade_protocolo_primi(
    cursor: sqlite3.Cursor,
    car_estadual: str | None,
    car_federal: str | None,
) -> dict[str, Any]:
    """Retorna bloco de produtividade deduplicado e formatado para o Protocolo Primi."""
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
        area_float = _converter_area_valida(valor_area)
        if area_float is None:
            linha = ["Dado inválido", "N/A"]
        else:
            cabecas = area_float / HECTARES_POR_CABECA
            linha = [f"{area_float:,.2f}", f"{cabecas:,.2f}"]

        if linha not in preview_unicos:
            preview_unicos.append(linha)

    return {
        "codigo": "61010700",
        "tabela": "PRODUTIVIDADE - APF",
        "total": len(preview_unicos),
        "colunas": ["Área de Pasto (ha)", "Cabeças de Gado Estimada"],
        "preview": preview_unicos,
    }