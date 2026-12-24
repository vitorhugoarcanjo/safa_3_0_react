# backend/routes/protocolo_primi/validators.py
"""Validação e normalização de parâmetros do Protocolo Primi."""

import re
from typing import Any

MAX_CAR_ESTADUAL = 30
MAX_CAR_FEDERAL = 60
MAX_CNPJ_CPF_FORMATADO = 18

_PADRAO_CARACTERES_VALIDOS = re.compile(r"^[A-Z0-9/\-._]+$")


def normalizar_codigo_car(valor: str | None) -> str:
    """Remove espaços e padroniza o código CAR em maiúsculas."""
    return re.sub(r"\s+", "", valor or "").upper()


def normalizar_documento(valor: str | None) -> str:
    """Mantém apenas dígitos de CPF ou CNPJ."""
    return "".join(ch for ch in (valor or "") if ch.isdigit())


def _validar_car_campo(
    nome: str, codigo: str, limite: int, minimo: int = 0
) -> str | None:
    if not codigo:
        return None
    if minimo > 0 and len(codigo) < minimo:
        return f"{nome} parece muito curto."
    if len(codigo) > limite:
        return f"{nome} muito longo (máximo de {limite} caracteres)."
    if not _PADRAO_CARACTERES_VALIDOS.match(codigo):
        return (
            f"{nome} contém caracteres inválidos. "
            "Use apenas letras, números, '/', '-', '.' ou '_'."
        )
    return None


def validar_parametros_protocolo_primi(
    *,
    car_estadual: str | None,
    car_federal: str | None,
    cnpjcpf: str | None = None,
    fazendas_destino: list[str | None] | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None]:
    """
    Valida e normaliza os parâmetros de entrada da consulta Protocolo Primi.
    Retorna (valido, dados_normalizados, mensagem_erro).
    """
    car_norm = normalizar_codigo_car(car_estadual)
    car_fed_norm = normalizar_codigo_car(car_federal)

    if not car_norm and not car_fed_norm:
        return (
            False,
            None,
            "Pelo menos um CAR (Estadual ou Federal) deve ser informado.",
        )

    erro_car = _validar_car_campo(
        "CAR Estadual", car_norm, MAX_CAR_ESTADUAL, minimo=5
    ) or _validar_car_campo(
        "CAR Federal", car_fed_norm, MAX_CAR_FEDERAL, minimo=5
    )
    if erro_car:
        return False, None, erro_car

    doc_bruto = (cnpjcpf or "").strip()
    if doc_bruto and len(doc_bruto) > MAX_CNPJ_CPF_FORMATADO:
        return False, None, "CNPJ/CPF parece muito extenso."

    doc_digitos = normalizar_documento(doc_bruto)
    if doc_bruto and len(doc_digitos) not in (11, 14):
        return (
            False,
            None,
            "CNPJ/CPF inválido. Informe um CPF (11 dígitos) ou CNPJ (14 dígitos).",
        )

    destinos_normalizados: list[str] = []
    origens_ativas = {cod for cod in (car_norm, car_fed_norm) if cod}

    for destino_bruto in fazendas_destino or []:
        dest_norm = normalizar_codigo_car(destino_bruto)
        if not dest_norm:
            continue
        erro_dest = _validar_car_campo(
            "CAR de destino", dest_norm, MAX_CAR_FEDERAL, minimo=5
        )
        if erro_dest:
            return False, None, erro_dest
        if dest_norm in origens_ativas:
            return (
                False,
                None,
                "CAR de origem e destino não podem ser iguais.",
            )
        if dest_norm not in destinos_normalizados:
            destinos_normalizados.append(dest_norm)

    return (
        True,
        {
            "car_estadual": car_norm,
            "car_federal": car_fed_norm,
            "cnpjcpf": doc_digitos,
            "fazendas_destino": destinos_normalizados[:3],
        },
        None,
    )