# backend/relatorio_pdf/config.py
import base64
import os
import platform
from pathlib import Path
from typing import Any
import pdfkit
from flask import current_app


def obter_config_pdfkit() -> tuple[Any, dict[str, Any]]:
    if platform.system() == "Windows":
        config = pdfkit.configuration(
            wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
        )
        options = {
            "enable-local-file-access": None,
            "encoding": "UTF-8",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-bottom": "25mm",
            "margin-left": "15mm",
            "margin-right": "15mm",
            "disable-smart-shrinking": "",
            "zoom": "1.0",
        }
    else:
        wkhtml_linux = os.environ.get("WKHTMLTOPDF_PATH") or "/usr/bin/wkhtmltopdf"
        config = pdfkit.configuration(wkhtmltopdf=wkhtml_linux)
        options = {
            "enable-local-file-access": None,
            "encoding": "UTF-8",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-bottom": "25mm",
            "margin-left": "10mm",
            "margin-right": "10mm",
            "disable-smart-shrinking": "",
            "zoom": "1.3",
        }
    return config, options


def carregar_logo_base64(modulo: str | None = None) -> str:
    base_dir = Path(current_app.root_path)
    candidatos: list[Path] = []

    if modulo:
        candidatos.extend([
            base_dir / "static" / modulo / "logo.png",
            base_dir.parent / "static" / modulo / "logo.png",
        ])

    candidatos.extend([
        base_dir / "static" / "pasta_relatorio_PDF" / "banco_car" / "images" / "LOGO_PLANATEC.png",
        base_dir.parent / "static" / "pasta_relatorio_PDF" / "banco_car" / "images" / "LOGO_PLANATEC.png",
        base_dir / "static" / "logo.png",
    ])

    for caminho in candidatos:
        resolvido = caminho.resolve()
        if resolvido.is_file():
            return base64.b64encode(resolvido.read_bytes()).decode("utf-8")

    return ""