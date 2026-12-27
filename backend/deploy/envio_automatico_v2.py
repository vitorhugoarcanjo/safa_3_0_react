#!/usr/bin/env python3
"""Runner agendado do CAR Automático (v2) com lock de processo e respiro em lote."""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile
import time

# backend/deploy/<arquivo> → sobe até a raiz do projeto (safapf_3).
RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)

from backend.app import create_app  # noqa: E402
from backend.routes.car_automatico.envio.dispatch import (  # noqa: E402
    listar_ids_elegiveis_envio_automatico,
    processar_envios_automaticos_service,
)

LOCK_FILE = Path(tempfile.gettempdir()) / "safa_car_automatico_v2.lock"


def _adquirir_lock(lock_fp) -> bool:
    if os.name == "nt":
        import msvcrt

        try:
            lock_fp.seek(0)
            msvcrt.locking(lock_fp.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    import fcntl

    try:
        fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def _liberar_lock(lock_fp) -> None:
    if os.name == "nt":
        import msvcrt

        try:
            lock_fp.seek(0)
            msvcrt.locking(lock_fp.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        return

    import fcntl

    fcntl.flock(lock_fp.fileno(), fcntl.LOCK_UN)


def processar_envios_agendados(*, forcar: bool = False, pausa_entre_itens: float = 0.05) -> None:
    app = create_app()
    hoje = datetime.now()

    with app.app_context():
        elegiveis = listar_ids_elegiveis_envio_automatico(agora=hoje, forcar=forcar)
        print(
            f"[CAR_AUTO_V2] Itens elegíveis ({hoje.strftime('%d/%m/%Y %H:%M:%S')}): {len(elegiveis)}"
        )
        if not elegiveis:
            return

        res = processar_envios_automaticos_service(
            ver_todos=True,
            pausa_entre_itens=pausa_entre_itens,
            app=app,
            forcar=forcar,
        )
        print(
            f"[CAR_AUTO_V2] enviados={res.get('enviados')} "
            f"erros={len(res.get('erros') or [])} msg={res.get('mensagem')}"
        )
        if pausa_entre_itens > 0:
            time.sleep(pausa_entre_itens)


def main() -> int:
    forcar = "--forcar" in sys.argv
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "a+b") as lock_fp:
        if lock_fp.seek(0, os.SEEK_END) == 0:
            lock_fp.write(b"0")
            lock_fp.flush()
        if not _adquirir_lock(lock_fp):
            print("[CAR_AUTO_V2] Outra execução já está em andamento. Saindo.")
            return 0

        try:
            processar_envios_agendados(forcar=forcar)
            return 0
        finally:
            _liberar_lock(lock_fp)


if __name__ == "__main__":
    raise SystemExit(main())
