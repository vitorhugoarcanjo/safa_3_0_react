# backend/routes/auditoria/validators.py
"""Validação de parâmetros de consulta da auditoria."""


def validar_filtro_user_id(valor_raw: str | None) -> tuple[bool, int | None, str | None]:
    """Valida filtro opcional de user_id."""
    if valor_raw in (None, "", "todos"):
        return True, None, None
    try:
        parsed = int(valor_raw)
        if parsed <= 0:
            return False, None, "Filtro de usuário inválido."
        return True, parsed, None
    except ValueError:
        return False, None, "Filtro de usuário inválido."


def validar_somente_consultas(valor_raw: str | None) -> bool:
    """Interpreta flag opcional para restringir a auditoria às consultas."""
    return str(valor_raw or "").strip().lower() in {"1", "true", "sim", "yes"}


def validar_limite(limite: int | None, padrao: int = 200, maximo: int = 1000) -> int:
    """Normaliza limite de registros com segurança."""
    if limite is None:
        return padrao
    return max(1, min(int(limite), maximo))