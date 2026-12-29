# backend\routes\usuarios\validators.py
import re
from typing import Any, Mapping

TIPOS_VALIDOS = ("master", "gerente", "usuario")
PRESENCA_VALIDA = ("online", "offline")
EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalizar_filtro_presenca(valor: Any) -> str:
    """Aceita online, offline ou vazio; qualquer outro valor vira filtro aberto."""
    texto = str(valor or "").strip().lower()
    if texto in PRESENCA_VALIDA:
        return texto
    return ""


def normalizar_acesso_car(valor: Any) -> int:
    if isinstance(valor, bool):
        return 1 if valor else 0
    if isinstance(valor, int):
        return 1 if valor == 1 else 0
    if isinstance(valor, str):
        return 1 if valor.strip().lower() in ("1", "true", "on", "sim", "yes") else 0
    return 0


def _validar_telefone_br(telefone_raw: Any) -> str | None:
    texto = str(telefone_raw or "").strip()
    digitos = re.sub(r"\D", "", texto)

    if not digitos:
        return "Telefone é obrigatório."
    if len(digitos) < 10 or len(digitos) > 11:
        return "Telefone incompleto: informe DDD + número com 10 ou 11 dígitos."

    ddd = int(digitos[:2])
    if ddd < 11 or ddd > 99:
        return f"DDD ({digitos[:2]}) inválido: use um DDD entre 11 e 99."

    numero_local = digitos[2:]
    if re.fullmatch(r"(\d)\1+", numero_local):
        return "Número de telefone inválido: dígitos repetidos."
    if len(digitos) == 11 and numero_local[0] != "9":
        return "Celular com 11 dígitos deve começar com 9 após o DDD."

    return None


def validar_criacao_usuario(data: Mapping[str, Any]) -> tuple[bool, str | None]:
    erros: list[str] = []

    login_id = str(data.get("login_id") or "").strip()
    name = str(data.get("name") or "").strip()
    password = str(data.get("password") or "")
    tipo = str(data.get("tipo") or "").strip().lower()
    email = str(data.get("email") or "").strip()
    telefone = data.get("telefone")

    if not login_id:
        erros.append("Login ID é obrigatório.")
    if not name:
        erros.append("Nome completo é obrigatório.")
    if not password.strip():
        erros.append("Senha é obrigatória para novo usuário.")
    if not tipo:
        erros.append("Campo tipo é obrigatório.")
    elif tipo not in TIPOS_VALIDOS:
        erros.append("Tipo de usuário inválido.")

    if not email:
        erros.append("E-mail é obrigatório.")
    elif not EMAIL_REGEX.match(email):
        erros.append("E-mail inválido.")

    erro_tel = _validar_telefone_br(telefone)
    if erro_tel:
        erros.append(erro_tel)

    if erros:
        return False, " • ".join(erros)

    return True, None


def validar_edicao_usuario(data: Mapping[str, Any]) -> tuple[bool, str | None]:
    erros: list[str] = []

    if "name" in data and data.get("name") is not None:
        if not str(data.get("name")).strip():
            erros.append("Nome completo é obrigatório.")

    if "tipo" in data and data.get("tipo"):
        tipo = str(data.get("tipo")).strip().lower()
        if tipo not in TIPOS_VALIDOS:
            erros.append("Tipo de usuário inválido.")

    if "email" in data:
        email = str(data.get("email") or "").strip()
        if not email:
            erros.append("E-mail é obrigatório.")
        elif not EMAIL_REGEX.match(email):
            erros.append("E-mail inválido.")

    if "telefone" in data:
        erro_tel = _validar_telefone_br(data.get("telefone"))
        if erro_tel:
            erros.append(erro_tel)

    if erros:
        return False, " • ".join(erros)

    return True, None