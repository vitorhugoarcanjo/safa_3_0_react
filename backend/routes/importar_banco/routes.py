# backend/routes/importar_banco/routes.py
"""Endpoints HTTP do módulo Importar Banco de Dados (restrito a master e gerente)."""

from flask import Blueprint, request

from backend.middlewares.auth_middleware import get_current_user, roles_required
from backend.routes.importar_banco.permissions import usuario_pode_gerenciar_banco
from backend.routes.importar_banco.service import (
    atualizar_data_referencia_manual,
    cancelar_processo_importacao,
    cancelar_staging_gpkg,
    confirmar_importacao_staging,
    consultar_progresso_importacao,
    inspecionar_base_ativa_atual,
    inspecionar_upload_gpkg,
    obter_painel_banco,
)
from backend.utils.responses import api_erro, api_ok

importar_banco_bp = Blueprint("importar_banco", __name__)


@importar_banco_bp.get("/painel")
@roles_required("master", "gerente")
def painel():
    """Retorna metadados da base .gpkg ativa, última atualização e histórico."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    origem = (request.args.get("origem") or "").strip()
    busca = (request.args.get("busca") or "").strip()

    ok, data, erro, status = obter_painel_banco(
        origem_filtro=origem or None,
        busca=busca or None,
    )
    if not ok:
        return api_erro(erro or "Falha ao carregar dados do banco.", status=status)
    return api_ok(data=data)


@importar_banco_bp.post("/inspecionar")
@roles_required("master", "gerente")
def inspecionar_upload():
    """Fase 1: recebe .gpkg/.sqlite/.zip em staging e valida tabelas/colunas dos módulos."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    arquivo = request.files.get("arquivo")
    ok, data, msg, status = inspecionar_upload_gpkg(
        arquivo=arquivo,
        usuario=usuario,
        progress_id=request.form.get("progress_id"),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )
    if not ok:
        return api_erro(msg or "Falha ao inspecionar arquivo.", status=status)
    return api_ok(data=data, message=msg)


@importar_banco_bp.post("/inspecionar-ativa")
@roles_required("master", "gerente")
def inspecionar_ativa():
    """Roda a validação inteligente de tabelas e colunas sobre a base .gpkg em produção."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    dados = request.get_json(silent=True) or {}
    ok, data, msg, status = inspecionar_base_ativa_atual(
        usuario=usuario,
        progress_id=dados.get("progress_id"),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )
    if not ok:
        return api_erro(msg or "Falha ao validar base ativa.", status=status)
    return api_ok(data=data, message=msg)


@importar_banco_bp.post("/confirmar")
@roles_required("master", "gerente")
def confirmar_importacao():
    """Fase 2: executa índices, municípios, saneamento de encoding e ativa a nova base."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    dados = request.get_json(silent=True) or {}
    ok, data, msg, status = confirmar_importacao_staging(
        job_id=dados.get("job_id"),
        aceitar_avisos=bool(dados.get("aceitar_avisos", False)),
        observacao=dados.get("observacao"),
        data_referencia=dados.get("data_referencia"),
        usuario=usuario,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )
    if not ok:
        return api_erro(msg or "Falha ao ativar nova base.", status=status, errors=data)
    return api_ok(data=data, message=msg)


@importar_banco_bp.delete("/staging/<job_id>")
@roles_required("master", "gerente")
def cancelar_staging(job_id: str):
    """Descarta arquivo em staging sem alterar o banco de dados em produção."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    ok, msg, status = cancelar_staging_gpkg(
        job_id=job_id,
        usuario=usuario,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )
    if not ok:
        return api_erro(msg, status=status)
    return api_ok(message=msg)


@importar_banco_bp.get("/progresso/<progress_id>")
@roles_required("master", "gerente")
def progresso_importacao(progress_id: str):
    """Devolve a etapa atual da inspeção ou da ativação da base."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    ok, data, erro, status = consultar_progresso_importacao(progress_id)
    if not ok:
        return api_erro(erro or "Progresso indisponível.", status=status)
    return api_ok(data=data)


@importar_banco_bp.post("/progresso/<progress_id>/cancelar")
@roles_required("master", "gerente")
def cancelar_progresso_importacao(progress_id: str):
    """Pede a interrupção da inspeção ou da ativação em andamento."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    ok, msg, status = cancelar_processo_importacao(progress_id)
    if not ok:
        return api_erro(msg or "Não foi possível cancelar.", status=status)
    return api_ok(message=msg)


@importar_banco_bp.patch("/data-atualizacao")
@roles_required("master", "gerente")
def editar_data_atualizacao():
    """Permite a master/gerente ajustar manualmente a data oficial da última atualização."""
    usuario = get_current_user()
    if not usuario_pode_gerenciar_banco(usuario):
        return api_erro("Você não tem permissão para acessar este recurso.", status=403)

    dados = request.get_json(silent=True) or {}
    ok, data, msg, status = atualizar_data_referencia_manual(
        data_referencia=dados.get("data_referencia"),
        observacao=dados.get("observacao"),
        usuario=usuario,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string if request.user_agent else None,
    )
    if not ok:
        return api_erro(msg or "Falha ao atualizar data.", status=status)
    return api_ok(data=data, message=msg)