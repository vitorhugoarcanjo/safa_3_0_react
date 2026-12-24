# backend\routes\analise_imovel_rural\formatters.py
"""Formatação de versões, municípios, colunas extras e resultados da Análise Ambiental."""

from typing import Any

from backend.routes.analise_imovel_rural.configs import (
    EXTRAS_POR_TABELA,
    NOMES_COLUNAS_POR_TABELA,
)
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict


def definir_versao_atp_simcar(
    dados_completos: list[tuple[Any, ...]],
    colunas_completas: list[str],
) -> list[str]:
    """
    Define a versão de cada linha da ATP SIMCAR (61010100) com base em REQUERIMEN:
    - 1 registro: VIGENTE
    - Maior REQUERIMEN (primeira ocorrência): ATUALIZAÇÃO
    - Demais registros: INICIAL
    """
    if "REQUERIMEN" not in colunas_completas:
        return []

    idx_requerimen = colunas_completas.index("REQUERIMEN")
    valores_int: list[int] = []

    for linha in dados_completos:
        valor = linha[idx_requerimen] if idx_requerimen < len(linha) else None
        try:
            valor_int = int(valor)
        except (ValueError, TypeError):
            valor_int = -1
        valores_int.append(valor_int)

    if not valores_int:
        return []

    if len(valores_int) == 1:
        return ["VIGENTE"]

    maior = max(valores_int)
    versoes: list[str] = []
    flag_atualizado = False

    for val in valores_int:
        if val == maior and not flag_atualizado:
            versoes.append("ATUALIZAÇÃO")
            flag_atualizado = True
        else:
            versoes.append("INICIAL")

    return versoes


def traduzir_municipios_atp(
    colunas_tecnicas: list[str],
    linhas: list[tuple[Any, ...]],
    municipios_dict: dict[int, str],
) -> list[tuple[Any, ...]]:
    """Substitui o código numérico de MUNICIPIO_ pelo nome do município."""
    if "MUNICIPIO_" not in colunas_tecnicas or not linhas:
        return linhas

    idx_mun = colunas_tecnicas.index("MUNICIPIO_")
    linhas_traduzidas: list[tuple[Any, ...]] = []

    for linha in linhas:
        codigo = linha[idx_mun] if idx_mun < len(linha) else None
        try:
            codigo_int = int(round(float(codigo)))
            nome_mun = municipios_dict.get(codigo_int, f"Código {codigo} desconhecido")
        except (TypeError, ValueError):
            nome_mun = f"Código {codigo} desconhecido"

        nova_linha = tuple(
            nome_mun if i == idx_mun else val
            for i, val in enumerate(linha)
        )
        linhas_traduzidas.append(nova_linha)

    return linhas_traduzidas


def aplicar_extras_tabela(
    tabela: str,
    colunas_legiveis: list[str],
    linhas: list[tuple[Any, ...]],
) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Insere colunas extras fixas (ex.: VERSÃO / FONTE) no início da prévia."""
    extras = EXTRAS_POR_TABELA.get(tabela, {})
    if not extras:
        return colunas_legiveis, linhas

    colunas_out = list(colunas_legiveis)
    linhas_out = [tuple(linha) for linha in linhas]

    for nome_campo, valor_extra in extras.items():
        colunas_out.insert(0, nome_campo)
        linhas_out = [(valor_extra,) + linha for linha in linhas_out]

    return colunas_out, linhas_out


def formatar_tabela_resultado(
    tabela: str,
    nome_tabela: str,
    total: int,
    colunas_tecnicas: list[str],
    linhas_brutas: list[tuple[Any, ...]],
    municipios_dict: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Padroniza uma tabela para resposta JSON ao frontend."""
    colunas_proc = list(colunas_tecnicas)
    linhas_proc: list[tuple[Any, ...]] = [tuple(r) for r in linhas_brutas]

    if tabela == "61010100" and linhas_proc:
        versoes = definir_versao_atp_simcar(linhas_proc, colunas_proc)
        if versoes and len(versoes) == len(linhas_proc):
            linhas_proc = [
                (versao,) + linha
                for versao, linha in zip(versoes, linhas_proc)
            ]
            colunas_proc.insert(0, "VERSÃO")

    if tabela == "61010100" and linhas_proc:
        mapa_mun = municipios_dict if municipios_dict is not None else get_municipios_dict()
        linhas_proc = traduzir_municipios_atp(colunas_proc, linhas_proc, mapa_mun)

    mapa_colunas = NOMES_COLUNAS_POR_TABELA.get(tabela, {})
    colunas_legiveis = [mapa_colunas.get(c, c) for c in colunas_proc]

    colunas_finais, linhas_finais = aplicar_extras_tabela(
        tabela=tabela,
        colunas_legiveis=colunas_legiveis,
        linhas=linhas_proc,
    )

    return {
        "codigo": tabela,
        "tabela": nome_tabela,
        "total": total,
        "colunas": colunas_finais,
        "preview": [list(linha) for linha in linhas_finais],
    }