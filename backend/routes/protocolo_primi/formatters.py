# backend/routes/protocolo_primi/formatters.py
"""Formatação de versões, municípios, colunas extras e resultados do Protocolo Primi."""

from typing import Any

from backend.routes.protocolo_primi.configs import (
    EXTRAS_POR_TABELA_PROTOCOLO_PRIMI,
    NOMES_COLUNAS_POR_TABELA_PROTOCOLO_PRIMI,
)
from backend.utils.pasta_logica_municipios.codigo_por_nome import get_municipios_dict

_PRIORIDADE_VERSAO: dict[str, int] = {
    "ATUALIZAÇÃO": 0,
    "VIGENTE": 0,
    "INICIAL": 1,
}


def definir_versao_atp_simcar(
    dados_completos: list[tuple[Any, ...]],
    colunas_completas: list[str],
) -> list[str]:
    """Define a versão (VIGENTE / ATUALIZAÇÃO / INICIAL) com base em REQUERIMEN."""
    if "REQUERIMEN" not in colunas_completas or not dados_completos:
        return []

    idx_requerimen = colunas_completas.index("REQUERIMEN")
    valores_int: list[int] = []

    for linha in dados_completos:
        valor = linha[idx_requerimen] if idx_requerimen < len(linha) else None
        if isinstance(valor, bool):
            valores_int.append(-1)
            continue
        try:
            valores_int.append(int(valor))
        except (ValueError, TypeError):
            valores_int.append(-1)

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


def traduzir_municipios_linhas(
    colunas_legiveis: list[str],
    linhas: list[tuple[Any, ...]],
    municipios_dict: dict[int, str],
) -> list[tuple[Any, ...]]:
    """Traduz códigos numéricos de município para o nome correspondente."""
    if not linhas:
        return linhas

    idx_mun: int | None = None
    for i, col in enumerate(colunas_legiveis):
        if "MUNIC" in str(col).upper():
            idx_mun = i
            break

    if idx_mun is None:
        return linhas

    linhas_traduzidas: list[tuple[Any, ...]] = []
    for linha in linhas:
        codigo_original = linha[idx_mun] if idx_mun < len(linha) else None
        codigo_int: int | None = None
        if codigo_original is not None and not isinstance(codigo_original, bool):
            try:
                if isinstance(codigo_original, (str, float)):
                    codigo_int = int(round(float(codigo_original)))
                else:
                    codigo_int = int(codigo_original)
            except (ValueError, TypeError):
                codigo_int = None

        nome_mun = (
            municipios_dict.get(codigo_int, f"Código {codigo_original} desconhecido")
            if codigo_int is not None
            else f"Código {codigo_original} desconhecido"
        )

        nova_linha = tuple(
            nome_mun if i == idx_mun else val
            for i, val in enumerate(linha)
        )
        linhas_traduzidas.append(nova_linha)

    return linhas_traduzidas


def aplicar_extras_tabela_protocolo_primi(
    tabela: str,
    colunas_legiveis: list[str],
    linhas: list[tuple[Any, ...]],
) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Insere colunas extras fixas no início da prévia."""
    extras = EXTRAS_POR_TABELA_PROTOCOLO_PRIMI.get(tabela, {})
    if not extras:
        return colunas_legiveis, linhas

    colunas_out = list(colunas_legiveis)
    linhas_out = [tuple(linha) for linha in linhas]

    for nome_campo, valor_extra in reversed(list(extras.items())):
        colunas_out.insert(0, nome_campo)
        linhas_out = [(valor_extra,) + linha for linha in linhas_out]

    return colunas_out, linhas_out


def formatar_tabela_protocolo_primi(
    *,
    tabela: str,
    nome_tabela: str,
    total: int,
    colunas_tecnicas: list[str],
    linhas_brutas: list[tuple[Any, ...]],
    municipios_dict: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Padroniza uma tabela para resposta JSON ao frontend no Protocolo Primi."""
    colunas_proc = list(colunas_tecnicas)
    linhas_proc: list[tuple[Any, ...]] = [tuple(r) for r in linhas_brutas]

    if tabela == "61010100" and linhas_proc and "REQUERIMEN" in colunas_proc:
        versoes = definir_versao_atp_simcar(linhas_proc, colunas_proc)
        idx_req = colunas_proc.index("REQUERIMEN")
        linhas_sem_req = [
            tuple(val for i, val in enumerate(linha) if i != idx_req)
            for linha in linhas_proc
        ]
        colunas_sem_req = [c for c in colunas_proc if c != "REQUERIMEN"]

        linhas_com_versao = [
            (versao,) + linha
            for versao, linha in zip(versoes, linhas_sem_req)
        ]
        linhas_com_versao.sort(
            key=lambda row: _PRIORIDADE_VERSAO.get(str(row[0]).strip().upper(), 99)
        )
        colunas_proc = ["VERSÃO"] + colunas_sem_req
        linhas_proc = linhas_com_versao

    mapa_colunas = NOMES_COLUNAS_POR_TABELA_PROTOCOLO_PRIMI.get(tabela, {})
    colunas_legiveis = [mapa_colunas.get(c, c) for c in colunas_proc]

    mapa_mun = municipios_dict if municipios_dict is not None else get_municipios_dict()
    linhas_proc = traduzir_municipios_linhas(colunas_legiveis, linhas_proc, mapa_mun)

    colunas_finais, linhas_finais = aplicar_extras_tabela_protocolo_primi(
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