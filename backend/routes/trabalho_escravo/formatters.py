# backend/routes/trabalho_escravo/formatters.py
"""Formatação de documentos e registros retornados da consulta."""

from backend.routes.trabalho_escravo.validators import limpar_digitos


def formatar_cpf_cnpj(valor: str | None) -> str:
    """Formata 11 dígitos como CPF ou 14 dígitos como CNPJ."""
    digitos = limpar_digitos(valor)
    if len(digitos) == 11:
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    if len(digitos) == 14:
        return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"
    return (valor or "").strip()


def _texto_limpo(valor) -> str:
    if valor is None:
        return ""
    return str(valor).strip()


def formatar_registro_trabalho_escravo(linha: dict) -> dict:
    """Padroniza os campos de um registro para consumo do frontend."""
    cnpjcpf_raw = _texto_limpo(linha.get("cnpjcpf"))
    return {
        "id": linha.get("id"),
        "ano_acao_fiscal": _texto_limpo(linha.get("ano_acao_fiscal")),
        "uf": _texto_limpo(linha.get("uf")).upper(),
        "empregador": _texto_limpo(linha.get("empregador")),
        "cnpjcpf": cnpjcpf_raw,
        "cnpjcpf_formatado": formatar_cpf_cnpj(cnpjcpf_raw),
        "estabelecimento": _texto_limpo(linha.get("estabelecimento")),
        "trabalhadores_envolvidos": _texto_limpo(linha.get("trabalhadores_envolvidos")),
        "cnae": _texto_limpo(linha.get("cnae")),
        "decisao_procedencia": _texto_limpo(linha.get("decisao_procedencia")),
        "inclusao_cadastro": _texto_limpo(linha.get("inclusao_cadastro")),
    }


def formatar_resultado_consulta(
    tipo_documento: str,
    documento: str,
    termo_original: str,
    registros_brutos: list[dict],
) -> dict:
    """Monta o payload estruturado da consulta."""
    registros = [formatar_registro_trabalho_escravo(r) for r in registros_brutos]
    return {
        "tipo_documento": tipo_documento,
        "documento": documento,
        "documento_formatado": formatar_cpf_cnpj(documento),
        "termo_pesquisado": termo_original,
        "total": len(registros),
        "possui_restricao": len(registros) > 0,
        "registros": registros,
    }