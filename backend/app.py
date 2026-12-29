# backend/app.py
"""Application Factory do SAFA.

Monta a instância Flask, aplica configurações, segurança, CORS, banco,
blueprints e handlers de erro de forma modular para suportar crescimento por domínio.
"""

import os
import subprocess
import sys
from pathlib import Path

from flask import Flask, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from backend.config.criar_indices import criar_indices
from backend.config.imports_rotas import registrar_rotas
from backend.config.imports_tabelas import criar_tabelas
from backend.config.settings import Config, settings
from backend.routes.auth.presenca import registrar_before_request_presenca
from backend.utils.database.db_gpkg import close_gpkg_db
from backend.utils.database.db_validacion import close_db
from backend.utils.responses import api_erro, api_ok

FLAGS_ATIVAS = frozenset({"1", "true", "yes", "on"})


############################################
# --- Automação interna (DEV / opt-in) ---
############################################


def _garantir_mapa_modulos_dev(flask_app: Flask) -> None:
    """Gera module-map.json em DEV se ausente ou habilitado via env."""
    auto_flag = os.getenv("SAFA_AUTO_MAPA_MODULOS", "").strip().lower()
    if not (bool(flask_app.debug) or auto_flag in FLAGS_ATIVAS):
        return

    # Evita duplicar execução no reloader do Werkzeug
    if flask_app.debug and os.getenv("WERKZEUG_RUN_MAIN") not in (None, "true"):
        return

    raiz_projeto = Path(__file__).resolve().parent.parent
    mapa_json = raiz_projeto / "docs" / "privado" / "architecture" / "module-map.json"
    script_gerador = raiz_projeto / "scripts" / "gerar_mapa_modulos.py"

    if mapa_json.exists() or not script_gerador.exists():
        return

    try:
        subprocess.run(
            [sys.executable, str(script_gerador)],
            cwd=str(raiz_projeto),
            check=True,
            timeout=30,
        )
        flask_app.logger.info("Mapa de módulos gerado automaticamente em DEV.")
    except Exception as exc:
        flask_app.logger.warning(
            "Não foi possível gerar module-map.json automaticamente: %s", exc
        )


############################################
# --- Factory principal da aplicação ---
############################################


def create_app(config_class=Config) -> Flask:
    """Cria e configura a aplicação Flask."""
    flask_app = Flask(__name__)
    flask_app.config.from_object(config_class)

    # Respeita headers de proxy reverso (ex.: Nginx em produção) para HTTPS e IP real
    flask_app.wsgi_app = ProxyFix(
        flask_app.wsgi_app,
        x_for=1,
        x_proto=1,
        x_host=1,
        x_prefix=1,
    )

    # Permite cookies de sessão entre frontend e backend apenas para origens autorizadas
    CORS(
        flask_app,
        origins=flask_app.config["CORS_ORIGINS"],
        supports_credentials=True,
    )

    # Garante tabelas do banco fixo (validacion.db) e encerra conexões por requisição
    with flask_app.app_context():
        criar_tabelas()
        criar_indices()
        _garantir_mapa_modulos_dev(flask_app)
    flask_app.teardown_appcontext(close_db)
    flask_app.teardown_appcontext(close_gpkg_db)

    # Registra todos os módulos/blueprints da API (/api/auth, etc.)
    registrar_rotas(flask_app)
    registrar_before_request_presenca(flask_app)

    ############################################
    # --- Endpoints base de saúde e metadados ---
    ############################################

    @flask_app.get("/api/health")
    def health():
        return api_ok(
            data={
                "sistema": flask_app.config["TITULO_SISTEMA"],
                "subtitulo": flask_app.config["SUBTITULO_SISTEMA"],
                "versao": flask_app.config["VERSAO_SISTEMA"],
            }
        )

    ############################################
    # --- Tratamento global de erros em JSON ---
    ############################################

    @flask_app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return api_erro("Recurso não encontrado.", status=404)
        return api_erro("Rota não encontrada.", status=404)

    @flask_app.errorhandler(405)
    def method_not_allowed(_error):
        return api_erro("Método HTTP não permitido.", status=405)

    @flask_app.errorhandler(413)
    def request_too_large(_error):
        return api_erro(
            "Arquivo enviado excede o tamanho máximo permitido.",
            status=413,
        )

    @flask_app.errorhandler(500)
    def internal_error(_error):
        # Evita expor detalhes internos ao cliente; erros reais devem ir para log no serviço
        return api_erro("Erro interno do servidor.", status=500)

    return flask_app


############################################
# --- Execução direta em desenvolvimento ---
############################################

if __name__ == "__main__":
    safa_app = create_app()
    # threaded: o GET de progresso responde enquanto índices/backup ainda rodam.
    safa_app.run(host="0.0.0.0", port=5000, debug=settings.DEBUG, threaded=True)