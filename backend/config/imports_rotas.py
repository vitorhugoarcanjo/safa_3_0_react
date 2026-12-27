# backend/config/imports_rotas.py
"""Registro centralizado dos Blueprints da aplicação Flask."""

from flask import Flask

from backend.routes.auth.routes import auth_bp
from backend.routes.trabalho_escravo.routes import trabalho_escravo_bp
from backend.routes.usuarios.routes import usuarios_bp
from backend.routes.auditoria.routes import auditoria_bp
from backend.routes.analise_imovel_rural.routes import analise_imovel_rural_bp
from backend.routes.boi_na_linha.routes import boi_na_linha_bp
from backend.routes.protocolo_primi.routes import protocolo_primi_bp
from backend.routes.car_automatico.routes import car_automatico_bp
from backend.routes.mapa_modulos import mapa_modulos_bp
from backend.routes.importar_banco.routes import importar_banco_bp

############################################
# --- Registro dos módulos na API ---
############################################


def registrar_rotas(app: Flask) -> None:
    """Registra todos os Blueprints com seus respectivos prefixos /api/..."""
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(mapa_modulos_bp, url_prefix="/api/master")

    app.register_blueprint(trabalho_escravo_bp, url_prefix="/api/trabalho-escravo")
    app.register_blueprint(usuarios_bp, url_prefix="/api/usuarios")
    app.register_blueprint(auditoria_bp, url_prefix="/api/auditoria")
    app.register_blueprint(
        analise_imovel_rural_bp, url_prefix="/api/analise-imovel-rural"
    )
    app.register_blueprint(boi_na_linha_bp, url_prefix="/api/boi-na-linha")
    app.register_blueprint(protocolo_primi_bp, url_prefix="/api/protocolo-primi")
    app.register_blueprint(car_automatico_bp, url_prefix="/api/car-automatico")

    app.register_blueprint(importar_banco_bp, url_prefix="/api/importar-banco")