# backend/relatorio_pdf/renderer.py
from typing import Any
import pdfkit
from flask import make_response, render_template
from backend.relatorio_pdf.config import carregar_logo_base64, obter_config_pdfkit


def renderizar_pdf_bytes(
    *,
    template_name: str,
    contexto: dict[str, Any],
    modulo: str | None = None,
    is_linux: bool = False,
) -> bytes:
    img_base64 = carregar_logo_base64(modulo=modulo)
    pdf_config, pdf_options = obter_config_pdfkit()

    logo_html = (
        f'<img src="data:image/png;base64,{img_base64}" alt="Logo">'
        if img_base64
        else ""
    )

    payload_ctx = dict(contexto)
    payload_ctx.setdefault("css_href", "")

    html = render_template(
        template_name,
        imagem_base64=logo_html,
        is_linux=is_linux,
        **payload_ctx,
    )

    pdf_bytes = pdfkit.from_string(
        html, False, configuration=pdf_config, options=pdf_options
    )
    return pdf_bytes if isinstance(pdf_bytes, bytes) else bytes(pdf_bytes)


def renderizar_pdf_resposta(
    *,
    template_name: str,
    contexto: dict[str, Any],
    filename: str = "relatorio.pdf",
    modulo: str | None = None,
    is_linux: bool = False,
):
    pdf_bytes = renderizar_pdf_bytes(
        template_name=template_name,
        contexto=contexto,
        modulo=modulo,
        is_linux=is_linux,
    )

    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename={filename}"
    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, max-age=0"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response