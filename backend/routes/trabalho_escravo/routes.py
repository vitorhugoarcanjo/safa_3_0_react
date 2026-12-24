# backend/routes/trabalho_escravo/routes.py
"""Endpoints HTTP do domínio de Trabalho Escravo."""

import json
from typing import Any

from flask import Blueprint, request, session

from backend.routes.auditoria.service import (
    listar_ultimas_consultas_modulo,
    registrar_auditoria,
)
from backend.routes.trabalho_escravo.service import consultar_trabalho_escravo
from backend.utils.responses import api_erro, api_ok

############################################
# --- Definição do Blueprint ---
############################################

trabalho_escravo_bp = Blueprint("trabalho_escravo", __name__)
MODULO_TRABALHO_ESCRAVO = "trabalho_escravo"


def _parsear_detalhes(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw or not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def _enriquecer_historico_item(item: dict[str, Any]) -> dict[str, Any]:
    detalhes = _parsear_detalhes(item.get("detalhes_json"))
    return {
        **item,
        "detalhes": detalhes,
        "cnpjcpf": detalhes.get("cnpjcpf", ""),
        "qtd_trabalho_escravo": int(detalhes.get("qtd_trabalho_escravo") or 0),
    }


############################################
# --- Rotas de consulta ---
############################################


@trabalho_escravo_bp.post("/consultar")
def consultar():
    """Consulta registros em trabalho_escravo por CPF ou CNPJ."""
    usuario_sessao = session.get("user")
    if not usuario_sessao:
        return api_erro("Sessão expirada ou não autenticada.", status=401)

    dados = request.get_json(silent=True) or {}
    termo = (
        dados.get("cnpjcpf")
        or dados.get("documento")
        or dados.get("termo")
        or request.form.get("cnpjcpf")
        or ""
    )

    sucesso, payload, erro = consultar_trabalho_escravo(str(termo))
    user_id = usuario_sessao.get("id")
    ip_address = request.remote_addr
    user_agent = request.user_agent.string if request.user_agent else None
    termo_limpo = str(termo).strip() or None

    if not sucesso:
        registrar_auditoria(
            user_id=user_id,
            modulo=MODULO_TRABALHO_ESCRAVO,
            acao="CONSULTA_TRABALHO_ESCRAVO",
            status_geral="ERRO_VALIDACAO",
            detalhes={
                "cnpjcpf": termo_limpo,
                "qtd_trabalho_escravo": 0,
                "erro": erro or "Consulta inválida.",
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return api_erro(erro or "Consulta inválida.", status=400)

    total_registros = int(payload["total"]) if payload else 0
    status_consulta = (
        "RESTRICAO_ENCONTRADA" if total_registros > 0 else "SEM_RESTRICAO"
    )
    documento_registrado = (
        payload["documento_formatado"] if payload and payload.get("documento_formatado") else termo_limpo
    )

    registrar_auditoria(
        user_id=user_id,
        modulo=MODULO_TRABALHO_ESCRAVO,
        acao="CONSULTA_TRABALHO_ESCRAVO",
        status_geral=status_consulta,
        detalhes={
            "cnpjcpf": documento_registrado,
            "qtd_trabalho_escravo": total_registros,
        },
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return api_ok(
        data=payload,
        message=(
            f"Encontrados {total_registros} registro(s)."
            if total_registros > 0
            else "Nenhum registro encontrado na base."
        ),
    )


@trabalho_escravo_bp.get("/historico")
def historico():
    """Retorna as últimas consultas de Trabalho Escravo do usuário logado."""
    usuario_sessao = session.get("user")
    if not usuario_sessao:
        return api_erro("Sessão expirada ou não autenticada.", status=401)

    limite = request.args.get("limite", default=8, type=int)
    registros_brutos = listar_ultimas_consultas_modulo(
        modulo=MODULO_TRABALHO_ESCRAVO,
        user_id=usuario_sessao.get("id"),
        limite=limite,
    )
    registros = [_enriquecer_historico_item(r) for r in registros_brutos]
    return api_ok(data={"registros": registros})