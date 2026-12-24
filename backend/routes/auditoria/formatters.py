# backend/routes/auditoria/formatters.py
"""Formatação dos registros retornados pela tela geral de Auditoria."""

from datetime import datetime
import json
import re
from typing import Any

NOMES_MODULOS: dict[str, str] = {
    "trabalho_escravo": "Trabalho Escravo",
    "protocolo_primi": "Protocolo PRIMI",
    "boi_na_linha": "Programa Boi na Linha",
    "analise_imovel_rural": "Análise Ambiental de Imóvel Rural",
    "gestao_car_automatico": "Gestão CAR Automático",
    "config_usuarios": "Configurações · Usuários",
}


def formatar_data_hora_auditoria(valor: Any) -> str:
    """Converte timestamps ISO/SQLite para DD/MM/YYYY HH:MM:SS quando possível."""
    texto = str(valor or "").strip()
    if not texto:
        return "-"

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S"):
        try:
            dt = datetime.strptime(texto[:19], fmt)
            return dt.strftime("%d/%m/%Y %H:%M:%S")
        except ValueError:
            continue

    return texto


def _formatar_documento_item(item: str) -> str:
    """Formata um CPF (11) ou CNPJ (14) isolado se for numérico."""
    limpo = item.strip()
    digitos = re.sub(r"\D", "", limpo)
    if len(digitos) == 11 and digitos == limpo.replace(".", "").replace("-", "").strip():
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    if len(digitos) == 14 and digitos == limpo.replace(".", "").replace("-", "").replace("/", "").strip():
        return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"
    return limpo


def separar_itens_lista(valor: Any, *, formatar_doc: bool = False) -> list[str]:
    """Separa valores múltiplos por vírgula ou ponto e vírgula preservando a ordem."""
    texto = str(valor or "").strip()
    if not texto or texto == "-":
        return []

    partes = [parte.strip() for parte in re.split(r"[,;]+", texto) if parte.strip()]
    if formatar_doc:
        return [_formatar_documento_item(p) for p in partes]
    return partes


def formatar_modulo_auditoria(modulo: Any) -> str:
    """Retorna nome amigável do módulo ou '-' quando vazio."""
    chave = str(modulo or "").strip().lower()
    if not chave or chave == "-":
        return "-"
    return NOMES_MODULOS.get(chave, str(modulo).strip())


def _parsear_detalhes(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    texto = str(raw or "").strip()
    if not texto:
        return {}
    try:
        parsed = json.loads(texto)
        return parsed if isinstance(parsed, dict) else {"valor": parsed}
    except (ValueError, TypeError):
        return {"raw": texto}


def formatar_registro_auditoria(linha: dict[str, Any]) -> dict[str, Any]:
    """Padroniza e formata um registro de auditoria para consumo da tela."""
    user_id = linha.get("user_id")
    nome = str(linha.get("usuario_nome") or "").strip() or f"Usuário #{user_id}"
    modulo_raw = str(linha.get("modulo") or "").strip()
    acao_raw = str(linha.get("acao") or "").strip()
    status_raw = str(linha.get("status_geral") or "").strip()
    detalhes = _parsear_detalhes(linha.get("detalhes_json"))

    cnpjcpf_raw = str(detalhes.get("cnpjcpf") or linha.get("cnpjcpf") or "").strip()
    car_estadual_raw = str(detalhes.get("car_estadual") or linha.get("car_estadual") or "").strip()
    car_federal_raw = str(detalhes.get("car_federal") or linha.get("car_federal") or "").strip()
    fazenda_destino_raw = str(detalhes.get("fazenda_destino") or linha.get("fazenda_destino") or "").strip()

    cnpjcpf_itens = separar_itens_lista(cnpjcpf_raw, formatar_doc=True)
    car_estadual_itens = separar_itens_lista(car_estadual_raw)
    car_federal_itens = separar_itens_lista(car_federal_raw)
    fazenda_destino_itens = separar_itens_lista(fazenda_destino_raw)

    return {
        "id": linha.get("id"),
        "user_id": user_id,
        "login_id": str(linha.get("login_id") or "").strip(),
        "usuario_nome": nome,
        "usuario_tipo": str(linha.get("usuario_tipo") or "").strip().lower(),
        "modulo": modulo_raw,
        "modulo_formatado": formatar_modulo_auditoria(modulo_raw),
        "acao": acao_raw or "-",
        "detalhes": detalhes,
        "detalhes_json": linha.get("detalhes_json"),
        "cnpjcpf": ", ".join(cnpjcpf_itens) if cnpjcpf_itens else (cnpjcpf_raw or "-"),
        "cnpjcpf_itens": cnpjcpf_itens,
        "car_estadual": ", ".join(car_estadual_itens) if car_estadual_itens else (car_estadual_raw or "-"),
        "car_estadual_itens": car_estadual_itens,
        "car_federal": ", ".join(car_federal_itens) if car_federal_itens else (car_federal_raw or "-"),
        "car_federal_itens": car_federal_itens,
        "fazenda_destino": ", ".join(fazenda_destino_itens) if fazenda_destino_itens else (fazenda_destino_raw or "-"),
        "fazenda_destino_itens": fazenda_destino_itens,
        "qtd_calculos_distancia": int(detalhes.get("qtd_calculos_distancia") or linha.get("qtd_calculos_distancia") or 0),
        "qtd_trabalho_escravo": int(detalhes.get("qtd_trabalho_escravo") or linha.get("qtd_trabalho_escravo") or 0),
        "status_geral": status_raw or "-",
        "timestamp": formatar_data_hora_auditoria(linha.get("timestamp")),
        "ip_address": str(linha.get("ip_address") or "").strip(),
    }