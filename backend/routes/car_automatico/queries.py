# backend/routes/car_automatico/queries.py
"""Consultas SQLite para o módulo CAR Automático (v2)."""

from __future__ import annotations

import json
import logging
import sqlite3
from typing import Any

from backend.utils.database.db_validacion import get_db_connection, with_retry

logger = logging.getLogger(__name__)


def _obter_colunas_tabela(conn: sqlite3.Connection, tabela: str) -> set[str]:
    cur = conn.cursor()
    cur.execute(f'PRAGMA table_info("{tabela}")')
    return {str(row[1]) for row in cur.fetchall() if len(row) > 1 and row[1]}


def _obter_colunas_car(conn: sqlite3.Connection) -> set[str]:
    return _obter_colunas_tabela(conn, "car_envio_automatico")


def _obter_colunas_smtp(conn: sqlite3.Connection) -> set[str]:
    return _obter_colunas_tabela(conn, "smtp_config")


def _obter_colunas_cfg(conn: sqlite3.Connection) -> set[str]:
    return _obter_colunas_tabela(conn, "car_auto_configuracoes")


def _rows_to_dicts(cursor: sqlite3.Cursor, rows: list[Any]) -> list[dict[str, Any]]:
    colunas = [col[0] for col in (cursor.description or [])]
    return [dict(zip(colunas, row)) for row in rows]


def _to_int_or_none(valor: Any) -> int | None:
    if valor is None or str(valor).strip() == "":
        return None
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _select_colunas_car(cols: set[str]) -> str:
    candidatas = [
        "id",
        "usuario_id",
        "car_estadual",
        "car_federal",
        "nome_proprietario",
        "email_destino",
        "consultar_tela_3",
        "consultar_primi",
        "consultar_monitoramento",
        "frequencia_envio",
        "dia_envio",
        "enviar_auto",
        "ativo",
        "ultima_consulta",
        "ultimo_envio",
        "status_envio",
        "ultima_mensagem",
        "ultimo_status",
        "criado_em",
        "atualizado_em",
    ]
    selecionadas = [c for c in candidatas if c in cols]
    return ", ".join(selecionadas) if selecionadas else "*"


def _limpar_dependencias_fk_car(
    cur: sqlite3.Cursor,
    *,
    ids_alvo: list[int],
    tabela_pai: str = "car_envio_automatico",
) -> dict[str, int]:
    """Remove registros filhos que referenciam tabela_pai(id) dentro da mesma transação."""
    if not ids_alvo:
        return {}

    removidos_por_tabela: dict[str, int] = {}
    placeholders = ", ".join("?" for _ in ids_alvo)

    cur.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )
    tabelas = [
        str(r[0]) for r in cur.fetchall() if r and r[0] and str(r[0]) != tabela_pai
    ]

    for tabela in tabelas:
        cur.execute(f'PRAGMA foreign_key_list("{tabela}")')
        fks = cur.fetchall()
        for fk in fks:
            ref_table = str(fk[2] or "").strip().lower()
            col_from = str(fk[3] or "").strip()
            col_to = str(fk[4] or "id").strip()
            if ref_table != tabela_pai.lower() or not col_from:
                continue

            if col_to == "id":
                cur.execute(
                    f'DELETE FROM "{tabela}" WHERE "{col_from}" IN ({placeholders})',
                    ids_alvo,
                )
            else:
                cur.execute(
                    f"""
                    DELETE FROM "{tabela}"
                    WHERE "{col_from}" IN (
                        SELECT "{col_to}" FROM "{tabela_pai}" WHERE id IN ({placeholders})
                    )
                    """,
                    ids_alvo,
                )

            if cur.rowcount > 0:
                removidos_por_tabela[tabela] = (
                    removidos_por_tabela.get(tabela, 0) + int(cur.rowcount)
                )

    return removidos_por_tabela


def listar_cars_db(
    *,
    usuario_id: Any = None,
    ver_todos: bool = False,
    busca: str | None = None,
    status: str | None = None,
    status_envio: str | None = None,
) -> list[dict[str, Any]]:
    """Lista registros de car_envio_automatico aplicando filtros."""
    with get_db_connection() as conn:
        cols = _obter_colunas_car(conn)
        where: list[str] = []
        params: list[Any] = []

        uid = _to_int_or_none(usuario_id)
        if not ver_todos and uid is not None and "usuario_id" in cols:
            where.append("usuario_id = ?")
            params.append(uid)

        status_norm = (status or "ativo").strip().lower()
        if "ativo" in cols:
            if status_norm == "ativo":
                where.append("COALESCE(ativo, 1) = 1")
            elif status_norm == "inativo":
                where.append("COALESCE(ativo, 1) = 0")

        envio_norm = (status_envio or "").strip().lower()
        if envio_norm in ("pendente", "enviado", "erro") and "status_envio" in cols:
            where.append("LOWER(COALESCE(status_envio, 'pendente')) = ?")
            params.append(envio_norm)

        busca_limpa = (busca or "").strip()
        if busca_limpa:
            like = f"%{busca_limpa}%"
            campos_busca = [
                c
                for c in (
                    "car_estadual",
                    "car_federal",
                    "nome_proprietario",
                    "email_destino",
                )
                if c in cols
            ]
            if campos_busca:
                expr = " OR ".join(f"COALESCE({c}, '') LIKE ?" for c in campos_busca)
                where.append(f"({expr})")
                params.extend([like] * len(campos_busca))

        col_list = _select_colunas_car(cols)
        sql = f"SELECT {col_list} FROM car_envio_automatico"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC"

        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        return _rows_to_dicts(cur, rows)


def buscar_car_por_id_db(
    car_id: int,
    *,
    usuario_id: Any = None,
    ver_todos: bool = True,
) -> dict[str, Any] | None:
    """Busca um registro de car_envio_automatico pelo ID (respeitando dono quando não ver_todos)."""
    with get_db_connection() as conn:
        cols = _obter_colunas_car(conn)
        col_list = _select_colunas_car(cols)
        sql = f"SELECT {col_list} FROM car_envio_automatico WHERE id = ?"
        params: list[Any] = [int(car_id)]

        uid = _to_int_or_none(usuario_id)
        if not ver_todos and uid is not None and "usuario_id" in cols:
            sql += " AND usuario_id = ?"
            params.append(uid)

        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if not row:
            return None
        return _rows_to_dicts(cur, [row])[0]


def verificar_car_duplicado_db(
    *,
    car_estadual: str,
    car_federal: str | None = None,
    usuario_id: Any = None,
    ver_todos: bool = False,
    ignorar_id: int | None = None,
) -> bool:
    """Verifica se já existe CAR estadual ou federal cadastrado."""
    with get_db_connection() as conn:
        cols = _obter_colunas_car(conn)
        condicoes_car: list[str] = []
        params_car: list[Any] = []

        est_limpo = (car_estadual or "").strip().upper()
        fed_limpo = (car_federal or "").strip().upper()

        if est_limpo and "car_estadual" in cols:
            condicoes_car.append("UPPER(TRIM(COALESCE(car_estadual, ''))) = ?")
            params_car.append(est_limpo)
        if fed_limpo and "car_federal" in cols:
            condicoes_car.append("UPPER(TRIM(COALESCE(car_federal, ''))) = ?")
            params_car.append(fed_limpo)

        if not condicoes_car:
            return False

        sql = f"SELECT id FROM car_envio_automatico WHERE ({' OR '.join(condicoes_car)})"
        params: list[Any] = list(params_car)

        uid = _to_int_or_none(usuario_id)
        if not ver_todos and uid is not None and "usuario_id" in cols:
            sql += " AND usuario_id = ?"
            params.append(uid)

        if ignorar_id is not None:
            sql += " AND id != ?"
            params.append(int(ignorar_id))

        sql += " LIMIT 1"

        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchone() is not None


def inserir_car_db(
    *,
    usuario_id: Any = None,
    dados: dict[str, Any],
) -> int:
    """Insere um novo registro em car_envio_automatico e retorna o ID."""
    uid = _to_int_or_none(
        usuario_id if usuario_id is not None else dados.get("usuario_id")
    )

    def _op() -> int:
        with get_db_connection() as conn:
            cols = _obter_colunas_car(conn)
            valores_por_coluna: dict[str, Any] = {
                "usuario_id": uid,
                "car_estadual": dados.get("car_estadual"),
                "car_federal": dados.get("car_federal"),
                "nome_proprietario": dados.get("nome_proprietario"),
                "email_destino": dados.get("email_destino"),
                "consultar_tela_3": int(dados.get("consultar_tela_3", 1)),
                "consultar_primi": int(dados.get("consultar_primi", 0)),
                "consultar_monitoramento": int(dados.get("consultar_monitoramento", 0)),
                "frequencia_envio": dados.get("frequencia_envio", "semanal"),
                "dia_envio": int(dados.get("dia_envio", 0)),
                "enviar_auto": int(dados.get("enviar_auto", 1)),
                "ativo": int(dados.get("ativo", 1)),
                "status_envio": dados.get("status_envio", "pendente"),
            }

            colunas_insert = [c for c in valores_por_coluna if c in cols]
            placeholders = ["?"] * len(colunas_insert)
            params: list[Any] = [valores_por_coluna[c] for c in colunas_insert]

            if "criado_em" in cols:
                colunas_insert.append("criado_em")
                placeholders.append("datetime('now', 'localtime')")
            if "atualizado_em" in cols:
                colunas_insert.append("atualizado_em")
                placeholders.append("datetime('now', 'localtime')")

            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO car_envio_automatico ({', '.join(colunas_insert)}) VALUES ({', '.join(placeholders)})",
                params,
            )
            conn.commit()
            return int(cur.lastrowid)

    return with_retry(_op)


def atualizar_car_db(car_id: int, dados: dict[str, Any]) -> bool:
    """Atualiza um registro existente de car_envio_automatico."""
    campos_permitidos = [
        "car_estadual",
        "car_federal",
        "nome_proprietario",
        "email_destino",
        "consultar_tela_3",
        "consultar_primi",
        "consultar_monitoramento",
        "frequencia_envio",
        "dia_envio",
        "enviar_auto",
        "ativo",
        "status_envio",
        "ultima_mensagem",
    ]

    def _op() -> bool:
        with get_db_connection() as conn:
            cols = _obter_colunas_car(conn)
            sets: list[str] = []
            params: list[Any] = []

            for campo in campos_permitidos:
                if campo in dados and campo in cols:
                    sets.append(f"{campo} = ?")
                    params.append(dados[campo])

            if not sets:
                return False

            if "atualizado_em" in cols:
                sets.append("atualizado_em = datetime('now', 'localtime')")
            params.append(int(car_id))

            cur = conn.cursor()
            cur.execute(
                f"UPDATE car_envio_automatico SET {', '.join(sets)} WHERE id = ?",
                params,
            )
            conn.commit()
            return cur.rowcount > 0

    return with_retry(_op)


def alternar_ativo_car_db(
    car_id: int,
    *,
    ativo: int | bool | None = None,
    novo_ativo: int | bool | None = None,
) -> dict[str, Any] | None:
    """Define ou alterna o status ativo (1/0) de um CAR e retorna o registro atualizado."""
    alvo_param = ativo if ativo is not None else novo_ativo

    def _op() -> dict[str, Any] | None:
        with get_db_connection() as conn:
            cols = _obter_colunas_car(conn)
            cur = conn.cursor()
            cur.execute(
                "SELECT ativo FROM car_envio_automatico WHERE id = ?", (int(car_id),)
            )
            row = cur.fetchone()
            if not row:
                return None

            atual = int(row[0] if row[0] is not None else 1)
            if alvo_param is not None:
                alvo = 1 if bool(alvo_param) and str(alvo_param) != "0" else 0
            else:
                alvo = 0 if atual == 1 else 1

            sets = ["ativo = ?"]
            if "atualizado_em" in cols:
                sets.append("atualizado_em = datetime('now', 'localtime')")

            cur.execute(
                f"UPDATE car_envio_automatico SET {', '.join(sets)} WHERE id = ?",
                (alvo, int(car_id)),
            )
            conn.commit()
        return buscar_car_por_id_db(int(car_id), ver_todos=True)

    return with_retry(_op)


def alternar_lote_cars_db(
    *,
    ids: list[int],
    ativo: int,
    usuario_id: Any = None,
    ver_todos: bool = False,
) -> int:
    """Atualiza o status ativo (1 ou 0) para vários IDs e retorna a quantidade afetada."""
    ids_limpos = [int(i) for i in ids if str(i).isdigit()]
    if not ids_limpos:
        return 0

    def _op() -> int:
        with get_db_connection() as conn:
            cols = _obter_colunas_car(conn)
            placeholders = ", ".join("?" for _ in ids_limpos)
            sets = ["ativo = ?"]
            if "atualizado_em" in cols:
                sets.append("atualizado_em = datetime('now', 'localtime')")

            sql = f"UPDATE car_envio_automatico SET {', '.join(sets)} WHERE id IN ({placeholders})"
            params: list[Any] = [int(ativo), *ids_limpos]

            uid = _to_int_or_none(usuario_id)
            if not ver_todos and uid is not None and "usuario_id" in cols:
                sql += " AND usuario_id = ?"
                params.append(uid)

            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            return int(cur.rowcount)

    return with_retry(_op)


def excluir_car_db(car_id: int) -> bool:
    """Remove um registro de car_envio_automatico pelo ID limpando dependências FK."""
    alvo_id = int(car_id)

    def _op() -> bool:
        try:
            with get_db_connection() as conn:
                cur = conn.cursor()
                deps = _limpar_dependencias_fk_car(cur, ids_alvo=[alvo_id])
                cur.execute("DELETE FROM car_envio_automatico WHERE id = ?", (alvo_id,))
                conn.commit()
                if deps and cur.rowcount > 0:
                    logger.info(
                        "CAR id=%s excluído após limpar dependências FK: %s",
                        alvo_id,
                        deps,
                    )
                return cur.rowcount > 0
        except sqlite3.Error as exc:
            logger.exception("Erro SQLite ao excluir CAR id=%s: %s", alvo_id, exc)
            raise

    return with_retry(_op)


def excluir_lote_cars_db(
    *,
    ids: list[int],
    usuario_id: Any = None,
    ver_todos: bool = False,
) -> tuple[int, list[int]]:
    """Remove vários registros pelos IDs e retorna (quantidade_excluidos, ids_removidos)."""
    ids_limpos = [int(i) for i in ids if str(i).isdigit()]
    if not ids_limpos:
        return 0, []

    def _op() -> tuple[int, list[int]]:
        try:
            with get_db_connection() as conn:
                cols = _obter_colunas_car(conn)
                placeholders = ", ".join("?" for _ in ids_limpos)
                select_sql = (
                    f"SELECT id FROM car_envio_automatico WHERE id IN ({placeholders})"
                )
                params_select: list[Any] = list(ids_limpos)

                uid = _to_int_or_none(usuario_id)
                restringir_dono = not ver_todos and uid is not None and "usuario_id" in cols
                if restringir_dono:
                    select_sql += " AND usuario_id = ?"
                    params_select.append(uid)

                cur = conn.cursor()
                cur.execute(select_sql, params_select)
                ids_elegiveis = [int(r[0]) for r in cur.fetchall()]
                if not ids_elegiveis:
                    return 0, []

                deps = _limpar_dependencias_fk_car(cur, ids_alvo=ids_elegiveis)

                placeholders_elegiveis = ", ".join("?" for _ in ids_elegiveis)
                delete_sql = (
                    f"DELETE FROM car_envio_automatico WHERE id IN ({placeholders_elegiveis})"
                )
                params_del: list[Any] = list(ids_elegiveis)
                if restringir_dono:
                    delete_sql += " AND usuario_id = ?"
                    params_del.append(uid)

                cur.execute(delete_sql, params_del)
                conn.commit()
                qtd = int(cur.rowcount)
                if deps and qtd > 0:
                    logger.info(
                        "Exclusão em lote (%s CARs) limpou dependências FK: %s",
                        qtd,
                        deps,
                    )
                return qtd, ids_elegiveis[:qtd] if qtd < len(ids_elegiveis) else ids_elegiveis
        except sqlite3.Error as exc:
            logger.exception(
                "Erro SQLite ao excluir lote de CARs ids=%s usuario_id=%s: %s",
                ids_limpos,
                usuario_id,
                exc,
            )
            raise

    return with_retry(_op)


def atualizar_status_execucao_car_db(
    car_id: int,
    *,
    status_envio: str,
    ultima_mensagem: str | None = None,
    mensagem: str | None = None,
    marcar_consulta: bool | None = None,
    marcou_consulta: bool | None = None,
    marcar_envio: bool | None = None,
    marcou_envio: bool | None = None,
) -> None:
    """Atualiza campos de execução (consulta, envio, status_envio, ultima_mensagem)."""
    texto_msg = ultima_mensagem if ultima_mensagem is not None else (mensagem or "")
    deve_marcar_consulta = (
        marcar_consulta if marcar_consulta is not None else bool(marcou_consulta)
    )
    deve_marcar_envio = (
        marcar_envio if marcar_envio is not None else bool(marcou_envio)
    )

    def _op() -> None:
        with get_db_connection() as conn:
            cols = _obter_colunas_car(conn)
            sets: list[str] = []
            params: list[Any] = []

            if "status_envio" in cols:
                sets.append("status_envio = ?")
                params.append(status_envio)
            if "ultima_mensagem" in cols:
                sets.append("ultima_mensagem = ?")
                params.append(texto_msg)
            if "ultimo_status" in cols:
                sets.append("ultimo_status = ?")
                params.append(texto_msg)
            if deve_marcar_consulta and "ultima_consulta" in cols:
                sets.append("ultima_consulta = datetime('now', 'localtime')")
            if deve_marcar_envio and "ultimo_envio" in cols:
                sets.append("ultimo_envio = datetime('now', 'localtime')")
            if "atualizado_em" in cols:
                sets.append("atualizado_em = datetime('now', 'localtime')")

            if not sets:
                return

            params.append(int(car_id))
            cur = conn.cursor()
            cur.execute(
                f"UPDATE car_envio_automatico SET {', '.join(sets)} WHERE id = ?",
                params,
            )

            cur.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='car_envio_automatico_log'"
            )
            deve_registrar_log = deve_marcar_envio or (
                status_envio == "erro" and not deve_marcar_consulta
            )
            if cur.fetchone() is not None and deve_registrar_log:
                cur.execute(
                    "SELECT usuario_id FROM car_envio_automatico WHERE id = ?",
                    (int(car_id),),
                )
                dono = cur.fetchone()
                usuario_log = int(dono[0]) if dono and dono[0] is not None else None
                cur.execute("PRAGMA table_info(car_envio_automatico_log)")
                cols_log = {str(r[1]) for r in cur.fetchall()}
                if "usuario_id" in cols_log:
                    cur.execute(
                        """
                        INSERT INTO car_envio_automatico_log
                        (car_envio_automatico_id, usuario_id, data_envio, status, mensagem)
                        VALUES (?, ?, datetime('now', 'localtime'), ?, ?)
                        """,
                        (int(car_id), usuario_log, status_envio, texto_msg),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO car_envio_automatico_log
                        (car_envio_automatico_id, data_envio, status, mensagem)
                        VALUES (?, datetime('now', 'localtime'), ?, ?)
                        """,
                        (int(car_id), status_envio, texto_msg),
                    )

            conn.commit()

    with_retry(_op)


def obter_smtp_db(_usuario_id: Any = None) -> dict[str, Any]:
    """Retorna os dados da tabela smtp_config para envio de e-mail."""
    with get_db_connection() as conn:
        cols = _obter_colunas_smtp(conn)
        cur = conn.cursor()
        cur.execute("SELECT * FROM smtp_config ORDER BY id ASC LIMIT 1")
        row = cur.fetchone()
        if not row:
            return {
                "server": "smtp.gmail.com",
                "port": 587,
                "email": "",
                "password": "",
                "enabled": 1,
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "smtp_email": "",
                "smtp_password": "",
                "smtp_enabled": 1,
            }
        raw = _rows_to_dicts(cur, [row])[0]
        server = raw.get("server") or raw.get("smtp_server") or "smtp.gmail.com"
        port = int(raw.get("port") or raw.get("smtp_port") or 587)
        email = raw.get("email") or raw.get("smtp_email") or ""
        password = raw.get("password") or raw.get("smtp_password") or ""
        enabled_raw = raw.get("enabled") if "enabled" in cols else raw.get("smtp_enabled")
        enabled = int(enabled_raw if enabled_raw is not None else 1)

        return {
            **raw,
            "server": server,
            "port": port,
            "email": email,
            "password": password,
            "enabled": enabled,
            "smtp_server": server,
            "smtp_port": port,
            "smtp_email": email,
            "smtp_password": password,
            "smtp_enabled": enabled,
        }


def salvar_smtp_db(
    *,
    usuario_id: Any = None,
    smtp_server: str | None = None,
    smtp_port: int | None = None,
    smtp_email: str | None = None,
    smtp_password: str | None = None,
    smtp_enabled: int | bool | None = None,
) -> dict[str, Any]:
    """Salva ou atualiza smtp_config preservando senha existente quando vazia."""
    uid = _to_int_or_none(usuario_id)
    atual = obter_smtp_db(uid)
    senha_atual = atual.get("password") or atual.get("smtp_password") or ""

    if smtp_password is None or str(smtp_password).strip() == "":
        senha_final = senha_atual
    else:
        senha_final = str(smtp_password)

    host_final = (
        str(smtp_server).strip()
        if smtp_server is not None and str(smtp_server).strip() != ""
        else (atual.get("server") or "smtp.gmail.com")
    )
    porta_final = (
        int(smtp_port) if smtp_port is not None else int(atual.get("port") or 587)
    )
    email_final = (
        str(smtp_email).strip().lower()
        if smtp_email is not None
        else (atual.get("email") or "")
    )
    enabled_final = (
        1
        if (
            smtp_enabled is not None
            and bool(smtp_enabled)
            and str(smtp_enabled) != "0"
        )
        else (
            0
            if smtp_enabled is not None
            else int(atual.get("enabled") if atual.get("enabled") is not None else 1)
        )
    )

    def _op() -> None:
        with get_db_connection() as conn:
            cols = _obter_colunas_smtp(conn)
            valores_por_coluna: dict[str, Any] = {
                "usuario_id": uid,
                "server": host_final,
                "port": porta_final,
                "email": email_final,
                "password": senha_final,
                "from_email": email_final,
                "enabled": enabled_final,
                "smtp_server": host_final,
                "smtp_port": porta_final,
                "smtp_email": email_final,
                "smtp_password": senha_final,
                "smtp_enabled": enabled_final,
            }

            cur = conn.cursor()
            cur.execute("SELECT id FROM smtp_config ORDER BY id ASC LIMIT 1")
            row_smtp = cur.fetchone()
            if row_smtp:
                sets = [
                    f"{c} = ?"
                    for c in valores_por_coluna
                    if c in cols and c != "usuario_id"
                ]
                params = [
                    valores_por_coluna[c]
                    for c in valores_por_coluna
                    if c in cols and c != "usuario_id"
                ]
                if "atualizado_em" in cols:
                    sets.append("atualizado_em = datetime('now', 'localtime')")
                params.append(int(row_smtp[0]))
                cur.execute(
                    f"UPDATE smtp_config SET {', '.join(sets)} WHERE id = ?", params
                )
            else:
                colunas_insert = [c for c in valores_por_coluna if c in cols]
                placeholders = ["?"] * len(colunas_insert)
                params = [valores_por_coluna[c] for c in colunas_insert]
                if "criado_em" in cols:
                    colunas_insert.append("criado_em")
                    placeholders.append("datetime('now', 'localtime')")
                if "atualizado_em" in cols:
                    colunas_insert.append("atualizado_em")
                    placeholders.append("datetime('now', 'localtime')")
                cur.execute(
                    f"INSERT INTO smtp_config ({', '.join(colunas_insert)}) VALUES ({', '.join(placeholders)})",
                    params,
                )
            conn.commit()

    with_retry(_op)
    return obter_smtp_db(uid)


def obter_configuracao_usuario_db(usuario_id: Any = None) -> dict[str, Any]:
    """Retorna configurações gerais de car_auto_configuracoes."""
    uid = _to_int_or_none(usuario_id)
    with get_db_connection() as conn:
        cols = _obter_colunas_cfg(conn)
        cur = conn.cursor()
        if uid is not None and "usuario_id" in cols:
            cur.execute(
                "SELECT * FROM car_auto_configuracoes WHERE usuario_id = ? ORDER BY id ASC LIMIT 1",
                (uid,),
            )
            row_cfg = cur.fetchone()
        else:
            cur.execute("SELECT * FROM car_auto_configuracoes ORDER BY id ASC LIMIT 1")
            row_cfg = cur.fetchone()

        if not row_cfg:
            return {
                "id": 1,
                "usuario_id": uid,
                "email_padrao": "",
                "frequencia_envio": "semanal",
                "dia_envio": 0,
                "enviar_auto": 1,
                "criado_em": None,
                "atualizado_em": None,
            }
        cfg = _rows_to_dicts(cur, [row_cfg])[0]
        return {
            **cfg,
            "usuario_id": (
                cfg.get("usuario_id") if cfg.get("usuario_id") is not None else uid
            ),
            "email_padrao": cfg.get("email_padrao") or "",
            "frequencia_envio": cfg.get("frequencia_envio") or "semanal",
            "dia_envio": int(
                cfg.get("dia_envio") if cfg.get("dia_envio") is not None else 0
            ),
            "enviar_auto": int(
                cfg.get("enviar_auto") if cfg.get("enviar_auto") is not None else 1
            ),
        }


def salvar_configuracao_usuario_db(
    usuario_id: Any,
    dados: dict[str, Any],
) -> dict[str, Any]:
    """Salva ou atualiza car_auto_configuracoes."""
    uid = _to_int_or_none(usuario_id)
    email_padrao = str(dados.get("email_padrao") or "").strip()
    frequencia_envio = str(dados.get("frequencia_envio") or "semanal").strip()
    dia_envio = int(dados.get("dia_envio", 0) or 0)
    enviar_auto = int(dados.get("enviar_auto", 1))

    def _op() -> None:
        with get_db_connection() as conn:
            cols = _obter_colunas_cfg(conn)
            valores_por_coluna: dict[str, Any] = {
                "usuario_id": uid,
                "email_padrao": email_padrao,
                "frequencia_envio": frequencia_envio,
                "dia_envio": dia_envio,
                "enviar_auto": enviar_auto,
            }

            cur = conn.cursor()
            if uid is not None and "usuario_id" in cols:
                cur.execute(
                    "SELECT id FROM car_auto_configuracoes WHERE usuario_id = ? ORDER BY id ASC LIMIT 1",
                    (uid,),
                )
            else:
                cur.execute("SELECT id FROM car_auto_configuracoes ORDER BY id ASC LIMIT 1")
            row_cfg = cur.fetchone()

            if row_cfg:
                sets = [
                    f"{c} = ?"
                    for c in valores_por_coluna
                    if c in cols and c != "usuario_id"
                ]
                params = [
                    valores_por_coluna[c]
                    for c in valores_por_coluna
                    if c in cols and c != "usuario_id"
                ]
                if "atualizado_em" in cols:
                    sets.append("atualizado_em = datetime('now', 'localtime')")
                params.append(int(row_cfg[0]))
                cur.execute(
                    f"UPDATE car_auto_configuracoes SET {', '.join(sets)} WHERE id = ?",
                    params,
                )
            else:
                colunas_insert = [c for c in valores_por_coluna if c in cols]
                placeholders = ["?"] * len(colunas_insert)
                params = [valores_por_coluna[c] for c in colunas_insert]
                if "criado_em" in cols:
                    colunas_insert.append("criado_em")
                    placeholders.append("datetime('now', 'localtime')")
                if "atualizado_em" in cols:
                    colunas_insert.append("atualizado_em")
                    placeholders.append("datetime('now', 'localtime')")
                cur.execute(
                    f"INSERT INTO car_auto_configuracoes ({', '.join(colunas_insert)}) VALUES ({', '.join(placeholders)})",
                    params,
                )
            conn.commit()

    with_retry(_op)
    return obter_configuracao_usuario_db(usuario_id)


def serializar_detalhes_auditoria(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)