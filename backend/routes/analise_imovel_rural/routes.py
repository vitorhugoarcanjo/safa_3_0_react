# backend\routes\analise_imovel_rural\routes.py
"""Endpoints HTTP do domínio de Análise Ambiental de Imóvel Rural."""

import json
from typing import Any

from flask import Blueprint, request, session

from backend.routes.analise_imovel_rural.service import consultar_analise_imovel_rural
from backend.routes.auditoria.formatters import formatar_data_hora_auditoria
from backend.routes.auditoria.service import (
    listar_ultimas_consultas_modulo,
    registrar_auditoria,
)
from backend.utils.responses import api_erro, api_ok

analise_imovel_rural_bp = Blueprint("analise_imovel_rural", __name__)
MODULO_ANALISE_IMOVEL_RURAL = "analise_imovel_rural"

# Só consultas concluídas entram no histórico (tentativas com erro ficam de fora).
STATUS_HISTORICO_VALIDOS = ("COM_REGISTROS", "SEM_REGISTROS")
LIMITE_MAXIMO_HISTORICO = 50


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


@analise_imovel_rural_bp.post("/consultar")
def consultar():
    """Consulta informações ambientais do imóvel rural por NUMEROESTA e/ou CODIGO_CAR."""
    usuario_sessao = session.get("user")
    if not usuario_sessao:
        return api_erro("Sessão expirada ou não autenticada.", status=401)

    dados = request.get_json(silent=True) or {}
    car_estadual = (
        dados.get("car_estadual")
        or dados.get("NUMEROESTA")
        or request.args.get("NUMEROESTA")
        or ""
    )
    car_federal = (
        dados.get("car_federal")
        or dados.get("CODIGO_CAR")
        or request.args.get("CODIGO_CAR")
        or ""
    )

    sucesso, payload, erro, status_http = consultar_analise_imovel_rural(
        car_estadual=str(car_estadual),
        car_federal=str(car_federal),
    )

    user_id = usuario_sessao.get("id")
    ip_address = request.remote_addr
    user_agent = request.user_agent.string if request.user_agent else None

    car_ref = (
        (payload or {}).get("car_estadual")
        or str(car_estadual).strip().upper()
        or None
    )
    codigo_car_ref = (
        (payload or {}).get("car_federal")
        or str(car_federal).strip().upper()
        or None
    )

    if not sucesso:
        registrar_auditoria(
            user_id=user_id,
            modulo=MODULO_ANALISE_IMOVEL_RURAL,
            acao="CONSULTA_ANALISE_IMOVEL_RURAL",
            status_geral="ERRO_VALIDACAO" if status_http == 400 else "ERRO_CONSULTA",
            detalhes={
                "car_estadual": car_ref,
                "car_federal": codigo_car_ref,
                "total_registros": 0,
                "erro": erro or "Falha na consulta.",
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return api_erro(erro or "Falha na consulta.", status=status_http)

    total_registros = int((payload or {}).get("total_registros") or 0)
    registrar_auditoria(
        user_id=user_id,
        modulo=MODULO_ANALISE_IMOVEL_RURAL,
        acao="CONSULTA_ANALISE_IMOVEL_RURAL",
        status_geral="COM_REGISTROS" if total_registros > 0 else "SEM_REGISTROS",
        detalhes={
            "car_estadual": car_ref,
            "car_federal": codigo_car_ref,
            "total_registros": total_registros,
        },
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return api_ok(
        data=payload,
        message=(
            f"Consulta concluída: {total_registros} registro(s) encontrado(s)."
            if total_registros > 0
            else "Consulta concluída: nenhum registro encontrado."
        ),
    )


@analise_imovel_rural_bp.get("/historico")
def historico():
    """
    Últimas consultas concluídas de Análise Ambiental do usuário logado.
    Sem repetir a mesma combinação CAR Estadual + CAR Federal (vale a mais recente).
    """
    usuario_sessao = session.get("user")
    if not usuario_sessao:
        return api_erro("Sessão expirada ou não autenticada.", status=401)

    limite_pedido = request.args.get("limite", default=8, type=int) or 8
    limite = max(1, min(limite_pedido, LIMITE_MAXIMO_HISTORICO))

    # Busca mais linhas do que o limite, porque parte delas será descartada
    # por repetir os mesmos códigos.
    registros_brutos = listar_ultimas_consultas_modulo(
        modulo=MODULO_ANALISE_IMOVEL_RURAL,
        user_id=usuario_sessao.get("id"),
        limite=LIMITE_MAXIMO_HISTORICO,
        status_geral_in=STATUS_HISTORICO_VALIDOS,
    )

    registros: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()

    for item in registros_brutos:
        detalhes = _parsear_detalhes(item.get("detalhes_json"))
        car_estadual = str(detalhes.get("car_estadual") or "").strip().upper()
        car_federal = str(detalhes.get("car_federal") or "").strip().upper()

        if not car_estadual and not car_federal:
            continue

        chave = (car_estadual, car_federal)
        if chave in vistos:
            continue
        vistos.add(chave)

        registros.append(
            {
                "id": item.get("id"),
                "car_estadual": car_estadual,
                "car_federal": car_federal,
                "total_registros": int(detalhes.get("total_registros") or 0),
                "timestamp": formatar_data_hora_auditoria(item.get("timestamp")),
            }
        )

        if len(registros) >= limite:
            break

    return api_ok(data={"registros": registros})