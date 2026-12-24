# backend/routes/protocolo_primi/routes.py
"""Endpoints HTTP do módulo Protocolo Primi."""

from typing import Any

from flask import Blueprint, current_app, request

from backend.middlewares.auth_middleware import get_current_user, login_required
from backend.routes.auditoria.formatters import formatar_data_hora_auditoria
from backend.routes.auditoria.service import (
    listar_ultimas_consultas_modulo,
    registrar_auditoria,
)
from backend.routes.protocolo_primi.queries import (
    MODULO_PROTOCOLO_PRIMI,
    conexao_validacao_db,
    listar_pesquisas_trabalho_escravo_usuario_db,
)
from backend.routes.protocolo_primi.relatorio import gerar_pdf_protocolo_primi
from backend.routes.protocolo_primi.service import (
    consultar_pendencias_protocolo_primi,
    consultar_protocolo_primi,
    excluir_calculo_distancia_protocolo_primi,
    excluir_trabalho_escravo_protocolo_primi,
    limpar_tudo_protocolo_primi,
    normalizar_user_id,
    parsear_detalhes_json,
)
from backend.routes.protocolo_primi.validacoes import (
    avaliar_distancia_entre_fazendas,
    consultar_produtividade_protocolo_primi,
    processar_trabalho_escravo,
    validar_reducao_area_ha,
)
from backend.utils.responses import api_erro, api_ok

protocolo_primi_bp = Blueprint("protocolo_primi", __name__)

STATUS_HISTORICO_VALIDOS = ("COM_REGISTROS", "SEM_REGISTROS")
LIMITE_MAXIMO_HISTORICO = 50
LIMITE_PADRAO_HISTORICO = 5


def _extrair_destinos(dados: dict[str, Any]) -> list[str]:
    if isinstance(dados.get("fazendas_destino"), list):
        return [
            str(d).strip().upper()
            for d in dados["fazendas_destino"]
            if d is not None and str(d).strip()
        ]

    destinos: list[str] = []
    for chave in ("fazenda_destino", "fazenda_destino_2", "fazenda_destino_3"):
        valor = dados.get(chave)
        if valor and str(valor).strip():
            destinos.append(str(valor).strip().upper())
    return destinos


def _normalizar_lista_unica(itens: list[str]) -> list[str]:
    resultado: list[str] = []
    vistos: set[str] = set()
    for item in itens:
        limpo = str(item or "").strip()
        chave = limpo.upper()
        if limpo and chave not in vistos:
            vistos.add(chave)
            resultado.append(limpo)
    return resultado


def _extrair_documentos_detalhes(detalhes: dict[str, Any]) -> list[str]:
    raw_docs = detalhes.get("cnpjcpfs")
    if isinstance(raw_docs, list):
        candidatos = [str(d or "").strip() for d in raw_docs]
    else:
        bruto = str(detalhes.get("cnpjcpf") or "")
        candidatos = [p.strip() for p in bruto.replace(";", ",").split(",")]
    return _normalizar_lista_unica(candidatos)


def _extrair_destinos_detalhes(detalhes: dict[str, Any]) -> list[str]:
    if "destinos_calculados" in detalhes and isinstance(
        detalhes.get("destinos_calculados"), list
    ):
        return _normalizar_lista_unica(
            [str(d or "").strip().upper() for d in detalhes["destinos_calculados"]]
        )

    raw_dest = detalhes.get("fazendas_destino")
    if isinstance(raw_dest, list):
        return _normalizar_lista_unica(
            [str(d or "").strip().upper() for d in raw_dest]
        )

    return []


def _buscar_cpfs_salvos_seguro(user_id: Any) -> list[str]:
    uid = normalizar_user_id(user_id)
    if uid is None:
        return []
    try:
        with conexao_validacao_db() as conn_val:
            cpfs = listar_pesquisas_trabalho_escravo_usuario_db(
                conn_val,
                user_id=uid,
                modulo=MODULO_PROTOCOLO_PRIMI,
            )
        return _normalizar_lista_unica([str(c or "").strip() for c in (cpfs or [])])
    except Exception:
        return []


def _montar_historico_consolidado(user_id: Any, limite: int) -> list[dict[str, Any]]:
    """
    Retorna até `limite` consultas únicas por CAR de origem, refletindo o
    estado mais recente daquele CAR no Protocolo Primi.
    """
    registros_brutos = listar_ultimas_consultas_modulo(
        modulo=MODULO_PROTOCOLO_PRIMI,
        user_id=user_id,
        limite=LIMITE_MAXIMO_HISTORICO,
        status_geral_in=STATUS_HISTORICO_VALIDOS,
    )

    consolidados: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()

    for item in registros_brutos:
        detalhes = parsear_detalhes_json(item.get("detalhes_json"))
        car_estadual = str(detalhes.get("car_estadual") or "").strip().upper()
        car_federal = str(detalhes.get("car_federal") or "").strip().upper()

        if not car_estadual and not car_federal:
            continue

        chave = (car_estadual, car_federal)
        if chave in vistos:
            continue
        vistos.add(chave)

        docs_item = _extrair_documentos_detalhes(detalhes)
        destinos_item = _extrair_destinos_detalhes(detalhes)

        consolidados.append(
            {
                "id": item.get("id"),
                "car_estadual": car_estadual,
                "car_federal": car_federal,
                "cnpjcpf": ", ".join(docs_item),
                "cnpjcpfs": docs_item,
                "fazendas_destino": destinos_item,
                "total_registros": int(detalhes.get("total_registros") or 0),
                "aprovado_geral": bool(detalhes.get("aprovado_geral", True)),
                "timestamp": formatar_data_hora_auditoria(item.get("timestamp")),
            }
        )

        if len(consolidados) >= limite:
            break

    return consolidados


@protocolo_primi_bp.get("/pendencias")
@login_required
def pendencias():
    """Retorna pesquisas e propriedades auxiliares salvas e ainda não limpas pelo usuário."""
    usuario_sessao = get_current_user() or {}

    ok, dados_pendencias, mensagem, status_http = consultar_pendencias_protocolo_primi(
        user_id=usuario_sessao.get("id"),
        modulo=MODULO_PROTOCOLO_PRIMI,
    )
    if not ok:
        return api_erro(mensagem, status=status_http)

    return api_ok(data=dados_pendencias, message=mensagem)


@protocolo_primi_bp.post("/consultar")
@login_required
def consultar():
    """Consulta informações e validações do Protocolo Primi."""
    usuario_sessao = get_current_user() or {}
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
    cnpjcpf = dados.get("cnpjcpf") or dados.get("cnpjcpf_trabalho") or ""
    destinos = _extrair_destinos(dados)

    user_id = usuario_sessao.get("id")
    ip_address = request.remote_addr
    user_agent = request.user_agent.string if request.user_agent else None

    sucesso, payload, erro, status_http = consultar_protocolo_primi(
        car_estadual=str(car_estadual),
        car_federal=str(car_federal),
        cnpjcpf=str(cnpjcpf),
        fazendas_destino=destinos,
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
    )

    car_ref = (
        (payload or {}).get("car_estadual")
        or str(car_estadual).strip().upper()
        or None
    )
    car_fed_ref = (
        (payload or {}).get("car_federal")
        or str(car_federal).strip().upper()
        or None
    )

    doc_informado = str(cnpjcpf or "").strip()
    te_payload = ((payload or {}).get("validacoes") or {}).get("trabalho_escravo") or {}
    docs_te = [
        str(reg.get("cnpjcpf") or "").strip()
        for reg in (te_payload.get("registros") or [])
        if isinstance(reg, dict) and str(reg.get("cnpjcpf") or "").strip()
    ]
    docs_salvos = _buscar_cpfs_salvos_seguro(user_id) if sucesso else []

    docs_lista = _normalizar_lista_unica(
        ([doc_informado] if doc_informado else []) + docs_te + docs_salvos
    )
    doc_ref = ", ".join(docs_lista) if docs_lista else None

    calculos_salvos = (
        ((payload or {}).get("validacoes") or {}).get("distancia") or {}
    ).get("calculos") or []

    destinos_calculados = _normalizar_lista_unica(
        [
            str(calc.get("destino") or "").strip().upper()
            for calc in calculos_salvos
            if isinstance(calc, dict) and str(calc.get("destino") or "").strip()
        ]
    )

    if not sucesso:
        registrar_auditoria(
            user_id=user_id,
            modulo=MODULO_PROTOCOLO_PRIMI,
            acao="CONSULTA_PROTOCOLO_PRIMI",
            status_geral="ERRO_VALIDACAO" if status_http == 400 else "ERRO_CONSULTA",
            detalhes={
                "car_estadual": car_ref,
                "car_federal": car_fed_ref,
                "cnpjcpf": doc_informado,
                "cnpjcpfs": _normalizar_lista_unica([doc_informado] if doc_informado else []),
                "fazendas_destino": [],
                "destinos_calculados": [],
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
        modulo=MODULO_PROTOCOLO_PRIMI,
        acao="CONSULTA_PROTOCOLO_PRIMI",
        status_geral="COM_REGISTROS" if total_registros > 0 else "SEM_REGISTROS",
        detalhes={
            "car_estadual": car_ref,
            "car_federal": car_fed_ref,
            "cnpjcpf": doc_ref or "",
            "cnpjcpfs": docs_lista,
            "fazendas_destino": destinos_calculados,
            "destinos_calculados": destinos_calculados,
            "total_calculos_distancia": len(calculos_salvos),
            "total_registros": total_registros,
            "aprovado_geral": bool((payload or {}).get("aprovado_geral", True)),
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


@protocolo_primi_bp.get("/historico")
@login_required
def historico():
    """
    Últimas 5 consultas concluídas do Protocolo Primi para o usuário logado,
    deduplicadas por CAR de origem e refletindo a consulta mais recente de cada CAR.
    """
    usuario_sessao = get_current_user() or {}
    limite_pedido = (
        request.args.get("limite", default=LIMITE_PADRAO_HISTORICO, type=int)
        or LIMITE_PADRAO_HISTORICO
    )
    limite = max(1, min(limite_pedido, LIMITE_PADRAO_HISTORICO))

    registros = _montar_historico_consolidado(
        user_id=usuario_sessao.get("id"),
        limite=limite,
    )
    return api_ok(data={"registros": registros})


@protocolo_primi_bp.delete("/distancia/<calculo_id>")
@login_required
def excluir_distancia(calculo_id: str):
    """Exclui um cálculo de distância do módulo Protocolo Primi."""
    usuario_sessao = get_current_user() or {}
    user_id = usuario_sessao.get("id")

    ok, mensagem, status_http = excluir_calculo_distancia_protocolo_primi(
        calculo_id=calculo_id,
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
    )

    registrar_auditoria(
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
        acao="EXCLUIR_CALCULO_DISTANCIA",
        status_geral="SUCESSO" if ok else "ERRO",
        detalhes={"calculo_id": calculo_id, "mensagem": mensagem},
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )

    if not ok:
        return api_erro(mensagem, status=status_http)

    return api_ok(message=mensagem)


@protocolo_primi_bp.delete("/trabalho-escravo/<cnpjcpf>")
@login_required
def excluir_trabalho_escravo(cnpjcpf: str):
    """Exclui pesquisa/registro de trabalho escravo do módulo Protocolo Primi."""
    usuario_sessao = get_current_user() or {}
    user_id = usuario_sessao.get("id")

    ok, mensagem, status_http = excluir_trabalho_escravo_protocolo_primi(
        cnpjcpf=cnpjcpf,
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
    )

    registrar_auditoria(
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
        acao="EXCLUIR_TRABALHO_ESCRAVO",
        status_geral="SUCESSO" if ok else "ERRO",
        detalhes={"cnpjcpf": cnpjcpf, "mensagem": mensagem},
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )

    if not ok:
        return api_erro(mensagem, status=status_http)

    return api_ok(message=mensagem)


@protocolo_primi_bp.delete("/limpar")
@protocolo_primi_bp.post("/limpar")
@login_required
def limpar_tudo():
    """Limpa propriedades auxiliares, pesquisas de trabalho escravo e contexto do usuário."""
    usuario_sessao = get_current_user() or {}
    user_id = usuario_sessao.get("id")

    ok, totais, mensagem, status_http = limpar_tudo_protocolo_primi(
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
    )

    registrar_auditoria(
        user_id=user_id,
        modulo=MODULO_PROTOCOLO_PRIMI,
        acao="LIMPAR_PROTOCOLO_PRIMI",
        status_geral="SUCESSO" if ok else "ERRO",
        detalhes={"totais": totais, "mensagem": mensagem},
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )

    if not ok:
        return api_erro(mensagem, status=status_http)

    return api_ok(data={"removidos": totais}, message=mensagem)


@protocolo_primi_bp.get("/relatorio/pdf")
@login_required
def relatorio_pdf():
    """Gera e retorna o PDF do relatório do Protocolo Primi."""
    usuario_sessao = get_current_user() or {}

    car_estadual = (request.args.get("car_estadual") or "").strip().upper()
    car_federal = (request.args.get("car_federal") or "").strip().upper()
    cnpjcpf = (request.args.get("cnpjcpf") or "").strip()

    user_id = usuario_sessao.get("id")
    nome_usuario = (
        usuario_sessao.get("nome")
        or usuario_sessao.get("name")
        or "Usuário"
    )
    ip_address = request.remote_addr
    user_agent = request.user_agent.string if request.user_agent else None

    try:
        resultado = gerar_pdf_protocolo_primi(
            car_estadual=car_estadual,
            car_federal=car_federal,
            cnpjcpf=cnpjcpf,
            user_id=user_id,
            nome_usuario=nome_usuario,
            ip_address=ip_address,
            user_agent=user_agent,
            buscar_produtividade_fn=consultar_produtividade_protocolo_primi,
            validar_area_fn=validar_reducao_area_ha,
            avaliar_distancia_fn=avaliar_distancia_entre_fazendas,
            processar_trabalho_escravo_fn=processar_trabalho_escravo,
            registrar_auditoria_fn=registrar_auditoria,
        )
        if isinstance(resultado, tuple):
            msg, status_code = resultado
            return api_erro(msg, status=status_code)
        return resultado
    except Exception as exc:
        current_app.logger.error("Erro ao gerar PDF do Protocolo Primi: %s", exc)
        return api_erro("Erro ao gerar relatório interno do sistema.", status=500)