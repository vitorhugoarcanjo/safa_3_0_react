# backend\routes\analise_imovel_rural\validators.py
"""Validação e normalização dos filtros de CAR Estadual e CAR Federal."""

import re

# Limites de segurança (não são o formato exato do CAR, que varia por estado).
MAX_CAR_ESTADUAL = 30
MAX_CAR_FEDERAL = 60

# Letras, números e os separadores usados nos códigos: / - . _
_PADRAO_CARACTERES_VALIDOS = re.compile(r"^[A-Z0-9/\-._]+$")

# Padrão nacional do CAR Federal: UF-IBGE(7)-32 hexadecimais.
# Usado só para ORIENTAR o usuário, nunca para bloquear a consulta.
_PADRAO_CAR_FEDERAL = re.compile(r"^[A-Z]{2}-\d{7}-[0-9A-F]{32}$")
_PADRAO_INICIO_CAR_FEDERAL = re.compile(r"^[A-Z]{2}-\d{7}-[0-9A-F]+$")


def normalizar_codigo_car(valor: str | None) -> str:
    """Remove TODOS os espaços (inclusive de copiar/colar) e padroniza em maiúsculas."""
    return re.sub(r"\s+", "", valor or "").upper()


def car_federal_fora_do_padrao(car_federal: str | None) -> bool:
    """
    True quando o código parece o padrão nacional (UF-IBGE-hex) mas não tem
    exatamente 32 caracteres no final, ou seja, provavelmente foi copiado incompleto.
    Serve para mostrar uma dica quando a consulta não encontra o código.
    """
    codigo = normalizar_codigo_car(car_federal)
    if not codigo:
        return False
    return bool(_PADRAO_INICIO_CAR_FEDERAL.match(codigo)) and not _PADRAO_CAR_FEDERAL.match(
        codigo
    )


def _validar_campo(nome: str, codigo: str, limite: int) -> str | None:
    if not codigo:
        return None
    if len(codigo) > limite:
        return f"{nome} muito longo (máximo de {limite} caracteres)."
    if not _PADRAO_CARACTERES_VALIDOS.match(codigo):
        return (
            f"{nome} contém caracteres inválidos. "
            "Use apenas letras, números, '/', '-', '.' ou '_'."
        )
    return None


def validar_parametros_consulta(
    car_estadual: str | None,
    car_federal: str | None,
) -> tuple[bool, dict[str, str] | None, str | None]:
    """
    Valida e normaliza os filtros.
    Retorna (ok, dados_normalizados, mensagem_erro).
    """
    car_norm = normalizar_codigo_car(car_estadual)
    codigo_car_norm = normalizar_codigo_car(car_federal)

    if not car_norm and not codigo_car_norm:
        return (
            False,
            None,
            "Informe o CAR Estadual ou o CAR Federal para consultar.",
        )

    erro = _validar_campo("CAR Estadual", car_norm, MAX_CAR_ESTADUAL) or _validar_campo(
        "CAR Federal", codigo_car_norm, MAX_CAR_FEDERAL
    )
    if erro:
        return False, None, erro

    return (
        True,
        {
            "car_estadual": car_norm,
            "car_federal": codigo_car_norm,
        },
        None,
    )