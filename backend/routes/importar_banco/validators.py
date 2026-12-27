# backend/routes/importar_banco/validators.py
"""Validação e normalização de entradas do módulo Importar Banco de Dados."""

import re
from datetime import datetime
from pathlib import Path

from werkzeug.utils import secure_filename

from backend.routes.importar_banco.configs import EXTENSOES_PERMITIDAS_GPKG

_JOB_ID_RE = re.compile(r"^[a-f0-9]{8,32}$")
_DATA_ISO_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DATA_BR_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_ORIGENS_PERMITIDAS = {"manual", "automatico", "ajuste_data"}
MAX_OBSERVACAO_LEN = 500


def validar_nome_e_extensao_upload(nome_original: str | None) -> tuple[bool, str, str, str | None]:
    """Valida nome e extensão do arquivo enviado (.gpkg, .sqlite, .zip)."""
    bruto = (nome_original or "").strip()
    if not bruto:
        return False, "", "", "Selecione um arquivo .gpkg, .sqlite ou .zip para enviar."

    nome_seguro = secure_filename(Path(bruto).name)
    if not nome_seguro:
        return False, "", "", "Nome de arquivo inválido."

    extensao = Path(nome_seguro).suffix.lower()
    if extensao not in EXTENSOES_PERMITIDAS_GPKG:
        return (
            False,
            "",
            "",
            "Formato inválido. Envie apenas arquivo .gpkg, .sqlite ou .zip.",
        )

    return True, nome_seguro, extensao, None


def validar_job_id(job_id: str | None) -> tuple[bool, str, str | None]:
    """Valida identificador da inspeção em staging."""
    limpo = (job_id or "").strip().lower()
    if not limpo or not _JOB_ID_RE.match(limpo):
        return False, "", "Identificador da importação (job_id) inválido ou ausente."
    return True, limpo, None


def normalizar_data_referencia(valor: str | None) -> tuple[bool, str | None, str | None]:
    """
    Aceita YYYY-MM-DD ou DD/MM/YYYY e devolve em formato ISO YYYY-MM-DD.
    Se vier vazio, retorna (True, None, None).
    """
    bruto = (valor or "").strip()
    if not bruto:
        return True, None, None

    match_iso = _DATA_ISO_RE.match(bruto)
    if match_iso:
        ano, mes, dia = match_iso.groups()
        try:
            dt = datetime(int(ano), int(mes), int(dia))
            return True, dt.strftime("%Y-%m-%d"), None
        except ValueError:
            return False, None, "Data informada é inválida."

    match_br = _DATA_BR_RE.match(bruto)
    if match_br:
        dia, mes, ano = match_br.groups()
        try:
            dt = datetime(int(ano), int(mes), int(dia))
            return True, dt.strftime("%Y-%m-%d"), None
        except ValueError:
            return False, None, "Data informada é inválida."

    return False, None, "Formato de data inválido. Use AAAA-MM-DD ou DD/MM/AAAA."


def normalizar_observacao(valor: str | None) -> tuple[bool, str | None, str | None]:
    """Normaliza e limita tamanho de observação."""
    limpo = " ".join((valor or "").split())
    if not limpo:
        return True, None, None
    if len(limpo) > MAX_OBSERVACAO_LEN:
        return (
            False,
            None,
            f"Observação muito longa (máximo de {MAX_OBSERVACAO_LEN} caracteres).",
        )
    return True, limpo, None


def normalizar_origem(origem: str | None) -> str:
    limpo = (origem or "manual").strip().lower()
    return limpo if limpo in _ORIGENS_PERMITIDAS else "manual"