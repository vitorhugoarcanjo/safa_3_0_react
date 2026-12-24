# backend/routes/trabalho_escravo/queries.py
"""Consultas SQL da tabela trabalho_escravo em validacion.db."""

from backend.models.trabalho_escravo import criar_tabela_trabalho_escravo
from backend.utils.database.db_validacion import get_db_connection

############################################
# --- Consulta por CPF ou CNPJ ---
############################################


def buscar_registros_por_documento(digitos_documento: str) -> list[dict]:
    """Busca registros em trabalho_escravo comparando CPF/CNPJ sem máscara."""
    criar_tabela_trabalho_escravo()

    sql = """
        SELECT
            id,
            ano_acao_fiscal,
            uf,
            empregador,
            cnpjcpf,
            estabelecimento,
            trabalhadores_envolvidos,
            cnae,
            decisao_procedencia,
            inclusao_cadastro
        FROM trabalho_escravo
        WHERE REPLACE(
            REPLACE(
                REPLACE(
                    REPLACE(COALESCE(cnpjcpf, ''), '.', ''),
                    '-', ''
                ),
                '/', ''
            ),
            ' ', ''
        ) = ?
        ORDER BY ano_acao_fiscal DESC, id DESC
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (digitos_documento,))
        linhas = cursor.fetchall()

    return [dict(linha) for linha in linhas]