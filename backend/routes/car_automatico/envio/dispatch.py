# backend/routes/car_automatico/envio/dispatch.py
"""Disparo de e-mail e agendamento automático do CAR Automático."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import logging
import os
import threading
import time
from typing import Any

from backend.routes.auditoria.service import registrar_auditoria
from backend.routes.car_automatico.email import enviar_email_car_automatico
from backend.routes.car_automatico.envio.relatorios import (
    ResultadoRelatoriosCar,
    _contexto_flask,
    formatar_resumo_monitoramento_texto,
    gerar_relatorios_car,
    obter_data_envio_atual,
    renderizar_template_monitoramento_email,
)
from backend.routes.car_automatico.queries import (
    atualizar_status_execucao_car_db,
    buscar_car_por_id_db,
    obter_configuracao_usuario_db,
)

logger = logging.getLogger(__name__)

_SCHEDULER_LOCK = threading.Lock()
_SCHEDULER_STARTED = False

_ROTULOS_CONSULTA: dict[str, str] = {
    "boi_na_linha": "Boi na Linha",
    "protocolo_primi": "Protocolo PRIMI",
    "monitoramento": "Monitoramento",
}


def _to_int(val: Any) -> int | None:
    try:
        return int(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def _auditar(
    *,
    acao: str,
    usuario_id: Any,
    nome_usuario: str,
    car_estadual: str = "",
    detalhes: dict[str, Any] | None = None,
    status_geral: str = "OK",
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    try:
        payload = dict(detalhes or {})
        if nome_usuario and "nome_usuario" not in payload:
            payload["nome_usuario"] = nome_usuario
        registrar_auditoria(
            user_id=_to_int(usuario_id),
            modulo="car_automatico",
            acao=acao,
            detalhes=payload,
            car_estadual=car_estadual or None,
            status_geral=status_geral,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    except Exception as exc:
        logger.warning("Falha ao registrar auditoria (%s): %s", acao, exc)


def _resolver_destinatarios(car: dict[str, Any], dono_id: Any) -> str:
    destinatarios = (car.get("email_destino") or "").strip()
    if destinatarios:
        return destinatarios
    cfg = obter_configuracao_usuario_db(dono_id) or {}
    return (cfg.get("email_padrao") or "").strip()


def _enviar_com_html_opcional(
    *,
    usuario_id: Any,
    destinatarios: str,
    assunto: str,
    corpo_texto: str,
    corpo_html: str | None,
    anexos: list[tuple[str, bytes, str]],
) -> tuple[bool, str]:
    try:
        return enviar_email_car_automatico(
            usuario_id=usuario_id,
            destinatarios_raw=destinatarios,
            assunto=assunto,
            corpo_texto=corpo_texto,
            corpo_html=corpo_html,
            anexos=anexos,
        )
    except TypeError:
        return enviar_email_car_automatico(
            usuario_id=usuario_id,
            destinatarios_raw=destinatarios,
            assunto=assunto,
            corpo_texto=corpo_texto,
            anexos=anexos,
        )


def _formatar_consultas(consultas: list[str]) -> str:
    if not consultas:
        return ""
    formatadas = [
        _ROTULOS_CONSULTA.get(c, c.replace("_", " ").title()) for c in consultas
    ]
    return ", ".join(formatadas)


def _montar_assunto_consolidado(data_envio: str, qtd_cars: int) -> str:
    if qtd_cars <= 1:
        return f"SAFA - Relatório CAR ({data_envio})"
    return f"SAFA - Monitoramento e Relatórios CAR ({data_envio}) - {qtd_cars} CARs"


def _bloco_falhas_texto(avisos: list[str]) -> list[str]:
    if not avisos:
        return []
    return [
        "",
        "⚠️ CARs / Relatórios não gerados:",
        *(f"  • {aviso}" for aviso in avisos),
    ]


def _bloco_falhas_html(avisos: list[str]) -> str:
    if not avisos:
        return ""
    itens_html = "".join(
        f'<li style="margin-bottom: 4px; color: #991b1b;">{aviso}</li>'
        for aviso in avisos
    )
    return (
        '<div style="margin-top: 16px; padding: 12px 16px; background: #fef2f2; '
        'border: 1px solid #fecaca; border-radius: 8px; font-size: 12px;">'
        '<strong style="color: #b91c1c; display: block; margin-bottom: 6px;">'
        "⚠️ CARs / Relatórios não gerados:"
        "</strong>"
        f'<ul style="margin: 0; padding-left: 18px;">{itens_html}</ul>'
        "</div>"
    )


def _montar_corpo_texto_consolidado(
    *,
    entradas: list[tuple[dict[str, Any], ResultadoRelatoriosCar]],
    itens_monitoramento: list[dict[str, Any]],
    anexos: list[tuple[str, bytes, str]],
    avisos: list[str],
    data_envio: str,
) -> str:
    partes = [
        "Olá,",
        "",
        f"Segue o consolidado de processamento de CARs em {data_envio}:",
        "",
    ]

    for car, rel in entradas:
        car_est = car.get("car_estadual") or car.get("car_federal") or "CAR"
        car_fed = car.get("car_federal") or ""
        nome_prop = (car.get("nome_proprietario") or "").strip()
        ident = f"CAR {car_est}"
        if car_fed and car_fed != car_est:
            ident += f" | Federal: {car_fed}"
        if nome_prop:
            ident += f" — {nome_prop}"

        consultas_fmt = _formatar_consultas(rel.consultas_executadas)
        if consultas_fmt:
            partes.append(f"• {ident} ({consultas_fmt})")
        else:
            partes.append(f"• {ident}")

    if anexos:
        partes.extend(
            [
                "",
                "📎 Anexos PDF:",
                *(f"  - {nome}" for nome, _, _ in anexos),
            ]
        )

    if itens_monitoramento:
        partes.extend(
            ["", formatar_resumo_monitoramento_texto(itens_monitoramento)]
        )

    partes.extend(_bloco_falhas_texto(avisos))
    partes.extend(["", "—", "Enviado automaticamente pelo SAFA."])
    return "\n".join(partes)


def _montar_corpo_html_consolidado(
    *,
    itens_monitoramento: list[dict[str, Any]],
    avisos: list[str],
    data_envio: str,
    app: Any = None,
) -> str | None:
    if not itens_monitoramento and not avisos:
        return None

    falhas_html = _bloco_falhas_html(avisos)
    if itens_monitoramento:
        html_mon = renderizar_template_monitoramento_email(
            itens_monitoramento, app=app
        )
        if html_mon:
            if not falhas_html:
                return html_mon
            if "</div>\n</div>" in html_mon:
                return html_mon.replace(
                    "</div>\n</div>", f"{falhas_html}\n    </div>\n</div>", 1
                )
            return f"{html_mon}{falhas_html}"
        return falhas_html or None

    return (
        '<div style="font-family: Arial, sans-serif; color: #1e293b; '
        'max-width: 960px; margin: 16px auto 0;">'
        '<div style="background: #0b2a45; color: #ffffff; padding: 18px; '
        'border-radius: 10px 10px 0 0; text-align: center;">'
        f'<h2 style="margin: 0; font-size: 18px;">📊 Consolidado CARs ({data_envio})</h2>'
        "</div>"
        '<div style="background: #f8fafc; padding: 18px; border: 1px solid #e2e8f0; '
        'border-top: none; border-radius: 0 0 10px 10px;">'
        f"{falhas_html}"
        "</div>"
        "</div>"
    )


def _despachar_grupo_cars(
    *,
    dono_id: Any,
    destinatarios: str,
    entradas: list[tuple[dict[str, Any], ResultadoRelatoriosCar]],
    usuario_id: Any,
    nome_usuario: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
    app: Any = None,
) -> dict[str, int | list[str] | list[dict[str, Any]]]:
    enviados_grupo = 0
    erros_grupo: list[str] = []
    itens_grupo: list[dict[str, Any]] = []
    anexos_grupo: list[tuple[str, bytes, str]] = []
    avisos_grupo: list[str] = []
    entradas_validas: list[tuple[dict[str, Any], ResultadoRelatoriosCar]] = []

    for car, rel in entradas:
        car_id = int(car["id"])
        car_estadual = car.get("car_estadual") or ""

        if rel.houve_consulta:
            atualizar_status_execucao_car_db(
                car_id=car_id,
                status_envio=car.get("status_envio") or "pendente",
                mensagem=f"Consultas executadas: {', '.join(rel.consultas_executadas)}",
                marcou_consulta=True,
            )

        esperava_pdf = (
            int(car.get("consultar_tela_3") or 0) == 1
            or int(car.get("consultar_primi") or 0) == 1
        )
        if esperava_pdf and not rel.anexos and not rel.itens_monitoramento:
            msg_falha = "Nenhum PDF foi gerado para envio: " + (
                " | ".join(rel.avisos)
                if rel.avisos
                else "falha na geração dos anexos."
            )
            atualizar_status_execucao_car_db(
                car_id=car_id,
                status_envio="erro",
                mensagem=msg_falha,
                marcou_envio=False,
            )
            erros_grupo.append(msg_falha)
            _auditar(
                acao="executar_envio_car",
                usuario_id=usuario_id,
                nome_usuario=nome_usuario,
                car_estadual=car_estadual,
                detalhes={
                    "id": car_id,
                    "ok": False,
                    "consultas": rel.consultas_executadas,
                    "avisos": rel.avisos,
                },
                status_geral="ERRO",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            continue

        entradas_validas.append((car, rel))
        anexos_grupo.extend(rel.anexos)
        itens_grupo.extend(rel.itens_monitoramento)
        avisos_grupo.extend(rel.avisos)

    if not entradas_validas:
        return {
            "enviados": enviados_grupo,
            "erros": erros_grupo,
            "itens_monitoramento": itens_grupo,
        }

    data_envio = obter_data_envio_atual(com_hora=True)
    assunto = _montar_assunto_consolidado(data_envio, len(entradas_validas))
    corpo_texto = _montar_corpo_texto_consolidado(
        entradas=entradas_validas,
        itens_monitoramento=itens_grupo,
        anexos=anexos_grupo,
        avisos=avisos_grupo,
        data_envio=data_envio,
    )
    corpo_html = _montar_corpo_html_consolidado(
        itens_monitoramento=itens_grupo,
        avisos=avisos_grupo,
        data_envio=data_envio,
        app=app,
    )

    enviado_ok, msg_smtp = _enviar_com_html_opcional(
        usuario_id=dono_id,
        destinatarios=destinatarios,
        assunto=assunto,
        corpo_texto=corpo_texto,
        corpo_html=corpo_html,
        anexos=anexos_grupo,
    )

    for car, rel in entradas_validas:
        car_id = int(car["id"])
        car_estadual = car.get("car_estadual") or ""
        msg_final = (
            f"{msg_smtp} (Avisos: {'; '.join(rel.avisos)})" if rel.avisos else msg_smtp
        )
        novo_status = "enviado" if enviado_ok else "erro"
        atualizar_status_execucao_car_db(
            car_id=car_id,
            status_envio=novo_status,
            mensagem=msg_final,
            marcou_envio=enviado_ok,
        )
        if enviado_ok:
            enviados_grupo += 1
        else:
            erros_grupo.append(msg_final)

        _auditar(
            acao="executar_envio_car",
            usuario_id=usuario_id,
            nome_usuario=nome_usuario,
            car_estadual=car_estadual,
            detalhes={
                "id": car_id,
                "ok": enviado_ok,
                "consolidado_cars": len(entradas_validas),
                "consultas": rel.consultas_executadas,
                "avisos": rel.avisos,
            },
            status_geral="OK" if enviado_ok else "ERRO",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    return {
        "enviados": enviados_grupo,
        "erros": erros_grupo,
        "itens_monitoramento": itens_grupo,
    }


def executar_envio_car(
    *,
    car_id: int,
    usuario_id: Any,
    nome_usuario: str,
    ver_todos: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
    app: Any = None,
) -> dict[str, Any]:
    car = buscar_car_por_id_db(
        car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos
    )
    if not car:
        return {
            "ok": False,
            "erro": "CAR não encontrado.",
            "mensagem": "CAR não encontrado.",
        }

    dono_id = car["usuario_id"]
    destinatarios = _resolver_destinatarios(car, dono_id)
    rel = gerar_relatorios_car(car=car, nome_usuario=nome_usuario, app=app)

    res_grupo = _despachar_grupo_cars(
        dono_id=dono_id,
        destinatarios=destinatarios,
        entradas=[(car, rel)],
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        ip_address=ip_address,
        user_agent=user_agent,
        app=app,
    )

    erros = list(res_grupo["erros"])
    enviados = int(res_grupo["enviados"])
    ok = enviados > 0 and not erros
    msg = erros[0] if erros else f"E-mail enviado para {destinatarios}."

    return {
        "ok": ok,
        "id": car_id,
        "status_envio": "enviado" if ok else "erro",
        "mensagem": msg,
        "itens_monitoramento": rel.itens_monitoramento,
        "erro": None if ok else msg,
    }


def executar_envio_lote_cars(
    *,
    ids: list[int],
    usuario_id: Any,
    nome_usuario: str,
    ver_todos: bool = False,
    pausa_entre_itens: float = 0.05,
    ip_address: str | None = None,
    user_agent: str | None = None,
    app: Any = None,
) -> dict[str, Any]:
    enviados = 0
    erros: list[str] = []
    itens_lote_monitoramento: list[dict[str, Any]] = []
    grupos: dict[
        tuple[Any, str], list[tuple[dict[str, Any], ResultadoRelatoriosCar]]
    ] = defaultdict(list)

    for car_id in ids:
        car = buscar_car_por_id_db(
            car_id=car_id, usuario_id=usuario_id, ver_todos=ver_todos
        )
        if not car:
            erros.append(f"CAR ID {car_id} não encontrado.")
            continue

        dono_id = car["usuario_id"]
        destinatarios = _resolver_destinatarios(car, dono_id)
        chave_destino = (
            dono_id,
            ", ".join(
                sorted(
                    p.strip().lower()
                    for p in destinatarios.replace(";", ",").split(",")
                    if p.strip()
                )
            ),
        )
        rel = gerar_relatorios_car(car=car, nome_usuario=nome_usuario, app=app)
        grupos[chave_destino].append((car, rel))

        if pausa_entre_itens > 0:
            time.sleep(pausa_entre_itens)

    for (dono_id, _), entradas in grupos.items():
        destinatarios = _resolver_destinatarios(entradas[0][0], dono_id)
        res_grupo = _despachar_grupo_cars(
            dono_id=dono_id,
            destinatarios=destinatarios,
            entradas=entradas,
            usuario_id=usuario_id,
            nome_usuario=nome_usuario,
            ip_address=ip_address,
            user_agent=user_agent,
            app=app,
        )
        enviados += int(res_grupo["enviados"])
        erros.extend(list(res_grupo["erros"]))
        itens_lote_monitoramento.extend(list(res_grupo["itens_monitoramento"]))

    monitoramento_html = renderizar_template_monitoramento_email(
        itens_lote_monitoramento, app=app
    )
    monitoramento_texto = formatar_resumo_monitoramento_texto(itens_lote_monitoramento)

    _auditar(
        acao="executar_envio_lote_car",
        usuario_id=usuario_id,
        nome_usuario=nome_usuario,
        detalhes={
            "total": len(ids),
            "grupos": len(grupos),
            "enviados": enviados,
            "erros": len(erros),
            "itens_monitoramento": len(itens_lote_monitoramento),
        },
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return {
        "ok": len(ids) == 0 or enviados > 0 or len(erros) == 0,
        "total": len(ids),
        "enviados": enviados,
        "erros": erros,
        "itens_monitoramento": itens_lote_monitoramento,
        "monitoramento_html": monitoramento_html,
        "monitoramento_texto": monitoramento_texto,
        "mensagem": f"{enviados} de {len(ids)} CAR(s) enviado(s).",
    }


def deve_rodar_hoje(
    frequencia: str | None,
    dia_envio: int | None,
    hoje: datetime,
    forcar: bool = False,
) -> bool:
    """Aplica as regras de calendário do V1, com as extensões da tela V2."""
    if forcar:
        return True
    freq = str(frequencia or "semanal").strip().lower()
    if freq in ("", "semanal"):
        # V1: envio semanal na segunda-feira (weekday 0), independente de dia_envio.
        return hoje.weekday() == 0
    if freq == "quinzenal":
        return hoje.day in (1, 15)
    if freq == "mensal":
        return hoje.day == 1
    if freq == "diario":
        return True
    if freq == "personalizado":
        try:
            alvo = int(dia_envio or 0)
        except (TypeError, ValueError):
            return False
        return 1 <= alvo <= 31 and hoje.day == alvo
    return False


def _car_elegivel_envio_automatico(car: dict[str, Any], agora: datetime) -> bool:
    """Mantido para testes pontuais; a seleção real usa a config do usuário."""
    if int(car.get("ativo") or 0) != 1:
        return False
    return deve_rodar_hoje(
        str(car.get("frequencia_envio") or "semanal"),
        int(car.get("dia_envio") or 0),
        agora,
        False,
    )


def listar_ids_elegiveis_envio_automatico(
    *,
    agora: datetime | None = None,
    forcar: bool = False,
    usuario_id: Any = None,
    ver_todos: bool = True,
) -> list[int]:
    """Seleciona CARs como o V1: ativo=1, config do usuário com enviar_auto=1."""
    from backend.utils.database.db_validacion import get_db_connection

    hoje = agora or datetime.now()
    uid = _to_int(usuario_id)

    with get_db_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_envio_automatico'"
            )
            if cur.fetchone() is None:
                return []
            cur.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_auto_configuracoes'"
            )
            if cur.fetchone() is None:
                return []

            sql = """
                SELECT c.id, cfg.frequencia_envio, cfg.dia_envio
                FROM car_envio_automatico c
                JOIN car_auto_configuracoes cfg
                  ON cfg.id = (
                      SELECT MIN(x.id)
                      FROM car_auto_configuracoes x
                      WHERE x.usuario_id = c.usuario_id
                  )
                WHERE COALESCE(c.ativo, 1) = 1
                  AND COALESCE(cfg.enviar_auto, 1) = 1
            """
            params: list[Any] = []
            if not ver_todos and uid is not None:
                sql += " AND c.usuario_id = ?"
                params.append(uid)
            sql += " ORDER BY c.id ASC"
            cur.execute(sql, params)
            rows = cur.fetchall()
        finally:
            cur.close()

    elegiveis: list[int] = []
    for row in rows:
        car_id = int(row[0])
        if deve_rodar_hoje(row[1], row[2], hoje, forcar):
            elegiveis.append(car_id)
    return elegiveis


def processar_envios_automaticos_service(
    *,
    usuario_id: Any = None,
    ver_todos: bool = True,
    pausa_entre_itens: float = 0.05,
    app: Any = None,
    forcar: bool = False,
) -> dict[str, Any]:
    with _contexto_flask(app):
        agora = datetime.now()
        elegiveis = listar_ids_elegiveis_envio_automatico(
            agora=agora,
            forcar=forcar,
            usuario_id=usuario_id,
            ver_todos=ver_todos,
        )
        if not elegiveis:
            return {
                "ok": True,
                "total": 0,
                "enviados": 0,
                "erros": [],
                "mensagem": "Nenhum CAR elegível para envio automático no momento.",
            }
        return executar_envio_lote_cars(
            ids=elegiveis,
            usuario_id=usuario_id if usuario_id is not None else 0,
            nome_usuario="scheduler_car_automatico",
            ver_todos=True,
            pausa_entre_itens=pausa_entre_itens,
            app=app,
        )


def iniciar_scheduler_car_automatico(
    intervalo_segundos: int = 3600, app: Any = None
) -> None:
    global _SCHEDULER_STARTED
    werkzeug_main = os.environ.get("WERKZEUG_RUN_MAIN")
    if werkzeug_main is not None and werkzeug_main != "true":
        return

    with _SCHEDULER_LOCK:
        if _SCHEDULER_STARTED:
            return
        _SCHEDULER_STARTED = True

        def _loop() -> None:
            while True:
                try:
                    processar_envios_automaticos_service(ver_todos=True, app=app)
                except Exception as exc:
                    logger.exception(
                        "Erro no loop do scheduler CAR Automático: %s", exc
                    )
                time.sleep(max(10, int(intervalo_segundos)))

        threading.Thread(
            target=_loop, name="CarAutomaticoScheduler", daemon=True
        ).start()