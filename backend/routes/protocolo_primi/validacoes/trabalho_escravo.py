# backend/routes/protocolo_primi/validacoes/trabalho_escravo.py
"""Validação e consulta de registros de trabalho escravo por CPF/CNPJ no Protocolo Primi."""

import sqlite3
from typing import Any

from backend.routes.protocolo_primi.queries import (
    MODULO_PROTOCOLO_PRIMI,
    buscar_casos_trabalho_escravo_db,
    contar_ocorrencias_trabalho_escravo_db,
    registrar_pesquisa_trabalho_escravo_db,
)


def _limpar_documento(doc: str | None) -> str:
    return "".join(ch for ch in (doc or "") if ch.isdigit())


def _formatar_cpf_cnpj(doc: str) -> str:
    digitos = _limpar_documento(doc)
    if len(digitos) == 11:
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    if len(digitos) == 14:
        return (
            f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/"
            f"{digitos[8:12]}-{digitos[12:]}"
        )
    return doc


def processar_trabalho_escravo(
    conn_validacao: sqlite3.Connection | None,
    *,
    user_id: Any,
    cnpjcpf_limpo: str,
    modulo: str = MODULO_PROTOCOLO_PRIMI,
    registrar_pesquisa: bool = True,
) -> dict[str, Any]:
    """
    Consulta casos de trabalho escravo para o CNPJ/CPF informado no Protocolo Primi.
    Quando a base de validação está indisponível ou ocorre erro SQL, retorna
    aprovado=None e indisponivel=True para evitar falso positivo de aprovação.
    """
    doc_limpo = _limpar_documento(cnpjcpf_limpo)

    if not doc_limpo:
        return {
            "informado": False,
            "aprovado": True,
            "indisponivel": False,
            "ja_salvo": False,
            "aviso_duplicado": None,
            "total_ocorrencias": 0,
            "mensagem": "CNPJ/CPF não informado.",
            "registros": [],
        }

    doc_formatado = _formatar_cpf_cnpj(doc_limpo)

    if conn_validacao is None:
        return {
            "informado": True,
            "aprovado": None,
            "indisponivel": True,
            "ja_salvo": False,
            "aviso_duplicado": None,
            "total_ocorrencias": 0,
            "mensagem": "Base de trabalho escravo indisponível no momento.",
            "registros": [],
        }

    try:
        ja_salvo = False
        if registrar_pesquisa and user_id:
            ja_salvo = registrar_pesquisa_trabalho_escravo_db(
                conn_validacao,
                user_id=user_id,
                cnpjcpf_limpo=doc_limpo,
                modulo=modulo,
            )

        aviso_duplicado = (
            f"CPF/CNPJ {doc_formatado} já estava salvo para este usuário; "
            "consulta atualizada sem duplicar."
            if ja_salvo
            else None
        )

        total_ocorrencias = contar_ocorrencias_trabalho_escravo_db(
            conn_validacao,
            cnpjcpf_limpo=doc_limpo,
        )
        rows = (
            buscar_casos_trabalho_escravo_db(
                conn_validacao,
                user_id=user_id,
                cnpjcpf_limpo=doc_limpo,
                modulo=modulo,
            )
            if user_id
            else []
        )

        registros = [
            {
                "ano_acao_fiscal": r[0],
                "uf": r[1],
                "empregador": r[2],
                "cnpjcpf": r[3],
                "estabelecimento": r[4],
                "trabalhadores_envolvidos": r[5],
                "cnae": r[6],
                "decisao_procedencia": r[7],
                "inclusao_cadastro": r[8],
            }
            for r in rows
        ]

        if total_ocorrencias > 0:
            return {
                "informado": True,
                "aprovado": False,
                "indisponivel": False,
                "ja_salvo": ja_salvo,
                "aviso_duplicado": aviso_duplicado,
                "total_ocorrencias": total_ocorrencias,
                "mensagem": (
                    "✖ REPROVADO: Registro de trabalho escravo encontrado "
                    "para este CNPJ/CPF."
                ),
                "registros": registros,
            }

        return {
            "informado": True,
            "aprovado": True,
            "indisponivel": False,
            "ja_salvo": ja_salvo,
            "aviso_duplicado": aviso_duplicado,
            "total_ocorrencias": 0,
            "mensagem": (
                "✔ APROVADO: Sem registros de trabalho escravo para este CNPJ/CPF."
            ),
            "registros": registros,
        }
    except sqlite3.Error as exc:
        return {
            "informado": True,
            "aprovado": None,
            "indisponivel": True,
            "ja_salvo": False,
            "aviso_duplicado": None,
            "total_ocorrencias": 0,
            "mensagem": f"Falha na consulta de trabalho escravo: {exc}",
            "registros": [],
        }