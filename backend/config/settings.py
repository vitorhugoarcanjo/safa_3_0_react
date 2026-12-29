"""Configurações centrais do SAFA.

Centraliza variáveis de ambiente, caminhos dos bancos SQLite/GPKG e políticas de
segurança/sessão para que todos os módulos leiam de um único lugar.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Resolve caminhos relativos ao projeto de forma independente de onde o comando é rodado
BASE_DIR = Path(__file__).resolve().parent.parent  # .../backend
PROJECT_ROOT = BASE_DIR.parent

# Carrega .env da raiz ou da pasta backend (sem sobrescrever variáveis já exportadas no SO)
for env_candidate in (PROJECT_ROOT / ".env", BASE_DIR / ".env"):
    if env_candidate.exists():
        load_dotenv(dotenv_path=env_candidate, override=False)

# Garante que a pasta instance/ exista para armazenar os bancos locais dentro de backend/
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)


def _parse_bool(valor: str | None, padrao: bool = False) -> bool:
    """Converte strings de ambiente ('true', '1', 'yes') em booleano com segurança."""
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "yes", "sim", "on"}


def _resolver_caminho_backend(valor: str | None, padrao_relativo: str) -> str:
    """Resolve caminhos relativos sempre a partir de BASE_DIR (backend/)."""
    bruto = (valor or "").strip() or padrao_relativo
    caminho = Path(bruto)
    if caminho.is_absolute():
        return str(caminho)
    return str((BASE_DIR / caminho).resolve())


class Config:
    """Configuração base da aplicação."""

    # --- Identidade e versão (fonte única; o front lê /api/health) ---
    TITULO_SISTEMA = os.getenv("TITULO_SISTEMA", "SAFA")
    SUBTITULO_SISTEMA = os.getenv(
        "SUBTITULO_SISTEMA",
        "Sistema de Análise Florestal e Ambiental",
    )
    # Troque só este valor (ou VERSAO_SISTEMA no .env) para atualizar as telas.
    VERSAO_SISTEMA = os.getenv("VERSAO_SISTEMA", "3.0.1")

    # --- Ambiente e chave criptográfica ---
    ENV = os.getenv("FLASK_ENV", "development").strip()
    # Debug só pode ligar fora de produção
    DEBUG = _parse_bool(os.getenv("FLASK_DEBUG"), padrao=False) and ENV != "production"

    SECRET_KEY = (os.getenv("SECRET_KEY") or "").strip()
    if not SECRET_KEY:
        raise ValueError("SECRET_KEY não configurado no .env! Defina uma chave forte antes de iniciar.")

    # --- Bancos de dados ---
    # 1) Banco fixo do sistema (usuários, login, auditoria, etc.)
    VALIDACION_DB_PATH = _resolver_caminho_backend(
        os.getenv("VALIDACION_DB_PATH"),
        "instance/validacion.db",
    )
    # 2) Banco SQLite/CAR legado (se usado por outros módulos)
    CAR_DB_PATH = _resolver_caminho_backend(
        os.getenv("CAR_DB_PATH"),
        "instance/car.db",
    )
    # 3) Base GeoPackage (.gpkg) atualizada periodicamente pelo cliente
    # Se GPKG_DB_PATH estiver vazio, usa a pasta instance/ e pega o .gpkg mais recente
    _gpkg_env = (os.getenv("GPKG_DB_PATH") or "").strip()
    GPKG_DB_PATH = _resolver_caminho_backend(_gpkg_env, "instance") if _gpkg_env else str(INSTANCE_DIR)

    # Tempo de espera (segundos) caso o SQLite/GPKG esteja ocupado em escrita/leitura
    DB_TIMEOUT = int(os.getenv("DB_TIMEOUT", "30"))

    # Upload da base GeoPackage (~20 GB). 32 GiB evita bloquear .gpkg/.zip grandes
    # e ainda impede envio ilimitado. Flask default seria None (sem teto).
    MAX_CONTENT_LENGTH = int(
        os.getenv("MAX_CONTENT_LENGTH", str(32 * 1024 * 1024 * 1024))
    )

    # --- Sessão e cookies ---
    SESSION_MINUTES = int(os.getenv("SESSION_MINUTES", "60"))
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_MINUTES)
    SESSION_REFRESH_EACH_REQUEST = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax").strip()
    # Em produção com HTTPS deve ser true; em dev local HTTP pode ser false
    SESSION_COOKIE_SECURE = _parse_bool(
        os.getenv("SESSION_COOKIE_SECURE"),
        padrao=(ENV == "production"),
    )

    # --- CORS ---
    _cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    CORS_ORIGINS = [origem.strip() for origem in _cors_raw.split(",") if origem.strip()]

    # --- Mapa de módulos (Master) ---
    SAFA_ALLOW_MAPA_REGENERATE = _parse_bool(
        os.getenv("SAFA_ALLOW_MAPA_REGENERATE"),
        padrao=False,
    )


settings = Config()