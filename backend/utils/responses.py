# backend/utils/responses.py
"""Helpers de resposta JSON padronizada para os endpoints da API."""

from flask import jsonify

############################################
# --- Respostas de sucesso e erro ---
############################################


def api_ok(data=None, message: str | None = None, status: int = 200):
    """Retorna uma resposta JSON padrão de sucesso."""
    payload = {"success": True}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def api_erro(message: str, status: int = 400, errors: dict | None = None):
    """Retorna uma resposta JSON padrão de erro para o frontend."""
    payload = {"success": False, "error": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status