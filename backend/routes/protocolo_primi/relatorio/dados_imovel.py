# backend/routes/protocolo_primi/relatorio/dados_imovel.py
"""Montagem dos dados do imóvel e validações consolidadas para o relatório do Protocolo Primi."""

import sqlite3
from typing import Any, Callable

from backend.routes.protocolo_primi.queries import (
    MODULO_PROTOCOLO_PRIMI,
    buscar_casos_trabalho_escravo_db,
    listar_distancias_relatorio_db,
    listar_pesquisas_trabalho_escravo_usuario_db,
)
from backend.routes.protocolo_primi.relatorio.validacoes_camadas import (
    avaliar_pendencias_car,
    consolidar_status_geral,
    listar_pendencias,
)
from backend.utils.database.db_gpkg import get_gpkg_connection
from backend.utils.database.db_validacion import get_db_connection


def _para_float_seguro(valor: Any, padrao: float = 0.0) -> float:
    try:
        if valor is None or isinstance(valor, bool):
            return padrao
        numero = float(valor)
        return numero if numero == numero else padrao
    except (TypeError, ValueError):
        return padrao


def buscar_dados_imovel_relatorio(
    *,
    numeroesta: str,
    car_federal_informado: str,
    user_id: Any,
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]],
    validar_distancia_fn: Callable[
        [str, str], tuple[dict[str, Any] | None, str | None]
    ],
    validar_trabalho_escravo_fn: Callable[[str], tuple[bool | None, str]],
    formatar_cpf_fn: Callable[[str], str],
    formatar_cnpj_fn: Callable[[str], str],
    cnpjcpf_informado: str = "",
) -> dict[str, Any] | None:
    with get_gpkg_connection() as conn_gpkg:
        conn_gpkg.row_factory = sqlite3.Row
        cur_gpkg = conn_gpkg.cursor()

        cur_gpkg.execute(
            'SELECT * FROM "61010100" WHERE "NUMEROESTA" = ?', (numeroesta,)
        )
        row_imovel = cur_gpkg.fetchone()
        if not row_imovel:
            return None

        dados: dict[str, Any] = dict(row_imovel)
        if car_federal_informado and not dados.get("CODIGO_CAR"):
            dados["CODIGO_CAR"] = car_federal_informado

        cur_gpkg.execute(
            'SELECT * FROM "61019900" WHERE "NUMEROESTA" = ?', (numeroesta,)
        )
        row_coord = cur_gpkg.fetchone()
        if row_coord:
            for chave, valor in dict(row_coord).items():
                dados[f"coordenada_{chave}"] = valor

        avaliacoes_camadas = avaliar_pendencias_car(
            cur_gpkg, numeroesta, validar_area_fn
        )
        mensagens: dict[str, str] = {
            chave: item["mensagem"] for chave, item in avaliacoes_camadas.items()
        }
        pendencias_camadas = listar_pendencias(avaliacoes_camadas)

    calculos_relatorio: list[tuple[Any, ...]] = []
    resultados_distancia: list[str] = []
    reprova_distancia = False

    todos_cnpjs: list[str] = []
    trabalho_escravo: list[tuple[Any, ...]] = []
    lista_validacoes_te: list[dict[str, Any]] = []
    reprova_te = False

    if user_id is not None:
        with get_db_connection() as conn_val:
            distancias_salvas = listar_distancias_relatorio_db(
                conn_val,
                user_id=user_id,
                modulo=MODULO_PROTOCOLO_PRIMI,
            )

            for origem, destino, distancia in distancias_salvas:
                res_dist, erro_dist = validar_distancia_fn(str(origem), str(destino))
                dist_num = _para_float_seguro(distancia)
                if erro_dist:
                    reprova_distancia = True
                    status_txt = f"Erro: {erro_dist}"
                    aprovado_dist = False
                    resultados_distancia.append(f"ERRO: {erro_dist}")
                elif res_dist:
                    aprovado_dist = bool(res_dist.get("aprovado"))
                    dist_num = _para_float_seguro(
                        res_dist.get("distancia_km", dist_num), dist_num
                    )
                    status_txt = str(res_dist.get("status") or "")
                    if not aprovado_dist:
                        reprova_distancia = True
                        resultados_distancia.append(f"REPROVADO: {status_txt}")
                    else:
                        resultados_distancia.append(f"APROVADO: {status_txt}")
                else:
                    status_txt = ""
                    aprovado_dist = False

                calculos_relatorio.append(
                    (origem, destino, dist_num, status_txt, aprovado_dist)
                )

            todos_cnpjs = listar_pesquisas_trabalho_escravo_usuario_db(
                conn_val,
                user_id=user_id,
                modulo=MODULO_PROTOCOLO_PRIMI,
            )
            doc_info_limpo = "".join(
                ch for ch in (cnpjcpf_informado or "") if ch.isdigit()
            )
            if doc_info_limpo and doc_info_limpo not in todos_cnpjs:
                todos_cnpjs.insert(0, doc_info_limpo)

            casos_vistos: set[tuple[Any, ...]] = set()
            for doc in todos_cnpjs:
                doc_limpo = "".join(ch for ch in str(doc) if ch.isdigit())
                aprovado, msg = validar_trabalho_escravo_fn(doc_limpo or str(doc))
                doc_fmt = (
                    formatar_cpf_fn(doc_limpo)
                    if len(doc_limpo) == 11
                    else formatar_cnpj_fn(doc_limpo)
                    if len(doc_limpo) == 14
                    else str(doc)
                )
                lista_validacoes_te.append(
                    {"cnpj": doc_fmt, "mensagem": msg, "aprovado": aprovado}
                )
                if aprovado is False:
                    reprova_te = True

                for caso in buscar_casos_trabalho_escravo_db(
                    conn_val,
                    user_id=user_id,
                    cnpjcpf_limpo=doc_limpo,
                    modulo=MODULO_PROTOCOLO_PRIMI,
                ):
                    if caso not in casos_vistos:
                        casos_vistos.add(caso)
                        trabalho_escravo.append(caso)
                        if len(trabalho_escravo) >= 10:
                            break

    if not calculos_relatorio:
        mensagens["mensagem_distancia"] = (
            "Sem cálculos de distância registrados para o relatório."
        )
    elif reprova_distancia:
        mensagens["mensagem_distancia"] = "✖ REPROVADO na validação de distância"
    else:
        mensagens["mensagem_distancia"] = "✔ APROVADO na validação de distância"

    if resultados_distancia:
        mensagens["detalhes_distancia"] = " | ".join(resultados_distancia)

    if reprova_te:
        mensagens["mensagem_restricao_te"] = (
            "✖ REPROVADO - Restrição por trabalho escravo"
        )

    dados.update(mensagens)
    if pendencias_camadas or reprova_distancia or reprova_te:
        dados["status_geral"] = "✖ FORNECEDOR AGROPECUÁRIO REPROVADO"
    else:
        dados["status_geral"] = consolidar_status_geral(mensagens)

    dados["calculos_relatorio"] = calculos_relatorio
    dados["todos_cnpjs"] = todos_cnpjs
    dados["trabalho_escravo"] = trabalho_escravo
    dados["lista_validacoes_trabalho_escravo"] = lista_validacoes_te
    return dados