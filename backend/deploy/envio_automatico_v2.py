# deploy/envio_automatico_v2.py
#!/usr/bin/env python3
"""Runner agendado do CAR Automático (v2) com lock de processo e respiro em lote."""

from __future__ import annotations

from datetime import datetime
import fcntl
import os
from pathlib import Path
import sys
import time

# backend/deploy/<arquivo> → sobe até a raiz do projeto (safapf_3).
RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)

from backend.app import create_app  # noqa: E402
from backend.models.car_automatico import TABELA_CAR_ENVIO_AUTOMATICO  # noqa: E402
from backend.routes.car_automatico.service import executar_envio_car  # noqa: E402
from backend.utils.database.db_validacion import get_db_connection, with_retry  # noqa: E402

LOCK_FILE = Path("/tmp/safa_car_automatico_v2.lock")


def _deve_rodar_hoje(frequencia: str, dia_envio: int, hoje: datetime, forcar: bool) -> bool:
    if forcar:
        return True
    freq = (frequencia or "semanal").strip().lower()
    if freq == "diario":
        return True
    if freq == "semanal":
        # 6 = domingo (alinhado ao seletor Semanal (Domingo) do modalConfig)
        alvo = int(dia_envio) % 7 if dia_envio else 6
        return hoje.weekday() == alvo
    if freq == "quinzenal":
        return hoje.day in (1, 15)
    if freq == "mensal":
        alvo_dia = int(dia_envio or 1)
        return hoje.day == (alvo_dia if 1 <= alvo_dia <= 28 else 1)
    return False


def _buscar_ids_elegiveis(hoje: datetime, forcar: bool) -> list[dict]:
    def _executar() -> list[dict]:
        with get_db_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute(
                    f"""
                    SELECT id, usuario_id, frequencia_envio, dia_envio, enviar_auto
                    FROM {TABELA_CAR_ENVIO_AUTOMATICO}
                    WHERE COALESCE(ativo, 1) = 1
                      AND COALESCE(enviar_auto, 1) = 1
                    ORDER BY id ASC
                    """
                )
                return [dict(r) for r in cur.fetchall()]
            finally:
                cur.close()

    rows = with_retry(_executar) or []
    return [
        r
        for r in rows
        if _deve_rodar_hoje(
            str(r.get("frequencia_envio") or "semanal"),
            int(r.get("dia_envio") or 0),
            hoje,
            forcar,
        )
    ]


def processar_envios_agendados(*, forcar: bool = False, pausa_entre_itens: float = 0.05) -> None:
    app = create_app()
    hoje = datetime.now()

    with app.app_context():
        elegiveis = _buscar_ids_elegiveis(hoje, forcar=forcar)
        print(f"[CAR_AUTO_V2] Itens elegíveis ({hoje.strftime('%d/%m/%Y %H:%M:%S')}): {len(elegiveis)}")

        for item in elegiveis:
            car_id = int(item["id"])
            uid = item["usuario_id"]
            res = executar_envio_car(
                car_id=car_id,
                usuario_id=uid,
                nome_usuario=f"cron_user_{uid}",
                ver_todos=True,
                ip_address="127.0.0.1",
                user_agent="car-automatico-cron-v2",
            )
            print(f"  - car_id={car_id} user_id={uid} ok={res.get('ok')} msg={res.get('mensagem')}")
            if pausa_entre_itens > 0:
                time.sleep(pausa_entre_itens)


def main() -> int:
    forcar = "--forcar" in sys.argv
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "w", encoding="utf-8") as lock_fp:
        try:
            fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[CAR_AUTO_V2] Outra execução já está em andamento. Saindo.")
            return 0

        try:
            processar_envios_agendados(forcar=forcar)
            return 0
        finally:
            fcntl.flock(lock_fp.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    raise SystemExit(main())