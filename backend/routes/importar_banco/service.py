# backend/routes/importar_banco/service.py
"""Regras de negócio e orquestração modular do módulo Importar Banco de Dados."""

import shutil
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from werkzeug.datastructures import FileStorage

from backend.routes.auditoria.service import registrar_auditoria
from backend.routes.importar_banco.configs import MODULO_IMPORTAR_BANCO
from backend.routes.importar_banco.formatters import (
    formatar_data_br,
    formatar_registro_controle,
    formatar_tamanho_arquivo,
)
from backend.routes.importar_banco.pipeline import (
    JobStagingMetadata,
    ativar_arquivo_gpkg,
    carregar_metadados_staging,
    executar_pipeline_pos_importacao,
    inspecionar_schema_gpkg,
    limpar_stagings_expirados,
    obter_pasta_staging_raiz,
    preparar_arquivo_para_staging,
    remover_staging,
    reverter_ativacao_gpkg,
    salvar_metadados_staging,
    validar_assinatura_sqlite,
)
from backend.routes.importar_banco.progresso import (
    ImportacaoCancelada,
    avancar_faixa,
    cancelamento_solicitado,
    concluir_progresso,
    definir_chave_ativa,
    exigir_continuidade,
    falhar_progresso,
    limpar_cancelamento,
    obter_progresso,
    reportar_progresso,
    solicitar_cancelamento,
)
from backend.routes.importar_banco.queries import (
    atualizar_data_referencia_ativa_db,
    buscar_controle_ativo_db,
    listar_historico_atualizacoes_db,
    registrar_atualizacao_base_db,
)
from backend.routes.importar_banco.validators import (
    normalizar_data_referencia,
    normalizar_observacao,
    normalizar_origem,
    validar_job_id,
    validar_nome_e_extensao_upload,
)
from backend.utils.database.db_gpkg import (
    invalidar_cache_gpkg,
    obter_caminho_gpkg_ativo,
    obter_metadados_gpkg,
)
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict


def _extrair_usuario_info(usuario: dict[str, Any] | None) -> tuple[Any, str]:
    if not isinstance(usuario, dict):
        return None, "Sistema"
    uid = usuario.get("id")
    nome = (
        str(usuario.get("name") or usuario.get("nome") or usuario.get("login_id") or "")
        .strip()
        or "Usuário"
    )
    return uid, nome


def _reporter(chave: str | None):
    def _reportar(
        etapa: str,
        titulo: str,
        percentual: float,
        detalhe: str = "",
        atual: int | None = None,
        total: int | None = None,
        unidade: str = "",
        contexto: dict | None = None,
        itens: list | None = None,
    ) -> None:
        reportar_progresso(
            chave,
            etapa,
            titulo,
            percentual,
            detalhe,
            atual=atual,
            total=total,
            unidade=unidade,
            contexto=contexto,
            itens=itens,
        )

    return _reportar


def consultar_progresso_importacao(chave: str | None) -> tuple[bool, dict | None, str | None, int]:
    ok_chave, chave_limpa, erro = validar_job_id(chave)
    if not ok_chave:
        return False, None, erro, 400
    return True, obter_progresso(chave_limpa), None, 200


def cancelar_processo_importacao(chave: str | None) -> tuple[bool, str | None, int]:
    ok_chave, chave_limpa, erro = validar_job_id(chave)
    if not ok_chave:
        return False, erro, 400
    solicitar_cancelamento(chave_limpa)
    return True, "Cancelamento solicitado. A base em produção permanece intacta.", 200


def _gravar_upload_com_progresso(
    arquivo: FileStorage,
    destino: Path,
    chave: str | None,
) -> None:
    total = int(arquivo.content_length or 0)
    escrito = 0
    with destino.open("wb") as saida:
        while True:
            exigir_continuidade()
            bloco = arquivo.stream.read(8 * 1024 * 1024)
            if not bloco:
                break
            saida.write(bloco)
            escrito += len(bloco)
            detalhe = (
                f"{formatar_tamanho_arquivo(escrito)} de {formatar_tamanho_arquivo(total)}"
                if total
                else formatar_tamanho_arquivo(escrito)
            )
            avancar_faixa(
                _reporter(chave),
                "gravacao",
                "Gravando arquivo no servidor",
                80,
                86,
                (escrito / total) if total else 1,
                detalhe,
            )


def _auditar(
    *,
    usuario: dict[str, Any] | None,
    acao: str,
    status_geral: str,
    detalhes: dict[str, Any],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    uid, _ = _extrair_usuario_info(usuario)
    registrar_auditoria(
        user_id=uid,
        modulo=MODULO_IMPORTAR_BANCO,
        acao=acao,
        status_geral=status_geral,
        detalhes=detalhes,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def obter_painel_banco(
    *,
    origem_filtro: str | None = None,
    busca: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """Carrega estado da base .gpkg ativa, última atualização oficial e histórico."""
    try:
        try:
            meta_gpkg = obter_metadados_gpkg()
        except FileNotFoundError:
            meta_gpkg = None

        controle_ativo_row = buscar_controle_ativo_db()
        controle_ativo = (
            formatar_registro_controle(controle_ativo_row)
            if controle_ativo_row is not None
            else None
        )

        historico_rows = listar_historico_atualizacoes_db(
            origem=origem_filtro or None,
            busca=busca or None,
            limite=100,
        )
        historico = [formatar_registro_controle(r) for r in historico_rows]

        data_exibicao_br = (
            controle_ativo["data_referencia_br"]
            if controle_ativo
            else (meta_gpkg["data_base"] if meta_gpkg else "—")
        )
        data_exibicao_iso = (
            controle_ativo["data_referencia_iso"]
            if controle_ativo
            else (meta_gpkg["data_base_iso"] if meta_gpkg else "")
        )

        return (
            True,
            {
                "base_ativa": {
                    "disponivel": meta_gpkg is not None,
                    "arquivo": meta_gpkg["arquivo"] if meta_gpkg else None,
                    "tamanho_bytes": meta_gpkg["tamanho_bytes"] if meta_gpkg else 0,
                    "data_atualizacao_br": data_exibicao_br,
                    "data_atualizacao_iso": data_exibicao_iso,
                    "origem_atualizacao": (
                        controle_ativo["origem"]
                        if controle_ativo
                        else (meta_gpkg["origem_data"] if meta_gpkg else "indisponivel")
                    ),
                    "usuario_atualizacao": (
                        controle_ativo["usuario_nome"] if controle_ativo else None
                    ),
                    "observacao": controle_ativo["observacao"] if controle_ativo else "",
                    "registro_controle": controle_ativo,
                },
                "historico": historico,
            },
            None,
            200,
        )
    except sqlite3.Error as exc:
        return False, None, f"Erro ao consultar controle de bases: {exc}", 500


def inspecionar_upload_gpkg(
    *,
    arquivo: FileStorage | None,
    usuario: dict[str, Any] | None,
    progress_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """
    Fase 1 do fluxo manual: recebe upload, extrai em staging isolado e inspeciona
    todas as tabelas/colunas esperadas pelos módulos antes de tocar na base ativa.
    """
    if arquivo is None:
        return False, None, "Nenhum arquivo foi enviado.", 400

    ok_nome, nome_seguro, extensao, erro_nome = validar_nome_e_extensao_upload(
        arquivo.filename
    )
    if not ok_nome:
        return False, None, erro_nome, 400

    limpar_stagings_expirados()

    job_id = uuid4().hex[:16]
    ok_progresso, chave_progresso, _erro_progresso = validar_job_id(progress_id)
    if not ok_progresso:
        chave_progresso = job_id
    pasta_job = obter_pasta_staging_raiz() / job_id
    pasta_job.mkdir(parents=True, exist_ok=True)
    caminho_upload = pasta_job / nome_seguro
    reportar = _reporter(chave_progresso)
    definir_chave_ativa(chave_progresso)
    if cancelamento_solicitado(chave_progresso):
        definir_chave_ativa(None)
        limpar_cancelamento(chave_progresso)
        shutil.rmtree(pasta_job, ignore_errors=True)
        return (
            False,
            None,
            "Importação cancelada. A base em produção não foi alterada.",
            409,
        )

    try:
        reportar_progresso(
            chave_progresso,
            "gravacao",
            "Arquivo recebido",
            80,
            "Gravando a base no staging isolado",
        )
        _gravar_upload_com_progresso(arquivo, caminho_upload, chave_progresso)
        reportar_progresso(
            chave_progresso,
            "preparacao",
            "Preparando o arquivo",
            86,
            "Extraindo e validando o GeoPackage" if extensao == ".zip" else "Validando o GeoPackage",
        )
        caminho_banco, nome_final = preparar_arquivo_para_staging(
            caminho_upload=caminho_upload,
            extensao=extensao,
            pasta_job=pasta_job,
            nome_original=nome_seguro,
        )
        reportar_progresso(
            chave_progresso,
            "schema",
            "Conferindo o schema",
            88,
            "Comparando tabelas e colunas com os módulos",
        )
        inspecao = inspecionar_schema_gpkg(caminho_banco, reportar=reportar)

        meta = JobStagingMetadata(
            job_id=job_id,
            arquivo_original=nome_seguro,
            arquivo_banco_staging=str(caminho_banco),
            nome_banco_final=nome_final,
            tamanho_bytes=int(inspecao["tamanho_bytes"]),
            inspecao=inspecao,
        )
        salvar_metadados_staging(pasta_job, meta)

        _auditar(
            usuario=usuario,
            acao="INSPECIONAR_UPLOAD_GPKG",
            status_geral=str(inspecao["status_validacao"]).upper(),
            detalhes={
                "job_id": job_id,
                "arquivo_original": nome_seguro,
                "total_avisos": inspecao["total_avisos"],
                "possui_criticos": inspecao["possui_criticos"],
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
        concluir_progresso(
            chave_progresso,
            "Análise concluída",
            "O banco em produção ainda não foi alterado.",
        )

        return (
            True,
            {
                "job_id": job_id,
                "arquivo_original": nome_seguro,
                "nome_banco_final": nome_final,
                "inspecao": inspecao,
            },
            "Arquivo analisado com sucesso.",
            200,
        )
    except ValueError as exc:
        falhar_progresso(chave_progresso, str(exc))
        shutil.rmtree(pasta_job, ignore_errors=True)
        _auditar(
            usuario=usuario,
            acao="INSPECIONAR_UPLOAD_GPKG",
            status_geral="ERRO",
            detalhes={"job_id": job_id, "arquivo_original": nome_seguro, "erro": str(exc)},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return False, None, str(exc), 400
    except zipfile.BadZipFile:
        falhar_progresso(chave_progresso, "O arquivo ZIP enviado está corrompido ou inválido.")
        shutil.rmtree(pasta_job, ignore_errors=True)
        _auditar(
            usuario=usuario,
            acao="INSPECIONAR_UPLOAD_GPKG",
            status_geral="ERRO",
            detalhes={
                "job_id": job_id,
                "arquivo_original": nome_seguro,
                "erro": "ZIP corrompido ou inválido",
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return False, None, "O arquivo ZIP enviado está corrompido ou inválido.", 400
    except ImportacaoCancelada as exc:
        falhar_progresso(chave_progresso, str(exc))
        shutil.rmtree(pasta_job, ignore_errors=True)
        return False, None, str(exc), 409
    except Exception as exc:  # noqa: BLE001 — fronteira HTTP: qualquer falha vira 500 auditado
        falhar_progresso(chave_progresso, "Falha ao inspecionar o arquivo enviado.")
        shutil.rmtree(pasta_job, ignore_errors=True)
        _auditar(
            usuario=usuario,
            acao="INSPECIONAR_UPLOAD_GPKG",
            status_geral="ERRO",
            detalhes={"job_id": job_id, "arquivo_original": nome_seguro, "erro": str(exc)},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return False, None, f"Falha ao inspecionar arquivo: {exc}", 500
    finally:
        definir_chave_ativa(None)
        limpar_cancelamento(chave_progresso)


def inspecionar_base_ativa_atual(
    *,
    usuario: dict[str, Any] | None,
    progress_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """Executa a inspeção de schema diretamente na base .gpkg ativa em produção."""
    ok_progresso, chave_progresso, _erro_progresso = validar_job_id(progress_id)
    if not ok_progresso:
        chave_progresso = None
    definir_chave_ativa(chave_progresso)
    if chave_progresso and cancelamento_solicitado(chave_progresso):
        definir_chave_ativa(None)
        limpar_cancelamento(chave_progresso)
        return (
            False,
            None,
            "Importação cancelada. A base em produção não foi alterada.",
            409,
        )
    try:
        reportar_progresso(
            chave_progresso,
            "schema",
            "Validando a base ativa",
            8,
            "Lendo tabelas e colunas da base em produção",
        )
        caminho_ativo = obter_caminho_gpkg_ativo()
        inspecao = inspecionar_schema_gpkg(
            caminho_ativo,
            reportar=_reporter(chave_progresso),
            inicio_faixa=12,
            fim_faixa=96,
        )
        concluir_progresso(chave_progresso, "Validação concluída", caminho_ativo.name)
        _auditar(
            usuario=usuario,
            acao="INSPECIONAR_BASE_ATIVA_GPKG",
            status_geral=str(inspecao["status_validacao"]).upper(),
            detalhes={
                "arquivo": caminho_ativo.name,
                "total_avisos": inspecao["total_avisos"],
                "possui_criticos": inspecao["possui_criticos"],
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return (
            True,
            {"arquivo": caminho_ativo.name, "inspecao": inspecao},
            "Diagnóstico da base ativa concluído.",
            200,
        )
    except FileNotFoundError as exc:
        falhar_progresso(chave_progresso, str(exc))
        return False, None, str(exc), 404
    except ImportacaoCancelada as exc:
        falhar_progresso(chave_progresso, str(exc))
        return False, None, str(exc), 409
    except Exception as exc:  # noqa: BLE001 — fronteira HTTP: qualquer falha vira 500
        falhar_progresso(chave_progresso, "Erro ao inspecionar a base ativa.")
        return False, None, f"Erro ao inspecionar base ativa: {exc}", 500
    finally:
        definir_chave_ativa(None)
        limpar_cancelamento(chave_progresso)


def importar_gpkg_programatico(
    *,
    caminho_arquivo_gpkg: str | Path,
    arquivo_original: str,
    nome_banco_final: str,
    aceitar_avisos: bool,
    origem: str = "automatico",
    observacao: str | None = None,
    data_referencia: str | None = None,
    usuario: dict[str, Any] | None = None,
    inspecao_previa: dict[str, Any] | None = None,
    progress_id: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """
    Núcleo modular reutilizável tanto pelo fluxo manual (staging) quanto por uma
    futura automação programada (origem='automatico').
    """
    caminho = Path(caminho_arquivo_gpkg)
    validar_assinatura_sqlite(caminho)

    inspecao = inspecao_previa or inspecionar_schema_gpkg(caminho)
    if inspecao["possui_avisos"] and not aceitar_avisos:
        return (
            False,
            {"inspecao": inspecao},
            "A base possui avisos de schema. Confirme explicitamente para continuar ou cancele.",
            409,
        )

    ok_data, data_iso, erro_data = normalizar_data_referencia(data_referencia)
    if not ok_data:
        return False, None, erro_data, 400
    data_ref_final = data_iso or datetime.now().strftime("%Y-%m-%d")

    ok_obs, obs_limpa, erro_obs = normalizar_observacao(observacao)
    if not ok_obs:
        return False, None, erro_obs, 400

    # Pipeline só altera o arquivo em staging. A base ativa e controle_base_gpkg
    # permanecem intactos até todas as etapas abaixo concluírem com sucesso.
    reportar = _reporter(progress_id)
    definir_chave_ativa(progress_id)
    if cancelamento_solicitado(progress_id):
        raise ImportacaoCancelada(
            "Importação cancelada. A base em produção não foi alterada."
        )
    reportar_progresso(
        progress_id,
        "indices",
        "Preparando a nova base",
        4,
        "A base em produção ainda não foi trocada",
    )
    resumo_pipeline = executar_pipeline_pos_importacao(caminho, reportar=reportar)
    ativacao = ativar_arquivo_gpkg(caminho, nome_banco_final, reportar=reportar)
    caminho_ativo_final = ativacao.caminho_ativo
    tamanho_final = caminho_ativo_final.stat().st_size

    uid, usuario_nome = _extrair_usuario_info(usuario)
    origem_norm = normalizar_origem(origem)

    resumo_completo = {
        "pipeline": resumo_pipeline,
        "validacao": {
            "status_validacao": inspecao["status_validacao"],
            "total_avisos": inspecao["total_avisos"],
            "total_tabelas_ok": inspecao["total_tabelas_ok"],
            "total_tabelas_contrato": inspecao["total_tabelas_contrato"],
            "avisos": inspecao["avisos"],
            "aceitou_avisos": bool(inspecao["possui_avisos"] and aceitar_avisos),
        },
    }

    reportar_progresso(
        progress_id,
        "controle",
        "Gravando a data da base",
        98,
        "Registrando a atualização no sistema",
    )
    try:
        registro_id = registrar_atualizacao_base_db(
            arquivo_nome=caminho_ativo_final.name,
            arquivo_original=arquivo_original,
            caminho_arquivo=str(caminho_ativo_final),
            tamanho_bytes=tamanho_final,
            origem=origem_norm,
            status="ATIVO",
            data_referencia_base=data_ref_final,
            total_tabelas=int(inspecao["total_tabelas_banco"]),
            total_avisos=int(inspecao["total_avisos"]),
            resumo=resumo_completo,
            observacao=obs_limpa,
            usuario_id=uid,
            usuario_nome=usuario_nome,
        )
    except Exception:
        reverter_ativacao_gpkg(
            caminho_ativo=ativacao.caminho_ativo,
            caminho_backup=ativacao.caminho_backup,
            caminho_anterior=ativacao.caminho_anterior,
        )
        raise

    return (
        True,
        {
            "registro_id": registro_id,
            "arquivo_ativo": caminho_ativo_final.name,
            "data_referencia_iso": data_ref_final,
            "data_referencia_br": formatar_data_br(data_ref_final),
            "origem": origem_norm,
            "pipeline": resumo_pipeline,
            "total_avisos": int(inspecao["total_avisos"]),
        },
        "Base de dados importada, validada e ativada com sucesso.",
        200,
    )


def confirmar_importacao_staging(
    *,
    job_id: str | None,
    aceitar_avisos: bool,
    observacao: str | None,
    data_referencia: str | None,
    usuario: dict[str, Any] | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """Fase 2 do fluxo manual: executa pipeline no arquivo em staging e promove para produção."""
    ok_job, job_limpo, erro_job = validar_job_id(job_id)
    if not ok_job:
        return False, None, erro_job, 400

    try:
        pasta_job, meta = carregar_metadados_staging(job_limpo)
    except FileNotFoundError as exc:
        return False, None, str(exc), 404

    try:
        ok, payload, msg, status_http = importar_gpkg_programatico(
            caminho_arquivo_gpkg=meta.arquivo_banco_staging,
            arquivo_original=meta.arquivo_original,
            nome_banco_final=meta.nome_banco_final,
            aceitar_avisos=aceitar_avisos,
            origem="manual",
            observacao=observacao,
            data_referencia=data_referencia,
            usuario=usuario,
            inspecao_previa=meta.inspecao,
            progress_id=job_limpo,
        )

        if ok:
            concluir_progresso(
                job_limpo,
                "Base ativada",
                "Índices, municípios, acentuação e troca concluídos.",
            )
            shutil.rmtree(pasta_job, ignore_errors=True)
            _auditar(
                usuario=usuario,
                acao="ATIVAR_BASE_GPKG",
                status_geral="COM_AVISOS" if (payload or {}).get("total_avisos", 0) > 0 else "SUCESSO",
                detalhes={
                    "job_id": job_limpo,
                    "arquivo_original": meta.arquivo_original,
                    "arquivo_ativo": (payload or {}).get("arquivo_ativo"),
                    "data_referencia_iso": (payload or {}).get("data_referencia_iso"),
                    "aceitou_avisos": aceitar_avisos,
                    "total_avisos": (payload or {}).get("total_avisos", 0),
                },
                ip_address=ip_address,
                user_agent=user_agent,
            )
        else:
            if status_http != 409:
                falhar_progresso(job_limpo, msg or "Falha ao processar e ativar o banco.")
            _auditar(
                usuario=usuario,
                acao="ATIVAR_BASE_GPKG",
                status_geral="AGUARDANDO_CONFIRMACAO" if status_http == 409 else "ERRO",
                detalhes={"job_id": job_limpo, "erro": msg},
                ip_address=ip_address,
                user_agent=user_agent,
            )

        return ok, payload, msg, status_http
    except ImportacaoCancelada as exc:
        falhar_progresso(job_limpo, str(exc))
        shutil.rmtree(pasta_job, ignore_errors=True)
        _auditar(
            usuario=usuario,
            acao="ATIVAR_BASE_GPKG",
            status_geral="CANCELADO",
            detalhes={"job_id": job_limpo, "erro": str(exc)},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return False, None, str(exc), 409
    except Exception as exc:  # noqa: BLE001 — fronteira HTTP: falha de pipeline vira 500 auditado
        falhar_progresso(job_limpo, "Falha ao processar e ativar o banco.")
        shutil.rmtree(pasta_job, ignore_errors=True)
        _auditar(
            usuario=usuario,
            acao="ATIVAR_BASE_GPKG",
            status_geral="ERRO_PIPELINE",
            detalhes={"job_id": job_limpo, "erro": str(exc)},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return False, None, f"Falha ao processar e ativar o banco: {exc}", 500
    finally:
        definir_chave_ativa(None)
        limpar_cancelamento(job_limpo)


def cancelar_staging_gpkg(
    *,
    job_id: str | None,
    usuario: dict[str, Any] | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[bool, str, int]:
    """Descarta o banco temporário em staging, mantendo a base ativa intacta."""
    ok_job, job_limpo, erro_job = validar_job_id(job_id)
    if not ok_job:
        return False, erro_job or "job_id inválido.", 400

    removido = remover_staging(job_limpo)
    _auditar(
        usuario=usuario,
        acao="CANCELAR_IMPORTACAO_GPKG",
        status_geral="CANCELADO",
        detalhes={"job_id": job_limpo, "removido": removido},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return True, "Importação cancelada. O banco de dados atual permaneceu intacto.", 200


def atualizar_data_referencia_manual(
    *,
    data_referencia: str | None,
    observacao: str | None,
    usuario: dict[str, Any] | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """
    Permite que master/gerente alterem manualmente a data oficial da última
    atualização exibida pelo sistema.
    """
    ok_data, data_iso, erro_data = normalizar_data_referencia(data_referencia)
    if not ok_data or not data_iso:
        return False, None, erro_data or "Informe a data da última atualização.", 400

    ok_obs, obs_limpa, erro_obs = normalizar_observacao(observacao)
    if not ok_obs:
        return False, None, erro_obs, 400

    uid, usuario_nome = _extrair_usuario_info(usuario)

    try:
        controle_ativo = buscar_controle_ativo_db()
        if controle_ativo is not None:
            atualizar_data_referencia_ativa_db(
                registro_id=int(controle_ativo["id"]),
                data_referencia_base=data_iso,
                observacao=obs_limpa,
            )
            arquivo_nome = str(controle_ativo["arquivo_nome"])
        else:
            # Caso ainda não haja registro no controle (base colocada manualmente em instance/)
            meta = obter_metadados_gpkg()
            arquivo_nome = meta["arquivo"]
            registrar_atualizacao_base_db(
                arquivo_nome=meta["arquivo"],
                arquivo_original=meta["arquivo"],
                caminho_arquivo=meta["caminho"],
                tamanho_bytes=int(meta["tamanho_bytes"]),
                origem="ajuste_data",
                status="ATIVO",
                data_referencia_base=data_iso,
                total_tabelas=0,
                total_avisos=0,
                resumo={"ajuste_manual_inicial": True},
                observacao=obs_limpa or "Ajuste manual da data de atualização da base.",
                usuario_id=uid,
                usuario_nome=usuario_nome,
            )

        invalidar_cache_gpkg()
        get_municipios_dict(forcar_recarregar=True)

        _auditar(
            usuario=usuario,
            acao="ATUALIZAR_DATA_BASE_GPKG",
            status_geral="SUCESSO",
            detalhes={
                "arquivo": arquivo_nome,
                "data_referencia_iso": data_iso,
                "observacao": obs_limpa,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return (
            True,
            {
                "data_referencia_iso": data_iso,
                "data_referencia_br": formatar_data_br(data_iso),
                "observacao": obs_limpa or "",
            },
            "Data de atualização da base salva com sucesso.",
            200,
        )
    except FileNotFoundError as exc:
        return False, None, str(exc), 404
    except sqlite3.Error as exc:
        return False, None, f"Erro ao atualizar data da base: {exc}", 500