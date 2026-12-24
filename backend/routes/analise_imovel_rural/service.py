# backend\routes\analise_imovel_rural\service.py
"""Regras de negócio e orquestração da consulta de Análise Ambiental de Imóvel Rural."""

import sqlite3
from typing import Any

from backend.routes.analise_imovel_rural.configs import (
    COLUNAS_PREVIEW,
    CONJUNTOS_TABELAS,
    DESCRICOES_CONJUNTOS,
)
from backend.routes.analise_imovel_rural.formatters import formatar_tabela_resultado
from backend.routes.analise_imovel_rural.queries import (
    buscar_preview,
    buscar_preview_atp_ordenado,
    buscar_preview_dla_sem_duplicidade,
    contar_registros,
    contar_registros_dla,
    montar_where,
    obter_nome_tabela,
    verificar_correspondencia_car,
)
from backend.routes.analise_imovel_rural.validators import validar_parametros_consulta
from backend.utils.database.db_gpkg import get_gpkg_connection
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict


def _processar_tabela(
    cursor: sqlite3.Cursor,
    tabela: str,
    where_sql: str,
    params: list[str],
    municipios_dict: dict[int, str],
) -> dict[str, Any]:
    """Executa contagem e prévia de uma tabela específica com tratamento de erro SQLite."""
    colunas_base = COLUNAS_PREVIEW.get(tabela, [])
    nome_tabela = obter_nome_tabela(tabela)

    if not colunas_base:
        return {
            "codigo": tabela,
            "tabela": nome_tabela,
            "total": 0,
            "colunas": [],
            "preview": [],
        }

    try:
        if tabela == "61010500":
            total = contar_registros_dla(cursor, tabela, where_sql, params)
            linhas = buscar_preview_dla_sem_duplicidade(
                cursor, tabela, colunas_base, where_sql, params
            )
            colunas_tecnicas = list(colunas_base)
        elif tabela == "61010100":
            total = contar_registros(cursor, tabela, where_sql, params)
            colunas_consulta = list(colunas_base)
            if "REQUERIMEN" not in colunas_consulta:
                colunas_consulta.append("REQUERIMEN")
            dados_completos = buscar_preview_atp_ordenado(
                cursor, tabela, colunas_consulta, where_sql, params
            )
            linhas = [row[:-1] for row in dados_completos]
            colunas_tecnicas = list(colunas_base)
        else:
            total = contar_registros(cursor, tabela, where_sql, params)
            linhas = buscar_preview(cursor, tabela, colunas_base, where_sql, params)
            colunas_tecnicas = list(colunas_base)

        return formatar_tabela_resultado(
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


def consultar_analise_imovel_rural(
    car_estadual: str | None,
    car_federal: str | None,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """
    Valida filtros, consulta a base .gpkg por conjunto e retorna:
    (sucesso, payload, mensagem_erro, status_http).
    """
    valido, dados_validados, erro_validacao = validar_parametros_consulta(
        car_estadual=car_estadual,
        car_federal=car_federal,
    )
    if not valido or not dados_validados:
        return False, None, erro_validacao or "Parâmetros inválidos.", 400

    car_norm = dados_validados["car_estadual"]
    codigo_car_norm = dados_validados["car_federal"]

    where_sql, params = montar_where(car_estadual=car_norm, car_federal=codigo_car_norm)
    if not where_sql:
        return False, None, "Filtro de consulta inválido.", 400

    try:
        with get_gpkg_connection() as conexao:
            cursor = conexao.cursor()
            try:
                if car_norm and codigo_car_norm:
                    if not verificar_correspondencia_car(cursor, car_norm, codigo_car_norm):
                        return (
                            False,
                            None,
                            "O CAR Estadual e o CAR Federal não são compatíveis ao mesmo imóvel.",
                            400,
                        )

                municipios_dict = get_municipios_dict()
                conjuntos_payload: list[dict[str, Any]] = []
                total_geral_registros = 0

                for nome_conjunto, tabelas in CONJUNTOS_TABELAS.items():
                    tabelas_resultado: list[dict[str, Any]] = []
                    total_conjunto = 0

                    for tabela in tabelas:
                        item_tabela = _processar_tabela(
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
                            "descricao": DESCRICOES_CONJUNTOS.get(nome_conjunto, ""),
                            "total_registros": total_conjunto,
                            "possui_dados": total_conjunto > 0,
                            "tabelas": tabelas_resultado,
                        }
                    )
            finally:
                cursor.close()

        payload = {
            "car_estadual": car_norm,
            "car_federal": codigo_car_norm,
            "total_registros": total_geral_registros,
            "conjuntos": conjuntos_payload,
        }
        return True, payload, None, 200

    except FileNotFoundError as exc:
        return False, None, str(exc), 500
    except RuntimeError as exc:
        return False, None, str(exc), 503
    except sqlite3.Error as exc:
        return False, None, f"Erro ao acessar a base de dados do imóvel rural: {exc}", 500
    except ValueError as exc:
        return False, None, str(exc), 400