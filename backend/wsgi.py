# backend/wsgi.py
"""Ponto de entrada do Gunicorn em produção."""

from backend.app import create_app

app = create_app()
