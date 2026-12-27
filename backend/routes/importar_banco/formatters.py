# backend/routes/importar_banco/formatters.py
"""Formatação de respostas JSON para o módulo Importar Banco de Dados."""

import json
import sqlite3
from datetime import datetime
from typing import Any


def formatar_data_br(data_iso: str | None) -> str:
    """Converte YYYY-MM-DD (ou timestamp ISO) para DD/MM/YYYY."""
    bruto = (data_iso or "").strip()
    if not bruto:
        return "—"
    parte_data = bruto[:10]
    try:
        dt = datetime.strptime(parte_data, "%Y-%m-%d")
        return dt.strftime("%d/%m/%Y")
    except ValueError:
        return bruto


def formatar_data_hora_br(timestamp_str: str | None) -> str:
    """Converte YYYY-MM-DD HH:MM:SS para DD/MM/YYYY HH:MM."""
    bruto = (timestamp_str or "").strip()
    if not bruto:
        return "—"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(bruto[:19], fmt)
            return dt.strftime("%d/%m/%Y %H:%M")
        except ValueError:
            continue
    return formatar_data_br(bruto)


def formatar_tamanho_arquivo(tamanho_bytes: int) -> str:
    """Formata bytes em B, KB, MB ou GB."""
    valor = float(max(0, int(tamanho_bytes or 0)))
    unidades = ("B", "KB", "MB", "GB", "TB")
    idx = 0
    while valor >= 1024.0 and idx < len(unidades) - 1:
        valor /= 1024.0
        idx += 1
    if idx == 0:
        return f"{int(valor)} {unidades[idx]}"
    return f"{valor:.2f} {unidades[idx]}"


def parsear_resumo_json(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw or not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def formatar_registro_controle(row: sqlite3.Row) -> dict[str, Any]:
    """Serializa uma linha de controle_base_gpkg para o frontend."""
    dados = dict(row)
    tamanho = int(dados.get("tamanho_bytes") or 0)
    data_iso = str(dados.get("data_referencia_base") or "")

    return {
        "id": int(dados["id"]),
        "arquivo_nome": str(dados.get("arquivo_nome") or ""),
        "arquivo_original": str(dados.get("arquivo_original") or ""),
        "caminho_arquivo": str(dados.get("caminho_arquivo") or ""),
        "tamanho_bytes": tamanho,
        "tamanho_formatado": formatar_tamanho_arquivo(tamanho),
        "origem": str(dados.get("origem") or "manual"),
        "status": str(dados.get("status") or "HISTORICO"),
        "ativo": bool(dados.get("ativo")),
        "data_referencia_iso": data_iso[:10],
        "data_referencia_br": formatar_data_br(data_iso),
        "total_tabelas": int(dados.get("total_tabelas") or 0),
        "total_avisos": int(dados.get("total_avisos") or 0),
        "resumo": parsear_resumo_json(dados.get("resumo_json")),
        "observacao": dados.get("observacao") or "",
        "usuario_id": dados.get("usuario_id"),
        "usuario_nome": dados.get("usuario_nome") or "Sistema",
        "criado_em": formatar_data_hora_br(dados.get("criado_em")),
        "atualizado_em": formatar_data_hora_br(dados.get("atualizado_em")),
    }