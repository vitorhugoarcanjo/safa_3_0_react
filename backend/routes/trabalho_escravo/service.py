# backend/routes/trabalho_escravo/service.py
"""Regras de negócio da consulta de Trabalho Escravo."""

from backend.routes.trabalho_escravo.formatters import formatar_resultado_consulta
from backend.routes.trabalho_escravo.queries import buscar_registros_por_documento
from backend.routes.trabalho_escravo.validators import validar_documento_consulta

############################################
# --- Consulta principal ---
############################################


def consultar_trabalho_escravo(valor_bruto: str | None) -> tuple[bool, dict | None, str | None]:
    """
    Valida o CPF/CNPJ, consulta validacion.db e retorna (sucesso, payload, mensagem_erro).
    """
    valido, dados_doc, erro = validar_documento_consulta(valor_bruto)
    if not valido or not dados_doc:
        return False, None, erro or "Documento inválido."

    registros_brutos = buscar_registros_por_documento(dados_doc["documento"])
    payload = formatar_resultado_consulta(
        tipo_documento=dados_doc["tipo"],
        documento=dados_doc["documento"],
        termo_original=dados_doc["original"],
        registros_brutos=registros_brutos,
    )
    return True, payload, None