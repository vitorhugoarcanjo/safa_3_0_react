# backend/routes/mapa_modulos/service.py
"""Regras de negócio, freshness e regeneração do mapa de módulos (Master)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent.parent
MAP_FILE = ROOT / "docs" / "privado" / "architecture" / "module-map.json"
GENERATOR_SCRIPT = ROOT / "scripts" / "gerar_mapa_modulos.py"

PASTAS_MONITORADAS = (
    ROOT / "frontend" / "src" / "features",
    ROOT / "backend" / "routes",
    ROOT / "docs" / "privado" / "modules",
)
EXTENSOES_MONITORADAS = frozenset({".ts", ".tsx", ".py", ".md"})

PERFIS_MASTER = frozenset({"master", "admin_master", "superadmin"})
_REGENERAR_LOCK = threading.Lock()


def usuario_eh_master(usuario: dict[str, Any] | None) -> bool:
    """Valida se o usuário autenticado possui perfil master na sessão."""
    if not isinstance(usuario, dict):
        return False
    tipo = str(usuario.get("tipo") or "").strip().lower()
    return tipo in PERFIS_MASTER


def _calcular_sha256(conteudo_bytes: bytes) -> str:
    return hashlib.sha256(conteudo_bytes).hexdigest()


def _maior_mtime_monitorado() -> float:
    """Retorna o maior mtime relevante para detectar se o mapa está desatualizado."""
    maior = 0.0
    for pasta in PASTAS_MONITORADAS:
        if not pasta.exists():
            continue
        for item in pasta.rglob("*"):
            if not item.is_file() or item.suffix.lower() not in EXTENSOES_MONITORADAS:
                continue
            try:
                mtime = item.stat().st_mtime
                if mtime > maior:
                    maior = mtime
            except OSError:
                continue
    return maior


def _montar_meta(
    raw_bytes: bytes,
    data: dict[str, Any],
    pode_regenerar: bool,
) -> dict[str, Any]:
    stat = MAP_FILE.stat()
    agora_ts = datetime.now(timezone.utc).timestamp()
    gerado_em = data.get("generatedAt") or datetime.fromtimestamp(
        stat.st_mtime, tz=timezone.utc
    ).isoformat()
    idade_segundos = max(0, int(agora_ts - stat.st_mtime))
    desatualizado = _maior_mtime_monitorado() > (stat.st_mtime + 1.0)

    return {
        "generatedAt": gerado_em,
        "ultimaAtualizacao": gerado_em,
        "ultimaAtualizacaoEpoch": int(stat.st_mtime),
        "idadeSegundos": idade_segundos,
        "sha256": _calcular_sha256(raw_bytes),
        "desatualizado": desatualizado,
        "podeRegenerar": pode_regenerar,
    }


def obter_mapa_modulos_service(
    pode_regenerar: bool = False,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """Lê o manifesto gerado em disco e anexa metadados de atualização."""
    if not MAP_FILE.exists():
        return (
            False,
            None,
            "Mapa de módulos ainda não foi gerado. Execute: python scripts/gerar_mapa_modulos.py",
            404,
        )

    try:
        raw_bytes = MAP_FILE.read_bytes()
        data = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(data, dict):
            return False, None, "Formato inválido no module-map.json.", 500

        meta = _montar_meta(raw_bytes, data, pode_regenerar=pode_regenerar)
        payload = {
            **data,
            "ultimaAtualizacao": meta["ultimaAtualizacao"],
            "meta": meta,
        }
        return True, payload, None, 200
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, None, f"Falha ao ler mapa de módulos: {exc}", 500


def regenerar_mapa_modulos_service(
    permitir_em_producao: bool = False,
    is_debug: bool = False,
) -> tuple[bool, dict[str, Any] | None, str | None, int]:
    """Executa o gerador via subprocess sob lock e devolve mapa + meta."""
    pode_regenerar = bool(is_debug or permitir_em_producao)
    if not pode_regenerar:
        return (
            False,
            None,
            "Regeneração via API desabilitada neste ambiente.",
            403,
        )

    if not GENERATOR_SCRIPT.exists():
        return False, None, "Script gerador scripts/gerar_mapa_modulos.py não encontrado.", 500

    if not _REGENERAR_LOCK.acquire(blocking=False):
        return (
            False,
            None,
            "Já existe uma regeneração do mapa em andamento.",
            409,
        )

    try:
        subprocess.run(
            [sys.executable, str(GENERATOR_SCRIPT)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )

        ok, payload, erro, status = obter_mapa_modulos_service(pode_regenerar=True)
        if not ok or payload is None:
            return False, None, erro or "Falha ao ler mapa regenerado.", status

        resumo = {
            "arquivo": MAP_FILE.relative_to(ROOT).as_posix(),
            "ultimaAtualizacao": payload["ultimaAtualizacao"],
            "meta": payload["meta"],
            "totalModules": payload.get("totalModules", len(payload.get("modules") or [])),
            "totalBackendRoutes": payload.get("totalBackendRoutes", 0),
            "mapa": payload,
        }
        return True, resumo, None, 200
    except subprocess.TimeoutExpired:
        return False, None, "Tempo limite excedido ao regenerar mapa de módulos.", 504
    except subprocess.CalledProcessError as exc:
        detalhe = (exc.stderr or exc.stdout or "").strip()
        msg = f"Falha ao executar gerador: {detalhe}" if detalhe else "Falha ao executar gerador."
        return False, None, msg, 500
    except Exception as exc:
        return False, None, f"Falha ao regenerar mapa de módulos: {exc}", 500
    finally:
        _REGENERAR_LOCK.release()