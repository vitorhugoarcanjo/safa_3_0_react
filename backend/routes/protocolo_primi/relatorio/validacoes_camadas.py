# backend/routes/protocolo_primi/relatorio/validacoes_camadas.py
"""Validações de camadas espaciais/cadastrais e consolidação de status do Protocolo Primi."""

import sqlite3
from typing import Any, Callable

from backend.routes.protocolo_primi import configs as primi_configs

ROTULOS_CAMADAS: dict[str, str] = {
    "mensagem_base_cadastral": "CADASTRO AMBIENTAL RURAL",
    "mensagem_area_ha": "VALIDAÇÃO DE ÁREA",
    "mensagem_embargos": "EMBARGOS",
    "mensagem_terras_indigenas": "TERRAS INDÍGENAS",
    "mensagem_prodes": "PRODES",
    "mensagem_quilombos": "QUILOMBOS",
    "mensagem_unidade_conservacao": "UNIDADE DE CONSERVAÇÃO",
}

_STATUS_CAR_IMPEDITIVOS = {
    "CANCELADO",
    "CANCELADA",
    "INDEFERIDO",
    "INDEFERIDA",
    "SUSPENSO",
    "SUSPENSA",
}

_TABELAS_EMBARGOS: dict[str, str] = {
    "61010900": "ÁREA EMBARGADA SEMA-MT",
    "61011000": "ÁREA EMBARGADA SIGA POLÍGONO SEMA-MT",
    "61011100": "ÁREA EMBARGADA SIGA PONTO SEMA-MT",
    "10020300": "ÁREA EMBARGADA IBAMA",
}

_TABELAS_PRODES_PRIMI: dict[str, str] = {
    "10050100": "PRODES AMAZÔNIA",
    "10050300": "PRODES CERRADO",
    "10050600": "PRODES PANTANAL",
}

_PREFIXOS_UC_PROTECAO_INTEGRAL: list[str] = list(
    getattr(
        primi_configs,
        "PREFIXOS_UC_PROTECAO_INTEGRAL",
        getattr(
            primi_configs,
            "UC_PROTECAO_INTEGRAL_PREFIXOS",
            [
                "Estação Ecológica",
                "Reserva Biológica",
                "Parque Nacional",
                "Monumento Natural",
                "Refúgio da Vida Silvestre",
                "Refugio da Vida Silvestre",
            ],
        ),
    )
)

_AREA_MINIMA_PRODES_KM2 = 0.0625
_DATA_CORTE_PRODES = "2008-07-22"


def _contar_por_numeroesta(cursor: sqlite3.Cursor, tabela: str, numeroesta: str) -> int:
    cursor.execute(
        f'SELECT COUNT(*) FROM "{tabela}" WHERE "NUMEROESTA" = ?',
        (numeroesta,),
    )
    row = cursor.fetchone()
    return int(row[0] if row else 0)


def _formatar_motivos_reprovacao(motivos: list[str], maiusculo: bool = False) -> str:
    prefixo = "✖ REPROVADO - DEVIDO A:\n" if maiusculo else "✖ Reprovado - Devido a:\n"
    return prefixo + "\n".join(motivos)


def avaliar_base_cadastral(
    cursor: sqlite3.Cursor, numeroesta: str
) -> dict[str, Any]:
    cursor.execute(
        """
        SELECT "SITUACAO", "CODIGO_CAR", REQUERIMEN
        FROM "61010100"
        WHERE "NUMEROESTA" = ?
          AND REQUERIMEN IS NOT NULL
          AND REQUERIMEN != ''
        ORDER BY CAST(REQUERIMEN AS INTEGER) DESC
        LIMIT 1
        """,
        (numeroesta,),
    )
    resultado = cursor.fetchone()
    if not resultado:
        return {
            "aprovado": True,
            "pendencia": False,
            "mensagem": "Status: Informação não encontrada.",
        }

    status_raw, codigo_car, _requerimen = resultado
    status = str(status_raw or "").replace("[", "").replace("]", "").strip().upper()
    status_formatado = status.replace("_", " ")

    if codigo_car is None or (
        isinstance(codigo_car, str) and codigo_car.strip() == ""
    ):
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": "✖ REPROVADO (MOTIVO: CAR FEDERAL ESTÁ VAZIO)",
        }

    if status in _STATUS_CAR_IMPEDITIVOS:
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": f"✖ REPROVADO (MOTIVO: {status_formatado})",
        }

    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": f"✔ ATIVO (SITUAÇÃO: {status_formatado})",
    }


def avaliar_area_ha(
    cursor: sqlite3.Cursor,
    numeroesta: str,
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]],
) -> dict[str, Any]:
    res = validar_area_fn(cursor, numeroesta) or {}
    aprovado = bool(res.get("aprovado", True))
    msg = res.get("mensagem") or (
        "✔ APROVADO - Poligonal do CAR não apresenta redução superior a 10% "
        "no último ano."
    )
    return {
        "aprovado": aprovado,
        "pendencia": not aprovado,
        "mensagem": str(msg),
    }


def avaliar_embargos(cursor: sqlite3.Cursor, numeroesta: str) -> dict[str, Any]:
    motivos: list[str] = []
    for tabela, descricao in _TABELAS_EMBARGOS.items():
        total = _contar_por_numeroesta(cursor, tabela, numeroesta)
        if total > 0:
            motivos.append(f"{descricao}: {total} REGISTRO(S) ENCONTRADO(S)")

    if motivos:
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": _formatar_motivos_reprovacao(motivos),
        }

    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": (
            "✔ Aprovado: a poligonal relativa ao Cadastro Ambiental Rural consultado "
            "não intercepta nenhuma área embargada"
        ),
    }


def avaliar_terras_indigenas(cursor: sqlite3.Cursor, numeroesta: str) -> dict[str, Any]:
    total = _contar_por_numeroesta(cursor, "61011200", numeroesta)
    if total > 0:
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": _formatar_motivos_reprovacao(
                [f"TERRAS INDÍGENAS: {total} REGISTRO(S) ENCONTRADO(S)"]
            ),
        }
    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": (
            "✔ Aprovado: a poligonal relativa ao Cadastro Ambiental Rural consultado "
            "não intercepta nenhuma Terra Indígena"
        ),
    }


def avaliar_prodes(cursor: sqlite3.Cursor, numeroesta: str) -> dict[str, Any]:
    motivos: list[str] = []

    for tabela, rotulo_bioma in _TABELAS_PRODES_PRIMI.items():
        cursor.execute(
            f"""
            SELECT "area_km"
            FROM "{tabela}"
            WHERE "NUMEROESTA" = ?
              AND "area_km" >= ?
              AND "image_date" >= ?
            """,
            (numeroesta, _AREA_MINIMA_PRODES_KM2, _DATA_CORTE_PRODES),
        )
        areas = cursor.fetchall()
        for (area_km,) in areas:
            try:
                area_ha = float(area_km) * 100.0
                motivos.append(
                    f"{rotulo_bioma}: registro com área {area_ha:.2f} hectares "
                    "(≥ 6,25 hectares)"
                )
            except (TypeError, ValueError):
                motivos.append(f"{rotulo_bioma}: registro identificado na base")

    if motivos:
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": _formatar_motivos_reprovacao(motivos),
        }
    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": (
            "✔ Aprovado: a poligonal relativa ao CAR não intercepta nenhum polígono "
            "PRODES/INPE com área superior a 6,25 hectares"
        ),
    }


def avaliar_quilombos(cursor: sqlite3.Cursor, numeroesta: str) -> dict[str, Any]:
    total = _contar_por_numeroesta(cursor, "10060300", numeroesta)
    if total > 0:
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": _formatar_motivos_reprovacao(
                [f"QUILOMBO: {total} REGISTRO(S) ENCONTRADO(S)"]
            ),
        }
    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": (
            "✔ Aprovado: a poligonal relativa ao Cadastro Ambiental Rural consultado "
            "não intercepta nenhuma área classificada como Quilombo"
        ),
    }


def avaliar_unidade_conservacao(
    cursor: sqlite3.Cursor, numeroesta: str
) -> dict[str, Any]:
    condicoes_like = " OR ".join(
        ['"NOME" LIKE ?' for _ in _PREFIXOS_UC_PROTECAO_INTEGRAL]
    )
    params: list[Any] = [f"{p}%" for p in _PREFIXOS_UC_PROTECAO_INTEGRAL] + [
        numeroesta
    ]

    cursor.execute(
        f"""
        SELECT "NOME", COUNT(*)
        FROM "61011500"
        WHERE ({condicoes_like})
          AND "NUMEROESTA" = ?
        GROUP BY "NOME"
        """,
        params,
    )
    resultados = cursor.fetchall()
    if resultados:
        motivos = [
            f"UNIDADE CONSERVAÇÃO: '{nome}' - {int(qtd)} REGISTRO(S) ENCONTRADO(S)"
            for nome, qtd in resultados
        ]
        return {
            "aprovado": False,
            "pendencia": True,
            "mensagem": _formatar_motivos_reprovacao(motivos, maiusculo=True),
        }

    return {
        "aprovado": True,
        "pendencia": False,
        "mensagem": (
            "✔ Aprovado: a poligonal relativa ao Cadastro Ambiental Rural consultado "
            "não intercepta nenhuma área classificada como Unidade de Conservação "
            "de proteção integral"
        ),
    }


def avaliar_pendencias_car(
    cursor: sqlite3.Cursor,
    numeroesta: str,
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]]
    | None = None,
) -> dict[str, dict[str, Any]]:
    avaliacoes: dict[str, dict[str, Any]] = {
        "mensagem_base_cadastral": avaliar_base_cadastral(cursor, numeroesta),
    }
    if validar_area_fn is not None:
        avaliacoes["mensagem_area_ha"] = avaliar_area_ha(
            cursor, numeroesta, validar_area_fn
        )
    avaliacoes.update(
        {
            "mensagem_embargos": avaliar_embargos(cursor, numeroesta),
            "mensagem_terras_indigenas": avaliar_terras_indigenas(cursor, numeroesta),
            "mensagem_prodes": avaliar_prodes(cursor, numeroesta),
            "mensagem_quilombos": avaliar_quilombos(cursor, numeroesta),
            "mensagem_unidade_conservacao": avaliar_unidade_conservacao(
                cursor, numeroesta
            ),
        }
    )
    return avaliacoes


# --- Wrappers de compatibilidade retornando str ---


def checar_base_cadastral(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_base_cadastral(cursor, numeroesta)["mensagem"]


def checar_area_ha(
    cursor: sqlite3.Cursor,
    numeroesta: str,
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]],
) -> str:
    return avaliar_area_ha(cursor, numeroesta, validar_area_fn)["mensagem"]


def checar_embargos(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_embargos(cursor, numeroesta)["mensagem"]


def checar_terras_indigenas(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_terras_indigenas(cursor, numeroesta)["mensagem"]


def checar_prodes(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_prodes(cursor, numeroesta)["mensagem"]


def checar_quilombos(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_quilombos(cursor, numeroesta)["mensagem"]


def checar_unidade_conservacao(cursor: sqlite3.Cursor, numeroesta: str) -> str:
    return avaliar_unidade_conservacao(cursor, numeroesta)["mensagem"]


def checar_pendencias_car(
    cursor: sqlite3.Cursor,
    numeroesta: str,
    validar_area_fn: Callable[[sqlite3.Cursor, str | None], dict[str, Any]]
    | None = None,
) -> dict[str, str]:
    avaliacoes = avaliar_pendencias_car(cursor, numeroesta, validar_area_fn)
    return {chave: item["mensagem"] for chave, item in avaliacoes.items()}


def _mensagem_tem_pendencia(texto: Any) -> bool:
    if isinstance(texto, dict):
        return bool(texto.get("pendencia")) or (texto.get("aprovado") is False)
    texto_str = str(texto or "")
    return "✖" in texto_str or "reprovado" in texto_str.lower()


def listar_pendencias(mensagens: dict[str, Any]) -> list[str]:
    return [
        ROTULOS_CAMADAS.get(chave, chave)
        for chave, item in mensagens.items()
        if _mensagem_tem_pendencia(item)
    ]


def consolidar_status_geral(mensagens: dict[str, Any]) -> str:
    if listar_pendencias(mensagens):
        return "✖ FORNECEDOR AGROPECUÁRIO REPROVADO"
    return "✔ FORNECEDOR AGROPECUÁRIO APROVADO"