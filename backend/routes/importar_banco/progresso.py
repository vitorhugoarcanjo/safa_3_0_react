# backend/routes/importar_banco/progresso.py
"""Estado em memória do progresso de importação, lido por outra requisição."""

from __future__ import annotations

import sqlite3
import threading
import time
from collections.abc import Callable

ReportarProgresso = Callable[..., None]

_TTL_SEGUNDOS = 2 * 60 * 60
_lock = threading.Lock()
_estados: dict[str, dict] = {}
_cancelados: set[str] = set()
_conexoes: dict[str, sqlite3.Connection] = {}
_chave_thread = threading.local()


class ImportacaoCancelada(RuntimeError):
    """Interrompe a importação a pedido do usuário, sem trocar a base ativa."""


def definir_chave_ativa(chave: str | None) -> None:
    _chave_thread.valor = chave


def chave_ativa() -> str | None:
    return getattr(_chave_thread, "valor", None)


def registrar_conexao_ativa(conexao: sqlite3.Connection) -> None:
    chave = chave_ativa()
    if not chave:
        return
    with _lock:
        _conexoes[chave] = conexao


def liberar_conexao_ativa() -> None:
    chave = chave_ativa()
    if not chave:
        return
    with _lock:
        _conexoes.pop(chave, None)


def cancelamento_solicitado(chave: str | None = None) -> bool:
    alvo = chave or chave_ativa()
    if not alvo:
        return False
    with _lock:
        return alvo in _cancelados


def exigir_continuidade() -> None:
    if cancelamento_solicitado():
        raise ImportacaoCancelada(
            "Importação cancelada. A base em produção não foi alterada."
        )


def solicitar_cancelamento(chave: str) -> None:
    with _lock:
        _cancelados.add(chave)
        conexao = _conexoes.get(chave)
    if conexao is not None:
        try:
            conexao.interrupt()
        except sqlite3.Error:
            pass


def limpar_cancelamento(chave: str | None) -> None:
    if not chave:
        return
    with _lock:
        _cancelados.discard(chave)
        _conexoes.pop(chave, None)

_ETAPAS_INSPECAO = (
    ("envio", "Envio do arquivo"),
    ("gravacao", "Gravação no servidor"),
    ("preparacao", "Preparação do GeoPackage"),
    ("schema", "Conferência do schema"),
)
_ETAPAS_ATIVACAO = (
    ("indices", "Índices de consulta"),
    ("municipios", "Municípios"),
    ("encoding", "Acentuação"),
    ("backup", "Backup da base atual"),
    ("ativacao", "Troca do arquivo"),
    ("controle", "Data da base"),
)
_ETAPAS_ATIVACAO_IDS = {item[0] for item in _ETAPAS_ATIVACAO}


def _limpar_expirados(agora: float) -> None:
    vencidos = [
        chave
        for chave, estado in _estados.items()
        if agora - float(estado.get("atualizado_em") or 0) > _TTL_SEGUNDOS
    ]
    for chave in vencidos:
        _estados.pop(chave, None)


def _montar_etapas(etapa_atual: str) -> list[dict[str, str]]:
    catalogo = (
        _ETAPAS_ATIVACAO if etapa_atual in _ETAPAS_ATIVACAO_IDS else _ETAPAS_INSPECAO
    )
    ids = [item[0] for item in catalogo]
    try:
        indice_atual = ids.index(etapa_atual)
    except ValueError:
        indice_atual = -1

    etapas: list[dict[str, str]] = []
    for indice, (etapa_id, rotulo) in enumerate(catalogo):
        if etapa_atual == "concluido" or (indice_atual >= 0 and indice < indice_atual):
            status = "feito"
        elif indice == indice_atual:
            status = "atual"
        else:
            status = "pendente"
        etapas.append({"id": etapa_id, "rotulo": rotulo, "status": status})
    return etapas


def avancar_faixa(
    reportar: ReportarProgresso | None,
    etapa: str,
    titulo: str,
    inicio: float,
    fim: float,
    fracao: float,
    detalhe: str = "",
    atual: int | None = None,
    total: int | None = None,
    unidade: str = "",
    contexto: dict | None = None,
    itens: list[dict] | None = None,
) -> None:
    if reportar is None:
        return
    limitado = max(0.0, min(1.0, fracao))
    reportar(
        etapa,
        titulo,
        inicio + (fim - inicio) * limitado,
        detalhe,
        atual=atual,
        total=total,
        unidade=unidade,
        contexto=contexto,
        itens=itens,
    )


def reportar_progresso(
    chave: str | None,
    etapa: str,
    titulo: str,
    percentual: float,
    detalhe: str = "",
    atual: int | None = None,
    total: int | None = None,
    unidade: str = "",
    contexto: dict | None = None,
    itens: list[dict] | None = None,
) -> None:
    """Publica a etapa atual. Percentual fica abaixo de 100 até a conclusão."""
    if not chave:
        return
    agora = time.time()
    valor = max(0.0, min(99.0, float(percentual)))
    with _lock:
        _limpar_expirados(agora)
        anterior = _estados.get(chave) or {}
        if anterior.get("concluido"):
            return
        # Não volta a barra se duas etapas publicarem fora de ordem.
        valor = max(valor, float(anterior.get("percentual") or 0))
        iniciado_em = float(anterior.get("iniciado_em") or agora)
        etapa_desde = (
            float(anterior.get("etapa_desde") or agora)
            if anterior.get("etapa") == etapa
            else agora
        )
        eventos = list(anterior.get("eventos") or [])
        if detalhe:
            hora = time.strftime("%H:%M:%S", time.localtime(agora))
            texto_atual = detalhe.replace(" concluído", "").strip()
            texto_anterior = (
                str(eventos[-1].get("texto") or "").replace(" concluído", "").strip()
                if eventos
                else ""
            )
            if eventos and texto_anterior == texto_atual:
                eventos[-1] = {"hora": hora, "texto": detalhe}
            elif not eventos or eventos[-1].get("texto") != detalhe:
                eventos.append({"hora": hora, "texto": detalhe})
            eventos = eventos[-16:]
        _estados[chave] = {
            "etapa": etapa,
            "titulo": titulo,
            "detalhe": detalhe,
            "percentual": round(valor, 1),
            "concluido": False,
            "erro": None,
            "atual": (
                atual
                if atual is not None
                else (
                    anterior.get("atual") if anterior.get("etapa") == etapa else None
                )
            ),
            "total": (
                total
                if total is not None
                else (
                    anterior.get("total") if anterior.get("etapa") == etapa else None
                )
            ),
            "unidade": unidade
            or (anterior.get("unidade") or "" if anterior.get("etapa") == etapa else ""),
            "contexto": (
                contexto
                if contexto is not None
                else (
                    anterior.get("contexto")
                    if anterior.get("etapa") == etapa
                    else None
                )
            ),
            "itens": (
                itens
                if itens is not None
                else (
                    anterior.get("itens") or []
                    if anterior.get("etapa") == etapa
                    else []
                )
            ),
            "eventos": eventos,
            "etapas": _montar_etapas(etapa),
            "iniciado_em": iniciado_em,
            "etapa_desde": etapa_desde,
            "atualizado_em": agora,
        }


def concluir_progresso(chave: str | None, titulo: str, detalhe: str = "") -> None:
    if not chave:
        return
    agora = time.time()
    with _lock:
        anterior = _estados.get(chave) or {}
        etapas = _montar_etapas(str(anterior.get("etapa") or "controle"))
        for item in etapas:
            item["status"] = "feito"
        _estados[chave] = {
            "etapa": "concluido",
            "titulo": titulo,
            "detalhe": detalhe,
            "percentual": 100.0,
            "concluido": True,
            "erro": None,
            "atual": anterior.get("atual"),
            "total": anterior.get("total"),
            "unidade": anterior.get("unidade") or "",
            "contexto": anterior.get("contexto"),
            "itens": anterior.get("itens") or [],
            "eventos": list(anterior.get("eventos") or []),
            "etapas": etapas,
            "iniciado_em": float(anterior.get("iniciado_em") or agora),
            "etapa_desde": agora,
            "atualizado_em": agora,
        }


def falhar_progresso(chave: str | None, mensagem: str) -> None:
    if not chave:
        return
    agora = time.time()
    with _lock:
        anterior = _estados.get(chave) or {}
        _estados[chave] = {
            "etapa": "erro",
            "titulo": "A importação não foi concluída",
            "detalhe": mensagem,
            "percentual": float(anterior.get("percentual") or 0),
            "concluido": True,
            "erro": mensagem,
            "atual": anterior.get("atual"),
            "total": anterior.get("total"),
            "unidade": anterior.get("unidade") or "",
            "contexto": anterior.get("contexto"),
            "itens": anterior.get("itens") or [],
            "eventos": list(anterior.get("eventos") or []),
            "etapas": anterior.get("etapas") or [],
            "iniciado_em": float(anterior.get("iniciado_em") or agora),
            "etapa_desde": float(anterior.get("etapa_desde") or agora),
            "atualizado_em": agora,
        }


def obter_progresso(chave: str) -> dict:
    agora = time.time()
    with _lock:
        _limpar_expirados(agora)
        estado = _estados.get(chave)
        if estado is None:
            return {
                "etapa": "aguardando",
                "titulo": "Aguardando o servidor",
                "detalhe": "O arquivo ainda está a caminho.",
                "percentual": 0.0,
                "concluido": False,
                "erro": None,
                "atual": None,
                "total": None,
                "unidade": "",
                "contexto": None,
                "itens": [],
                "eventos": [],
                "etapas": _montar_etapas("envio"),
                "decorrido_seg": 0,
                "etapa_seg": 0,
                "atualizado_ha_seg": 0,
            }
        return {
            "etapa": estado["etapa"],
            "titulo": estado["titulo"],
            "detalhe": estado["detalhe"],
            "percentual": estado["percentual"],
            "concluido": estado["concluido"],
            "erro": estado["erro"],
            "atual": estado.get("atual"),
            "total": estado.get("total"),
            "unidade": estado.get("unidade") or "",
            "contexto": estado.get("contexto"),
            "itens": estado.get("itens") or [],
            "eventos": estado.get("eventos") or [],
            "etapas": estado.get("etapas") or _montar_etapas(str(estado["etapa"])),
            "decorrido_seg": max(0, int(agora - float(estado.get("iniciado_em") or agora))),
            "etapa_seg": max(0, int(agora - float(estado.get("etapa_desde") or agora))),
            "atualizado_ha_seg": max(
                0, int(agora - float(estado.get("atualizado_em") or agora))
            ),
        }
