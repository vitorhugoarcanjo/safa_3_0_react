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
    "car_automatico": "Gestão CAR Automático",
    "config_usuarios": "Configurações · Usuários",
}

MODULOS_EQUIVALENTES: dict[str, tuple[str, ...]] = {
    "car_automatico": ("car_automatico", "gestao_car_automatico"),
    "gestao_car_automatico": ("car_automatico", "gestao_car_automatico"),
}

ACOES_CONSULTA: tuple[str, ...] = (
    "CONSULTA_TRABALHO_ESCRAVO",
    "CONSULTA_PROTOCOLO_PRIMI",
    "CONSULTA_BOI_NA_LINHA",
    "CONSULTA_ANALISE_IMOVEL_RURAL",
)

MODULOS_CONSULTA: tuple[str, ...] = (
    "trabalho_escravo",
    "protocolo_primi",
    "boi_na_linha",
    "analise_imovel_rural",
)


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
    """Separa valores múltiplos (lista, vírgula ou ponto e vírgula) preservando a ordem."""
    if isinstance(valor, (list, tuple, set)):
        itens: list[str] = []
        vistos: set[str] = set()
        for item in valor:
            for parte in separar_itens_lista(item, formatar_doc=formatar_doc):
                chave = parte.lower()
                if chave in vistos:
                    continue
                vistos.add(chave)
                itens.append(parte)
        return itens

    texto = str(valor or "").strip()
    if not texto or texto == "-":
        return []

    partes = [parte.strip() for parte in re.split(r"[,;]+", texto) if parte.strip()]
    if formatar_doc:
        return [_formatar_documento_item(p) for p in partes]
    return partes


def resolver_modulos_filtro(filtro_modulo: str | None) -> tuple[str, ...]:
    """Aceita o nome gravado pelo módulo e o alias usado na tela."""
    chave = str(filtro_modulo or "").strip()
    if not chave:
        return ()
    return MODULOS_EQUIVALENTES.get(chave, (chave,))


def _primeiro_preenchido(*valores: Any) -> Any:
    """Retorna o primeiro valor útil, aceitando texto ou lista."""
    for valor in valores:
        if valor is None:
            continue
        if isinstance(valor, (list, tuple, set)):
            if any(str(item).strip() for item in valor if item is not None and str(item).strip() != "-"):
                return valor
            continue
        texto = str(valor).strip()
        if texto and texto != "-":
            return valor
    return ""


def _primeiro_inteiro(*valores: Any) -> int:
    """Converte o primeiro número válido; ausência vira 0."""
    for valor in valores:
        if valor is None or valor == "":
            continue
        try:
            return int(valor)
        except (TypeError, ValueError):
            continue
    return 0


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

    cnpjcpf_origem = _primeiro_preenchido(
        detalhes.get("cnpjcpf"),
        detalhes.get("cnpjcpfs"),
        linha.get("cnpjcpf"),
    )
    car_estadual_origem = _primeiro_preenchido(
        detalhes.get("car_estadual"),
        linha.get("car_estadual"),
    )
    car_federal_origem = _primeiro_preenchido(
        detalhes.get("car_federal"),
        linha.get("car_federal"),
    )
    fazenda_destino_origem = _primeiro_preenchido(
        detalhes.get("fazenda_destino"),
        detalhes.get("fazendas_destino"),
        detalhes.get("destinos_calculados"),
        linha.get("fazenda_destino"),
    )

    cnpjcpf_itens = separar_itens_lista(cnpjcpf_origem, formatar_doc=True)
    car_estadual_itens = separar_itens_lista(car_estadual_origem)
    car_federal_itens = separar_itens_lista(car_federal_origem)
    fazenda_destino_itens = separar_itens_lista(fazenda_destino_origem)

    cnpjcpf_raw = ", ".join(cnpjcpf_itens)
    car_estadual_raw = ", ".join(car_estadual_itens)
    car_federal_raw = ", ".join(car_federal_itens)
    fazenda_destino_raw = ", ".join(fazenda_destino_itens)

    qtd_calculos = _primeiro_inteiro(
        detalhes.get("qtd_calculos_distancia"),
        detalhes.get("total_calculos_distancia"),
        linha.get("qtd_calculos_distancia"),
    )
    qtd_trabalho_escravo = _primeiro_inteiro(
        detalhes.get("qtd_trabalho_escravo"),
        linha.get("qtd_trabalho_escravo"),
        detalhes.get("total_registros") if modulo_raw == "trabalho_escravo" else None,
    )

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
        "qtd_calculos_distancia": qtd_calculos,
        "qtd_trabalho_escravo": qtd_trabalho_escravo,
        "status_geral": status_raw or "-",
        "timestamp": formatar_data_hora_auditoria(linha.get("timestamp")),
        "ip_address": str(linha.get("ip_address") or "").strip(),
    }