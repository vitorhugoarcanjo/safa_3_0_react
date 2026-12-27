"""Acesso ao banco GeoPackage (.gpkg) dinâmico e detecção automática da data da base."""

import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import current_app, g

from backend.config.settings import INSTANCE_DIR, settings

############################################
# --- Resolução de caminho, data e conexão ---
############################################

_G_KEY = "gpkg_db_conn"
_DATA_NO_NOME_RE = re.compile(r"(?<!\d)(\d{4})[-_]?(\d{2})[-_]?(\d{2})(?!\d)")
_CACHE_TTL_SEGUNDOS = 3.0

_cache_lock = threading.Lock()
_cache_caminho: Path | None = None
_cache_expira_em: float = 0.0


def _localizar_gpkg_mais_recente(pasta_base: Path) -> Path | None:
    """Retorna o arquivo .gpkg mais recente na pasta informada, se existir."""
    if not pasta_base.exists() or not pasta_base.is_dir():
        return None

    mais_recente: Path | None = None
    maior_mtime: float = -1.0

    for arq in pasta_base.glob("*.gpkg"):
        if not arq.is_file():
            continue
        try:
            mtime = arq.stat().st_mtime
        except OSError:
            continue
        if mtime > maior_mtime:
            maior_mtime = mtime
            mais_recente = arq

    return mais_recente


def _resolver_caminho_sem_cache() -> Path:
    caminho_config = None
    try:
        caminho_config = current_app.config.get("GPKG_DB_PATH")
    except RuntimeError:
        caminho_config = None

    if not caminho_config:
        caminho_config = getattr(settings, "GPKG_DB_PATH", None)

    if caminho_config:
        candidato = Path(caminho_config)
        if candidato.is_file() and candidato.suffix.lower() == ".gpkg":
            return candidato

        if candidato.is_dir():
            encontrado = _localizar_gpkg_mais_recente(candidato)
            if encontrado is not None:
                return encontrado

        if candidato.parent.exists():
            encontrado = _localizar_gpkg_mais_recente(candidato.parent)
            if encontrado is not None:
                return encontrado

    encontrado_instance = _localizar_gpkg_mais_recente(INSTANCE_DIR)
    if encontrado_instance is not None:
        return encontrado_instance

    raise FileNotFoundError(
        f"Nenhum arquivo .gpkg encontrado em {INSTANCE_DIR}. Coloque o arquivo .gpkg na pasta instance."
    )


def obter_caminho_gpkg_ativo() -> Path:
    """
    Resolve o caminho do arquivo .gpkg ativo com cache de curta duração (TTL):
- Se GPKG_DB_PATH apontar para arquivo existente, usa ele.
- Se apontar para pasta (ou não existir o arquivo configurado), pega o .gpkg mais recente em instance/.
    """
    global _cache_caminho, _cache_expira_em

    agora = time.monotonic()
    with _cache_lock:
        if (
            _cache_caminho is not None
            and agora < _cache_expira_em
            and _cache_caminho.is_file()
        ):
            return _cache_caminho

    resolvido = _resolver_caminho_sem_cache()

    with _cache_lock:
        _cache_caminho = resolvido
        _cache_expira_em = time.monotonic() + _CACHE_TTL_SEGUNDOS

    return resolvido


def _extrair_data_do_nome(nome_arquivo: str) -> tuple[str | None, str | None]:
    """Extrai data no formato YYYY-MM-DD e DD/MM/YYYY a partir do nome do arquivo, se houver."""
    match = _DATA_NO_NOME_RE.search(nome_arquivo)
    if not match:
        return None, None

    ano, mes, dia = match.groups()
    try:
        data_dt = datetime(int(ano), int(mes), int(dia))
        return data_dt.strftime("%Y-%m-%d"), data_dt.strftime("%d/%m/%Y")
    except ValueError:
        return None, None


def obter_metadados_gpkg() -> dict[str, Any]:
    """
    Retorna informações do arquivo .gpkg ativo para exibição/auditoria:
- arquivo: nome do arquivo
- data_base: data no formato DD/MM/YYYY (prioriza controle_base_gpkg; fallback nome/mtime)
- data_base_iso: YYYY-MM-DD
- origem_data: 'controle_sistema:<origem>', 'nome_arquivo' ou 'arquivo_mtime'
    """
    caminho = obter_caminho_gpkg_ativo()
    stat = caminho.stat()
    data_iso, data_br = _extrair_data_do_nome(caminho.name)
    origem_data = "nome_arquivo"

    if not data_iso or not data_br:
        dt_mtime = datetime.fromtimestamp(stat.st_mtime)
        data_iso = dt_mtime.strftime("%Y-%m-%d")
        data_br = dt_mtime.strftime("%d/%m/%Y")
        origem_data = "arquivo_mtime"

    data_ctrl_iso, data_ctrl_br, origem_ctrl = _consultar_data_controle_sistema()
    if data_ctrl_iso and data_ctrl_br:
        data_iso = data_ctrl_iso
        data_br = data_ctrl_br
        origem_data = f"controle_sistema:{origem_ctrl}"

    return {
        "arquivo": caminho.name,
        "caminho": str(caminho),
        "data_base": data_br,
        "data_base_iso": data_iso,
        "origem_data": origem_data,
        "tamanho_bytes": stat.st_size,
    }


def _obter_timeout() -> int:
    """Resolve o timeout de lock do SQLite em segundos."""
    try:
        valor = current_app.config.get("DB_TIMEOUT")
        if valor is not None:
            return int(valor)
    except RuntimeError:
        pass
    return int(getattr(settings, "DB_TIMEOUT", 30))


def _aplicar_pragmas_leitura(conn: sqlite3.Connection) -> None:
    """Aplica pragmas leves para leitura mais rápida em bases SQLite/GeoPackage."""
    for pragma in (
        "PRAGMA temp_store = MEMORY;",
        "PRAGMA cache_size = -32768;",
    ):
        try:
            conn.execute(pragma)
        except sqlite3.Error:
            continue


def _abrir_conexao() -> sqlite3.Connection:
    """Cria uma conexão SQLite configurada para leitura da base GeoPackage (.gpkg)."""
    caminho = str(obter_caminho_gpkg_ativo())
    conn = sqlite3.connect(caminho, timeout=_obter_timeout())
    conn.row_factory = sqlite3.Row
    _aplicar_pragmas_leitura(conn)
    return conn


############################################
# --- Context manager para operações isoladas ---
############################################

@contextmanager
def get_gpkg_connection():
    """Abre e fecha automaticamente uma conexão com o banco .gpkg ativo."""
    conn = None
    try:
        conn = _abrir_conexao()
        yield conn
    except sqlite3.OperationalError as exc:
        if "database is locked" in str(exc).lower():
            raise RuntimeError(
                f"Banco de dados .gpkg ocupado. Tente novamente em instantes: {exc}"
            ) from exc
        raise
    finally:
        if conn is not None:
            conn.close()


############################################
# --- Conexão por requisição (Flask g) e teardown ---
############################################

def get_gpkg_db() -> sqlite3.Connection:
    """Retorna a conexão .gpkg vinculada à requisição atual."""
    if _G_KEY not in g:
        g[_G_KEY] = _abrir_conexao()
    return g[_G_KEY]


def close_gpkg_db(exception=None) -> None:
    """Fecha a conexão .gpkg armazenada em g ao fim da requisição."""
    conn = g.pop(_G_KEY, None)
    if conn is not None:
        conn.close()


def with_gpkg_retry(func, max_retries: int = 3, delay: float = 0.5):
    """Repete uma operação de leitura em caso de contenção ('database is locked')."""
    for tentativa in range(max_retries):
        try:
            return func()
        except sqlite3.OperationalError as exc:
            if "database is locked" in str(exc).lower() and tentativa < max_retries - 1:
                time.sleep(delay * (tentativa + 1))
                continue
            raise
    return None


def invalidar_cache_gpkg() -> None:
    """Limpa o cache de caminho do .gpkg ativo após troca/atualização da base."""
    global _cache_caminho, _cache_expira_em
    with _cache_lock:
        _cache_caminho = None
        _cache_expira_em = 0.0


def liberar_gpkg_para_troca_arquivo() -> None:
    """Fecha conexão da requisição e invalida cache antes de substituir o .gpkg."""
    invalidar_cache_gpkg()
    try:
        close_gpkg_db()
    except RuntimeError:
        pass


def _consultar_data_controle_sistema() -> tuple[str | None, str | None, str | None]:
    """
    Consulta data_referencia_base e origem na tabela controle_base_gpkg (validacion.db).
    Retorna (data_iso, data_br, origem) ou (None, None, None) se indisponível.
    """
    try:
        from backend.utils.database.db_validacion import get_db_connection

        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT data_referencia_base, origem
                FROM controle_base_gpkg
                WHERE ativo = 1
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()
            if not row or not row[0]:
                return None, None, None

            data_iso = str(row[0]).strip()[:10]
            dt = datetime.strptime(data_iso, "%Y-%m-%d")
            return data_iso, dt.strftime("%d/%m/%Y"), str(row[1] or "manual")
    except (ImportError, sqlite3.Error, ValueError, TypeError, OSError):
        return None, None, None