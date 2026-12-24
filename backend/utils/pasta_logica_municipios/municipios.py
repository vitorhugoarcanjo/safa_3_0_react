"""Importação da tabela de municípios (Excel -> .gpkg)."""

from pathlib import Path
import sqlite3

import pandas as pd

from backend.config.settings import BASE_DIR


def _resolver_caminho_excel(caminho_excel: str | Path | None) -> Path:
    """Resolve o caminho do arquivo Excel de municípios sem depender de os.getcwd()."""
    if caminho_excel:
        caminho = Path(caminho_excel)
        if caminho.is_absolute():
            return caminho
        return (BASE_DIR / caminho).resolve()

    return (
        BASE_DIR / "utils" / "pasta_logica_municipios" / "municipios.xlsx"
    ).resolve()


def importar_municipios_excel_para_banco(
    caminho_banco: str | Path,
    caminho_excel: str | Path | None = None,
) -> int:
    """
    Cria a tabela `municipios` no banco SQLite/GPKG (se não existir) e importa
    `codigos_municipios` e `nomes_municipios` a partir do Excel.
    Retorna a quantidade de linhas lidas da planilha.
    """
    caminho_xlsx = _resolver_caminho_excel(caminho_excel)
    if not caminho_xlsx.exists():
        raise FileNotFoundError(f"Arquivo Excel de municípios não encontrado: {caminho_xlsx}")

    df = pd.read_excel(caminho_xlsx)
    if "codigos_municipios" not in df.columns or "nomes_municipios" not in df.columns:
        raise ValueError(
            "O Excel de municípios deve conter as colunas 'codigos_municipios' e 'nomes_municipios'."
        )

    registros: list[tuple[int, str]] = []
    for _, row in df.iterrows():
        codigo_bruto = row["codigos_municipios"]
        nome_bruto = row["nomes_municipios"]

        if pd.isna(codigo_bruto) or pd.isna(nome_bruto):
            continue

        try:
            codigo_int = int(float(codigo_bruto))
        except (TypeError, ValueError):
            continue

        nome_limpo = str(nome_bruto).strip()
        if not nome_limpo:
            continue

        registros.append((codigo_int, nome_limpo))

    conexao = sqlite3.connect(str(caminho_banco))
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS municipios (
                    codigos_municipios INTEGER PRIMARY KEY,
                    nomes_municipios TEXT NOT NULL
                )
                """
            )
            cursor.executemany(
                """
                INSERT OR IGNORE INTO municipios (codigos_municipios, nomes_municipios)
                VALUES (?, ?)
                """,
                registros,
            )
        finally:
            cursor.close()
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()

    return len(registros)