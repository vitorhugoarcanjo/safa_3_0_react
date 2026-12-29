from flask import has_request_context, request
import sqlite3
from typing import Any, Mapping
from werkzeug.security import generate_password_hash
from backend.routes.auditoria.service import registrar_auditoria
from .formatters import formatar_usuario
from .permissions import (
    can_delete_target,
    can_edit,
    can_edit_target,
    is_master,
    resolve_create_role,
    resolve_update_role,
)
from .queries import (
    atualizar_usuario_query,
    buscar_usuario_por_id,
    contar_usuarios_online_query,
    inativar_usuario_query,
    existe_login_ou_nome,
    inserir_usuario_query,
    listar_usuarios_query,
    reativar_usuario_query,
)
from .validators import (
    normalizar_acesso_car,
    normalizar_filtro_presenca,
    validar_criacao_usuario,
    validar_edicao_usuario,
)

CAMPOS_AUDITAVEIS = (
    "name",
    "email",
    "telefone",
    "endereco",
    "tipo",
    "acesso_car_automatico",
    "ativo",
)


def _extrair_contexto_http() -> tuple[str | None, str | None]:
    if not has_request_context():
        return None, None
    forwarded = (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    ip = forwarded or request.remote_addr
    user_agent = (request.headers.get("User-Agent") or "").strip() or None
    return ip, user_agent


def _snapshot_usuario(registro: Mapping[str, Any] | sqlite3.Row) -> dict[str, Any]:
    dados = dict(registro)
    return {
        "name": str(dados.get("name") or "").strip(),
        "email": str(dados.get("email") or "").strip(),
        "telefone": str(dados.get("telefone") or "").strip(),
        "endereco": str(dados.get("endereco") or "").strip(),
        "tipo": str(dados.get("tipo") or "").strip().lower(),
        "acesso_car_automatico": bool(dados.get("acesso_car_automatico")),
        "ativo": bool(dados.get("ativo")),
    }


def _calcular_alteracoes(
    antes: Mapping[str, Any],
    depois: Mapping[str, Any],
    *,
    senha_alterada: bool = False,
) -> dict[str, dict[str, Any]]:
    alteracoes: dict[str, dict[str, Any]] = {}
    for campo in CAMPOS_AUDITAVEIS:
        val_antes = antes.get(campo)
        val_depois = depois.get(campo)
        if val_antes != val_depois:
            alteracoes[campo] = {
                "antes": val_antes,
                "depois": val_depois,
            }
    if senha_alterada:
        alteracoes["password"] = {
            "antes": "***",
            "depois": "*** (alterada)",
        }
    return alteracoes


def _registrar_evento_usuario(
    *,
    actor: Mapping[str, Any] | None,
    evento: str,
    alvo_id: int | str | None = None,
    alvo_login: str | None = None,
    alvo_nome: str | None = None,
    antes: Mapping[str, Any] | None = None,
    depois: Mapping[str, Any] | None = None,
    alteracoes: Mapping[str, Any] | None = None,
) -> None:
    actor_id_raw = actor.get("id") if actor else None
    try:
        actor_id = int(actor_id_raw) if actor_id_raw is not None else None
    except (TypeError, ValueError):
        actor_id = None

    ip_address, user_agent = _extrair_contexto_http()

    detalhes: dict[str, Any] = {}
    if alvo_id is not None:
        detalhes["alvo_id"] = alvo_id
    if alvo_login and str(alvo_login).strip():
        detalhes["alvo_login"] = str(alvo_login).strip()
    if alvo_nome and str(alvo_nome).strip():
        detalhes["alvo_nome"] = str(alvo_nome).strip()
    if antes is not None:
        detalhes["antes"] = dict(antes)
    if depois is not None:
        detalhes["depois"] = dict(depois)
    if alteracoes is not None:
        detalhes["alteracoes"] = dict(alteracoes)

    try:
        registrar_auditoria(
            user_id=actor_id,
            modulo="config_usuarios",
            acao=evento,
            status_geral=evento,
            detalhes=detalhes or None,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    except Exception:
        # Falha no log de auditoria não deve interromper a operação principal de usuários.
        pass


def listar_usuarios_service(
    actor: Mapping[str, Any] | None,
    filtro_tipo: str = "",
    busca: str = "",
    car_auto: str = "",
    status: str = "ativo",
    presenca: str = "",
) -> tuple[dict[str, Any], int]:
    if not can_edit(actor):
        return {"ok": False, "error": "Acesso negado: permissão insuficiente."}, 403

    presenca_limpa = normalizar_filtro_presenca(presenca)

    try:
        rows = listar_usuarios_query(
            actor_role=str(actor.get("tipo")),
            filtro_tipo=filtro_tipo,
            busca=busca,
            car_auto=car_auto,
            status=status,
            presenca=presenca_limpa,
        )
        usuarios = [formatar_usuario(r) for r in rows]
        total_online = contar_usuarios_online_query(
            actor_role=str(actor.get("tipo")),
            filtro_tipo=filtro_tipo,
            busca=busca,
            car_auto=car_auto,
            status=status,
            presenca=presenca_limpa,
        )
        return {
            "ok": True,
            "usuarios": usuarios,
            "total_online": total_online,
            "pode_criar": can_edit(actor),
            "pode_excluir": can_delete_target(actor),
            "pode_alterar_tipo": is_master(actor),
        }, 200
    except sqlite3.Error as e:
        return {"ok": False, "error": f"Erro no banco de dados: {str(e)}"}, 500


def criar_usuario_service(
    actor: Mapping[str, Any] | None,
    data: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], int]:
    if not can_edit(actor):
        return {"ok": False, "error": "Acesso negado: permissão insuficiente."}, 403

    payload = data or {}
    valido, msg_erro = validar_criacao_usuario(payload)
    if not valido:
        return {"ok": False, "error": msg_erro}, 400

    login_id = str(payload.get("login_id")).strip()
    name = str(payload.get("name")).strip()
    password = str(payload.get("password"))
    tipo_solicitado = str(payload.get("tipo")).strip().lower()
    tipo_final = resolve_create_role(actor, tipo_solicitado)

    email = (payload.get("email") or "").strip() or None
    telefone = (payload.get("telefone") or "").strip() or None
    endereco = (payload.get("endereco") or "").strip() or None
    acesso_car = normalizar_acesso_car(payload.get("acesso_car_automatico"))

    try:
        if existe_login_ou_nome(login_id, name):
            return {
                "ok": False,
                "error": "login_id ou nome de usuário já está em uso.",
            }, 409

        novo_id = inserir_usuario_query(
            {
                "login_id": login_id,
                "name": name,
                "password_hash": generate_password_hash(password),
                "tipo": tipo_final,
                "email": email,
                "telefone": telefone,
                "endereco": endereco,
                "acesso_car_automatico": acesso_car,
                "ativo": 1,
            }
        )
        criado = buscar_usuario_por_id(novo_id)
        depois_snap = {
            "name": name,
            "email": email or "",
            "telefone": telefone or "",
            "endereco": endereco or "",
            "tipo": tipo_final,
            "acesso_car_automatico": bool(acesso_car),
            "ativo": True,
        }
        _registrar_evento_usuario(
            actor=actor,
            evento="USUARIO_CRIADO",
            alvo_id=novo_id,
            alvo_login=login_id,
            alvo_nome=name,
            depois=depois_snap,
        )
        return {
            "ok": True,
            "message": f'Usuário "{login_id}" cadastrado com sucesso!',
            "usuario": formatar_usuario(criado),
        }, 201
    except sqlite3.IntegrityError:
        return {"ok": False, "error": "login_id ou nome de usuário já está em uso."}, 409
    except sqlite3.Error as e:
        return {"ok": False, "error": f"Erro no banco de dados: {str(e)}"}, 500


def editar_usuario_service(
    actor: Mapping[str, Any] | None,
    user_id: int,
    data: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], int]:
    if not can_edit(actor):
        return {"ok": False, "error": "Acesso negado: permissão insuficiente."}, 403

    atual = buscar_usuario_por_id(user_id)
    if not atual:
        return {"ok": False, "error": "Usuário não encontrado."}, 404

    tipo_alvo = str(atual["tipo"])
    if not can_edit_target(actor, tipo_alvo):
        return {
            "ok": False,
            "error": "Você não tem permissão para editar usuários Master ou Gerente.",
        }, 403

    payload = data or {}
    valido, msg_erro = validar_edicao_usuario(payload)
    if not valido:
        return {"ok": False, "error": msg_erro}, 400

    antes_snap = _snapshot_usuario(atual)

    name = (
        str(payload.get("name")).strip()
        if "name" in payload and payload.get("name") is not None
        else str(atual["name"])
    )
    email = (
        str(payload.get("email")).strip()
        if "email" in payload and payload.get("email") is not None
        else atual["email"]
    )
    telefone = (
        str(payload.get("telefone")).strip()
        if "telefone" in payload and payload.get("telefone") is not None
        else atual["telefone"]
    )
    endereco = (
        str(payload.get("endereco")).strip()
        if "endereco" in payload and payload.get("endereco") is not None
        else atual["endereco"]
    )
    acesso_car = (
        normalizar_acesso_car(payload.get("acesso_car_automatico"))
        if "acesso_car_automatico" in payload
        else normalizar_acesso_car(atual["acesso_car_automatico"])
    )

    tipo_solicitado = (
        str(payload.get("tipo")).strip().lower()
        if "tipo" in payload and payload.get("tipo")
        else None
    )
    tipo_final = resolve_update_role(actor, tipo_alvo, tipo_solicitado)

    senha_nova = str(payload.get("password") or "").strip()
    password_hash = generate_password_hash(senha_nova) if senha_nova else None
    ativo_atual = 1 if bool(atual["ativo"]) else 0

    try:
        atualizou = atualizar_usuario_query(
            user_id=user_id,
            dados={
                "name": name,
                "email": email or None,
                "telefone": telefone or None,
                "endereco": endereco or None,
                "tipo": tipo_final,
                "acesso_car_automatico": acesso_car,
                "password_hash": password_hash,
                "ativo": ativo_atual,
            },
        )
        if not atualizou:
            return {"ok": False, "error": "Usuário não encontrado."}, 404

        atualizado = buscar_usuario_por_id(user_id)
        depois_snap = _snapshot_usuario(atualizado) if atualizado else {
            "name": name,
            "email": str(email or "").strip(),
            "telefone": str(telefone or "").strip(),
            "endereco": str(endereco or "").strip(),
            "tipo": tipo_final,
            "acesso_car_automatico": bool(acesso_car),
            "ativo": bool(ativo_atual),
        }
        alteracoes = _calcular_alteracoes(
            antes_snap,
            depois_snap,
            senha_alterada=bool(password_hash),
        )

        _registrar_evento_usuario(
            actor=actor,
            evento="USUARIO_EDITADO",
            alvo_id=user_id,
            alvo_login=str(atual["login_id"] or ""),
            alvo_nome=depois_snap["name"],
            antes=antes_snap,
            depois=depois_snap,
            alteracoes=alteracoes,
        )
        return {
            "ok": True,
            "message": "Usuário atualizado com sucesso.",
            "usuario": formatar_usuario(atualizado),
        }, 200
    except sqlite3.IntegrityError:
        return {"ok": False, "error": "Nome ou e-mail já estão em uso."}, 409
    except sqlite3.Error as e:
        return {"ok": False, "error": f"Erro no banco de dados: {str(e)}"}, 500


def excluir_usuario_service(
    actor: Mapping[str, Any] | None,
    user_id: int,
) -> tuple[dict[str, Any], int]:
    if not can_edit(actor):
        return {"ok": False, "error": "Acesso negado: permissão insuficiente."}, 403

    if not can_delete_target(actor):
        return {
            "ok": False,
            "error": "Apenas usuários Master podem inativar cadastros.",
        }, 403

    atual = buscar_usuario_por_id(user_id)
    if not atual:
        return {"ok": False, "error": "Usuário não encontrado."}, 404

    actor_id = actor.get("id")
    actor_login = str(actor.get("login_id") or "").strip().lower()
    alvo_login = str(atual["login_id"] or "").strip().lower()

    if (actor_id is not None and str(actor_id) == str(atual["id"])) or (
        actor_login and actor_login == alvo_login
    ):
        return {
            "ok": False,
            "error": "Você não pode inativar o seu próprio usuário enquanto está logado.",
        }, 400

    antes_snap = _snapshot_usuario(atual)
    depois_snap = {**antes_snap, "ativo": False}

    try:
        inativou = inativar_usuario_query(user_id)
        if not inativou:
            return {"ok": False, "error": "Usuário não encontrado."}, 404
        _registrar_evento_usuario(
            actor=actor,
            evento="USUARIO_INATIVADO",
            alvo_id=user_id,
            alvo_login=str(atual["login_id"] or ""),
            alvo_nome=str(atual["name"] or ""),
            antes=antes_snap,
            depois=depois_snap,
            alteracoes={"ativo": {"antes": True, "depois": False}},
        )
        return {"ok": True, "message": "Usuário inativado com sucesso!"}, 200
    except sqlite3.Error as e:
        return {"ok": False, "error": f"Erro no banco de dados: {str(e)}"}, 500


def reativar_usuario_service(
    actor: Mapping[str, Any] | None,
    user_id: int,
) -> tuple[dict[str, Any], int]:
    if not can_edit(actor):
        return {"ok": False, "error": "Acesso negado: permissão insuficiente."}, 403

    if not can_delete_target(actor):
        return {
            "ok": False,
            "error": "Apenas usuários Master podem reativar cadastros.",
        }, 403

    atual = buscar_usuario_por_id(user_id)
    if not atual:
        return {"ok": False, "error": "Usuário não encontrado."}, 404

    antes_snap = _snapshot_usuario(atual)
    depois_snap = {**antes_snap, "ativo": True}

    try:
        reativou = reativar_usuario_query(user_id)
        if not reativou:
            return {"ok": False, "error": "Usuário não encontrado."}, 404
        _registrar_evento_usuario(
            actor=actor,
            evento="USUARIO_REATIVADO",
            alvo_id=user_id,
            alvo_login=str(atual["login_id"] or ""),
            alvo_nome=str(atual["name"] or ""),
            antes=antes_snap,
            depois=depois_snap,
            alteracoes={"ativo": {"antes": False, "depois": True}},
        )
        return {"ok": True, "message": "Usuário reativado com sucesso!"}, 200
    except sqlite3.Error as e:
        return {"ok": False, "error": f"Erro no banco de dados: {str(e)}"}, 500