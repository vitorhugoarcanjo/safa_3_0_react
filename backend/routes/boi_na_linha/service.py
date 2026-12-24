"""Orquestração da consulta e das validações do Programa Boi na Linha."""

import json
import logging
import sqlite3
from typing import Any

from backend.routes.boi_na_linha.configs import (
    COLUNAS_PREVIEW_BOI_NA_LINHA,
    CONJUNTOS_TABELAS_BOI_NA_LINHA,
    DESCRICOES_CONJUNTOS_BOI_NA_LINHA,
    NOMES_TABELAS_BOI_NA_LINHA,
)
from backend.routes.boi_na_linha.formatters import formatar_tabela_boi_na_linha
from backend.routes.boi_na_linha.queries import (
    abrir_gpkg,
    buscar_contexto_car_usuario_db,
    buscar_preview,
    conexao_validacao_db,
    contar_registros,
    excluir_calculo_distancia_db,
    excluir_pesquisa_trabalho_escravo_db,
    limpar_dados_boi_na_linha_usuario_db,
    listar_calculos_distancia_db,
    listar_pesquisas_trabalho_escravo_usuario_db,
    montar_where_car,
    salvar_contexto_car_usuario_db,
    verificar_correspondencia_car,
)
from backend.routes.boi_na_linha.relatorio.validacoes_camadas import (
    avaliar_pendencias_car,
    listar_pendencias,
)
from backend.routes.boi_na_linha.validacoes import (
    consultar_produtividade_boi_na_linha,
    processar_calculos_distancia,
    processar_trabalho_escravo,
    validar_reducao_area_ha,
)
from backend.routes.boi_na_linha.validators import validar_parametros_boi_na_linha
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict

logger = logging.getLogger(__name__)

MODULO_BOI_NA_LINHA = "boi_na_linha"


def normalizar_user_id_boi_na_linha(user_id: Any) -> Any:
    if user_id is None:
        return None
    texto = str(user_id).strip()
    if texto == "":
        return None
    return int(texto) if texto.isdigit() else user_id


def parsear_detalhes_json_boi_na_linha(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw or not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def _processar_tabela_conjunto(
    cursor: sqlite3.Cursor,
    tabela: str,
    where_sql: str,
    params: list[str],
    municipios_dict: dict[int, str],
) -> dict[str, Any]:
    """Processa contagem e prévia de uma tabela no .gpkg."""
    colunas_base = COLUNAS_PREVIEW_BOI_NA_LINHA.get(tabela, [])
    nome_tabela = NOMES_TABELAS_BOI_NA_LINHA.get(tabela, tabela)

    if not colunas_base:
        return {
            "codigo": tabela,
            "tabela": nome_tabela,
            "total": 0,
            "colunas": [],
            "preview": [],
        }

    try:
        total = contar_registros(cursor, tabela, where_sql, params)
        if tabela == "61010100":
            colunas_consulta = list(colunas_base)
            if "REQUERIMEN" not in colunas_consulta:
                colunas_consulta.append("REQUERIMEN")
            linhas = buscar_preview(
                cursor,
                tabela,
                colunas_consulta,
                where_sql,
                params,
                order_by_sql='ORDER BY "REQUERIMEN" DESC',
            )
            colunas_tecnicas = colunas_consulta
        else:
            linhas = buscar_preview(cursor, tabela, colunas_base, where_sql, params)
            colunas_tecnicas = list(colunas_base)

        return formatar_tabela_boi_na_linha(
            tabela=tabela,
            nome_tabela=nome_tabela,
            total=total,
            colunas_tecnicas=colunas_tecnicas,
            linhas_brutas=linhas,
            municipios_dict=municipios_dict,
        )
    except sqlite3.OperationalError:
        return {
            "codigo": tabela,
            "tabela": nome_tabela,
            "total": 0,
            "colunas": [],
            "preview": [],
            "erro_tabela": "Tabela indisponível ou sem colunas esperadas na base atual.",
        }


def _montar_conjuntos_gpkg(
    cursor: sqlite3.Cursor,
    *,
    car_norm: str,
    car_fed_norm: str,
    where_sql: str,
    params: list[str],
    municipios_dict: dict[int, str],
) -> tuple[list[dict[str, Any]], int]:
    conjuntos_payload: list[dict[str, Any]] = []
    total_geral_registros = 0

    for nome_conjunto, tabelas in CONJUNTOS_TABELAS_BOI_NA_LINHA.items():
        tabelas_resultado: list[dict[str, Any]] = []
        total_conjunto = 0

        for tabela in tabelas:
            item_tabela = _processar_tabela_conjunto(
                cursor=cursor,
                tabela=tabela,
                where_sql=where_sql,
                params=params,
                municipios_dict=municipios_dict,
            )
            total_conjunto += int(item_tabela.get("total") or 0)
            tabelas_resultado.append(item_tabela)

        total_geral_registros += total_conjunto
        conjuntos_payload.append(
            {
                "nome": nome_conjunto,
                "descricao": DESCRICOES_CONJUNTOS_BOI_NA_LINHA.get(
                    nome_conjunto, ""
                ),
                "total_registros": total_conjunto,
                "possui_dados": total_conjunto > 0,
                "tabelas": tabelas_resultado,
            }
        )

    produtividade = consultar_produtividade_boi_na_linha(
        cursor,
        car_estadual=car_norm or None,
        car_federal=car_fed_norm or None,
    )
    total_prod = int(produtividade.get("total") or 0)
    total_geral_registros += total_prod
    conjuntos_payload.append(
        {
            "nome": "PRODUTIVIDADE",
            "descricao": DESCRICOES_CONJUNTOS_BOI_NA_LINHA.get(
                "PRODUTIVIDADE", ""
            ),
            "total_registros": total_prod,
            "possui_dados": total_prod > 0,
            "tabelas": [produtividade],
        }
    )

    return conjuntos_payload, total_geral_registros


def consultar_boi_na_linha(
    *,
    car_estadual: str | None,
    car_federal: str | None,
    cnpjcpf: str | None = None,
    fazendas_destino: list[str | None] | None = None,
    user_id: Any = None,
    modulo: str = MODULO_BOI_NA_LINHA,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """
    Executa validação de parâmetros, consulta no .gpkg e validações específicas
    do Programa Boi na Linha.
    """
    valido, dados_val, erro_val = validar_parametros_boi_na_linha(
        car_estadual=car_estadual,
        car_federal=car_federal,
        cnpjcpf=cnpjcpf,
        fazendas_destino=fazendas_destino,
    )
    if not valido or not dados_val:
        return False, None, erro_val or "Parâmetros inválidos.", 400

    car_norm = dados_val["car_estadual"]
    car_fed_norm = dados_val["car_federal"]
    doc_limpo = dados_val["cnpjcpf"]
    destinos = dados_val["fazendas_destino"]

    where_sql, params = montar_where_car(
        car_estadual=car_norm or None,
        car_federal=car_fed_norm or None,
    )
    if not where_sql:
        return False, None, "Filtro de consulta inválido.", 400

    uid = normalizar_user_id_boi_na_linha(user_id)

    try:
        with abrir_gpkg() as conexao_gpkg:
            cursor = conexao_gpkg.cursor()
            try:
                if car_norm and car_fed_norm:
                    if not verificar_correspondencia_car(cursor, car_norm, car_fed_norm):
                        return (
                            False,
                            None,
                            "CAR Estadual e CAR Federal não correspondem ao mesmo registro.",
                            400,
                        )

                municipios_dict = get_municipios_dict()
                conjuntos_payload, total_geral_registros = _montar_conjuntos_gpkg(
                    cursor,
                    car_norm=car_norm,
                    car_fed_norm=car_fed_norm,
                    where_sql=where_sql,
                    params=params,
                    municipios_dict=municipios_dict,
                )

                car_origem = car_norm or car_fed_norm
                validacao_area = validar_reducao_area_ha(
                    cursor, numeroesta=car_norm or None
                )
                avaliacoes_origem = avaliar_pendencias_car(
                    cursor, car_origem, validar_reducao_area_ha
                )
                pendencias_origem = listar_pendencias(avaliacoes_origem)

                calculos_distancia: list[dict[str, Any]] = []
                alertas_distancia: list[str] = []
                toast_distancia: list[str] = []
                trabalho_escravo_res: dict[str, Any]

                try:
                    with conexao_validacao_db() as conn_val:
                        if uid is not None:
                            salvar_contexto_car_usuario_db(
                                conn_val,
                                user_id=uid,
                                car_estadual=car_norm,
                                car_federal=car_fed_norm,
                                modulo=modulo,
                            )

                        calculos_distancia, alertas_distancia, toast_distancia = (
                            processar_calculos_distancia(
                                cursor,
                                conn_val,
                                user_id=uid,
                                car_origem=car_origem,
                                fazendas_destino=destinos,
                                modulo=modulo,
                            )
                        )
                        trabalho_escravo_res = processar_trabalho_escravo(
                            conn_val,
                            user_id=uid,
                            cnpjcpf_limpo=doc_limpo,
                            modulo=modulo,
                        )
                except sqlite3.Error as exc:
                    logger.error("Erro ao acessar validacion.db na consulta: %s", exc)
                    calculos_distancia, alertas_distancia, toast_distancia = (
                        processar_calculos_distancia(
                            cursor,
                            None,
                            user_id=uid,
                            car_origem=car_origem,
                            fazendas_destino=destinos,
                            modulo=modulo,
                        )
                    )
                    trabalho_escravo_res = processar_trabalho_escravo(
                        None,
                        user_id=uid,
                        cnpjcpf_limpo=doc_limpo,
                        modulo=modulo,
                    )
            finally:
                cursor.close()

        avisos_ja_salvos: list[str] = list(toast_distancia)
        if trabalho_escravo_res.get("aviso_duplicado"):
            avisos_ja_salvos.append(str(trabalho_escravo_res["aviso_duplicado"]))

        aprovado_te = trabalho_escravo_res.get("aprovado")
        aprovado_geral = (
            not pendencias_origem
            and (aprovado_te is not False)
            and all(bool(item.get("aprovado", False)) for item in calculos_distancia)
        )

        payload = {
            "car_estadual": car_norm,
            "car_federal": car_fed_norm,
            "cnpjcpf": doc_limpo,
            "total_registros": total_geral_registros,
            "aprovado_geral": aprovado_geral,
            "avisos_ja_salvos": avisos_ja_salvos,
            "conjuntos": conjuntos_payload,
            "validacoes": {
                "area_ha": validacao_area,
                "pendencias_origem": pendencias_origem,
                "trabalho_escravo": trabalho_escravo_res,
                "distancia": {
                    "calculos": calculos_distancia,
                    "alertas": alertas_distancia,
                },
            },
        }
        return True, payload, None, 200

    except FileNotFoundError as exc:
        return False, None, str(exc), 500
    except RuntimeError as exc:
        return False, None, str(exc), 503
    except sqlite3.Error as exc:
        return (
            False,
            None,
            f"Erro ao acessar a base de dados do Programa Boi na Linha: {exc}",
            500,
        )
    except ValueError as exc:
        return False, None, str(exc), 400


def consultar_pendencias_boi_na_linha(
    *,
    user_id: Any,
    modulo: str = MODULO_BOI_NA_LINHA,
) -> tuple[bool, dict[str, Any] | None, str, int]:
    """Consulta itens salvos (CAR, distância e trabalho escravo) pendentes do usuário."""
    uid = normalizar_user_id_boi_na_linha(user_id)
    if uid is None:
        return False, None, "Usuário não identificado para consultar pendências.", 400

    try:
        with conexao_validacao_db() as conn_val:
            cpfs = listar_pesquisas_trabalho_escravo_usuario_db(
                conn_val,
                user_id=uid,
                modulo=modulo,
            )
            calculos = listar_calculos_distancia_db(
                conn_val,
                user_id=uid,
                modulo=modulo,
            )
            car_est_salvo, car_fed_salvo = buscar_contexto_car_usuario_db(
                conn_val,
                user_id=uid,
                modulo=modulo,
            )

        auxiliares = [
            {
                "id": row[0],
                "origem": row[1],
                "destino": row[2],
                "distancia_km": round(float(row[3] or 0.0), 2),
                "status": row[5] if len(row) > 5 else None,
            }
            for row in calculos
        ]

        car_est = str(car_est_salvo or "").strip().upper()
        car_fed = str(car_fed_salvo or "").strip().upper()
        if not car_est and auxiliares:
            car_est = str(auxiliares[0].get("origem") or "").strip().upper()

        tem_car = bool(car_est or car_fed)
        total_pendentes = len(cpfs) + len(auxiliares) + (1 if tem_car and len(cpfs) + len(auxiliares) == 0 else 0)

        resumo = {
            "possui_pendencias": bool(tem_car or len(cpfs) > 0 or len(auxiliares) > 0),
            "total_pendentes": total_pendentes,
            "total_trabalho_escravo": len(cpfs),
            "total_calculos_distancia": len(auxiliares),
            "car_estadual": car_est,
            "car_federal": car_fed,
            "cnpjcpfs_salvos": cpfs,
            "calculos_distancia": auxiliares,
        }
        return True, resumo, "Pendências consultadas com sucesso.", 200
    except sqlite3.Error as exc:
        return False, None, f"Erro ao consultar pendências do usuário: {exc}", 500


def excluir_calculo_distancia_boi_na_linha(
    *,
    calculo_id: Any,
    user_id: Any = None,
    modulo: str = MODULO_BOI_NA_LINHA,
) -> tuple[bool, str, int]:
    """Remove um cálculo de distância salvo em pesquisas_calculos_distancia (validacion.db)."""
    try:
        id_num = int(str(calculo_id).strip())
    except (ValueError, TypeError):
        return False, "ID do cálculo de distância inválido.", 400

    uid = normalizar_user_id_boi_na_linha(user_id)

    try:
        with conexao_validacao_db() as conn_val:
            removidos = excluir_calculo_distancia_db(
                conn_val,
                calculo_id=id_num,
                user_id=uid,
                modulo=modulo,
            )
            if removidos == 0:
                return False, "Cálculo de distância não encontrado.", 404
            return True, "Cálculo de distância excluído com sucesso.", 200
    except sqlite3.Error as exc:
        return False, f"Erro ao excluir cálculo de distância: {exc}", 500


def excluir_trabalho_escravo_boi_na_linha(
    *,
    cnpjcpf: str,
    user_id: Any = None,
    modulo: str = MODULO_BOI_NA_LINHA,
) -> tuple[bool, str, int]:
    """Remove os registros de pesquisa do usuário em pesquisas_trabalho_escravo."""
    doc_limpo = "".join(ch for ch in (cnpjcpf or "") if ch.isdigit())
    if not doc_limpo:
        return False, "CPF/CNPJ inválido para exclusão.", 400

    uid = normalizar_user_id_boi_na_linha(user_id)

    try:
        with conexao_validacao_db() as conn_val:
            removidos = excluir_pesquisa_trabalho_escravo_db(
                conn_val,
                cnpjcpf_limpo=doc_limpo,
                user_id=uid,
                modulo=modulo,
            )
            if removidos == 0:
                return False, "Registro de trabalho escravo não encontrado.", 404
            return True, "Registro de trabalho escravo excluído com sucesso.", 200
    except sqlite3.Error as exc:
        return False, f"Erro ao excluir registro de trabalho escravo: {exc}", 500


def limpar_tudo_boi_na_linha(
    *,
    user_id: Any,
    modulo: str = MODULO_BOI_NA_LINHA,
) -> tuple[bool, dict[str, int] | None, str, int]:
    """Limpa registros de validação (distância, trabalho escravo e contexto de CAR) do usuário."""
    uid = normalizar_user_id_boi_na_linha(user_id)
    if uid is None:
        return False, None, "Usuário não identificado para limpeza.", 400

    try:
        with conexao_validacao_db() as conn_val:
            totais = limpar_dados_boi_na_linha_usuario_db(
                conn_val,
                user_id=uid,
                modulo=modulo,
            )
        return True, totais, "Registros do Boi na Linha limpos com sucesso.", 200
    except sqlite3.Error as exc:
        return False, None, f"Erro ao limpar registros do Boi na Linha: {exc}", 500