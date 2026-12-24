"""Consulta e cache do dicionário de municípios (código IBGE/estado -> nome) no .gpkg ativo."""

import sqlite3

from backend.utils.database.db_gpkg import get_gpkg_connection, obter_metadados_gpkg

_CACHE_MUNICIPIOS: dict[str, dict[int, str]] = {}


def carregar_municipios(conn: sqlite3.Connection | None = None) -> dict[int, str]:
    """Carrega {codigo: nome} da tabela municipios no banco .gpkg ativo."""
    dicionario: dict[int, str] = {}

    def _ler(conexao: sqlite3.Connection) -> dict[int, str]:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                """
                SELECT codigos_municipios, nomes_municipios
                FROM municipios
                WHERE codigos_municipios IS NOT NULL
                """
            )
            resultado: dict[int, str] = {}
            for codigo, nome in cursor.fetchall():
                try:
                    resultado[int(codigo)] = str(nome)
                except (TypeError, ValueError):
                    continue
            return resultado
        except sqlite3.OperationalError:
            return {}
        finally:
            cursor.close()

    if conn is not None:
        return _ler(conn)

    with get_gpkg_connection() as conexao_ativa:
        dicionario = _ler(conexao_ativa)

    return dicionario


def get_municipios_dict(forcar_recarregar: bool = False) -> dict[int, str]:
    """
    Retorna o dicionário de municípios indexado por caminho do .gpkg ativo.
    Se o arquivo .gpkg mudar, lê automaticamente do arquivo novo.
    """
    try:
        chave_banco = obter_metadados_gpkg()["caminho"]
    except FileNotFoundError:
        chave_banco = "__sem_gpkg__"

    if forcar_recarregar or chave_banco not in _CACHE_MUNICIPIOS:
        _CACHE_MUNICIPIOS[chave_banco] = carregar_municipios()

    return _CACHE_MUNICIPIOS[chave_banco]