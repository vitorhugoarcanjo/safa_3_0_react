# backend/routes/trabalho_escravo/validators.py
"""Validação de entrada e dígitos verificadores para CPF e CNPJ."""

import re


def limpar_digitos(valor: str | None) -> str:
    """Remove caracteres não numéricos."""
    return re.sub(r"\D", "", valor or "")


def cpf_valido(cpf: str) -> bool:
    """Valida CPF com 11 dígitos e dígitos verificadores."""
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    soma1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
    d1 = 0 if (soma1 * 10) % 11 == 10 else (soma1 * 10) % 11
    if d1 != int(cpf[9]):
        return False

    soma2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
    d2 = 0 if (soma2 * 10) % 11 == 10 else (soma2 * 10) % 11
    return d2 == int(cpf[10])


def cnpj_valido(cnpj: str) -> bool:
    """Valida CNPJ com 14 dígitos e dígitos verificadores."""
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False

    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    r1 = sum(int(cnpj[i]) * pesos1[i] for i in range(12)) % 11
    d1 = 0 if r1 < 2 else 11 - r1
    if d1 != int(cnpj[12]):
        return False

    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    r2 = sum(int(cnpj[i]) * pesos2[i] for i in range(13)) % 11
    d2 = 0 if r2 < 2 else 11 - r2
    return d2 == int(cnpj[13])


def validar_documento_consulta(valor_bruto: str | None) -> tuple[bool, dict | None, str | None]:
    """
    Valida CPF ou CNPJ para consulta.
    Retorna (ok, dados_validados, mensagem_erro).
    """
    texto = (valor_bruto or "").strip()
    digitos = limpar_digitos(texto)

    if not digitos:
        return False, None, "Informe um CPF ou CNPJ para consultar."

    if len(digitos) == 11:
        if not cpf_valido(digitos):
            return False, None, "CPF inválido. Verifique os números informados."
        return True, {"tipo": "CPF", "documento": digitos, "original": texto}, None

    if len(digitos) == 14:
        if not cnpj_valido(digitos):
            return False, None, "CNPJ inválido. Verifique os números informados."
        return True, {"tipo": "CNPJ", "documento": digitos, "original": texto}, None

    return False, None, "Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) válido."