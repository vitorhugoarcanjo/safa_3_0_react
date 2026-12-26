# backend/routes/auditoria/service.py
"""Regras de negócio e permissões da auditoria."""

from datetime import datetime
import json
from typing import Any

from backend.routes.auditoria.formatters import formatar_registro_auditoria
from backend.routes.auditoria.queries import (
    buscar_registros_auditoria_geral,
    buscar_ultimas_consultas_modulo,
    buscar_usuarios_permitidos_auditoria,
    inserir_auditoria,
)
from backend.utils.database.db_validacion import with_retry

############################################
# --- Registro de auditoria ---
############################################


def _montar_detalhes_json(
    *,
    detalhes: dict[str, Any] | str | None,
    car_estadual: str | None = None,
    car_federal: str | None = None,
    cnpjcpf: str | None = None,
    fazenda_destino: str | None = None,
    qtd_calculos_distancia: int = 0,
    qtd_trabalho_escravo: int = 0,
) -> str | None:
    if isinstance(detalhes, str):
        texto = detalhes.strip()
        return texto or None

    payload: dict[str, Any] = dict(detalhes) if isinstance(detalhes, dict) else {}

    campos_legados: dict[str, Any] = {
        "car_estadual": car_estadual,
        "car_federal": car_federal,
        "cnpjcpf": cnpjcpf,
        "fazenda_destino": fazenda_destino,
        "qtd_calculos_distancia": qtd_calculos_distancia or None,
        "qtd_trabalho_escravo": qtd_trabalho_escravo or None,
    }
    for chave, valor in campos_legados.items():
        if valor is not None and valor != "" and chave not in payload:
            payload[chave] = valor

    if not payload:
        return None

    return json.dumps(payload, ensure_ascii=False)


def registrar_auditoria(
    *,
    user_id: int | None,
    modulo: str,
    acao: str = "EVENTO",
    detalhes: dict[str, Any] | str | None = None,
    car_estadual: str | None = None,
    car_federal: str | None = None,
    cnpjcpf: str | None = None,
    fazenda_destino: str | None = None,
    qtd_calculos_distancia: int = 0,
    qtd_trabalho_escravo: int = 0,
    status_geral: str = "OK",
    ip_address: str | None = None,
    user_agent: str | None = None,
    timestamp: str | None = None,
) -> None:
    """Registra evento de auditoria com retry contra lock do SQLite."""
    data_hora = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    detalhes_serializado = _montar_detalhes_json(
        detalhes=detalhes,
        car_estadual=car_estadual,
        car_federal=car_federal,
        cnpjcpf=cnpjcpf,
        fazenda_destino=fazenda_destino,
        qtd_calculos_distancia=qtd_calculos_distancia,
        qtd_trabalho_escravo=qtd_trabalho_escravo,
    )

    def _gravar() -> None:
        inserir_auditoria(
            user_id=user_id,
            modulo=modulo,
            acao=acao,
            status_geral=status_geral,
            detalhes_json=detalhes_serializado,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=data_hora,
        )

    with_retry(_gravar)


############################################
# --- Consulta por módulo ---
############################################


def listar_ultimas_consultas_modulo(
    *,
    modulo: str,
    user_id: int | None = None,
    limite: int = 8,
    status_geral_in: tuple[str, ...] | None = None,
) -> list[dict[str, Any]]:
    """Retorna as últimas consultas de um módulo limitadas com segurança."""
    limite_seguro = max(1, min(int(limite or 8), 50))
    return buscar_ultimas_consultas_modulo(
        modulo=modulo,
        user_id=user_id,
        limite=limite_seguro,
        status_geral_in=status_geral_in,
    )


############################################
# --- Consulta geral (master e gerente) ---
############################################


def listar_usuarios_permitidos_auditoria(
    *,
    user_id: int,
    user_tipo: str,
) -> list[dict[str, Any]]:
    """Lista usuários visíveis para filtro conforme o perfil."""
    return buscar_usuarios_permitidos_auditoria(
        user_id=user_id,
        user_tipo=user_tipo,
    )


def listar_auditoria_geral(
    *,
    user_id: int,
    user_tipo: str,
    filtro_modulo: str | None = None,
    filtro_user_id: int | None = None,
    busca: str | None = None,
    limite: int = 200,
    somente_consultas: bool = False,
) -> dict[str, Any]:
    """Aplica regras de acesso de master e gerente e retorna registros formatados + usuários."""
    tipo = (user_tipo or "").strip().lower()
    if tipo not in {"master", "gerente"}:
        raise PermissionError("Acesso negado à auditoria geral.")

    usuarios_permitidos = listar_usuarios_permitidos_auditoria(
        user_id=user_id,
        user_tipo=tipo,
    )
    ids_permitidos: list[int] | None = None
    if tipo == "gerente":
        ids_permitidos = [int(u["id"]) for u in usuarios_permitidos]
        if filtro_user_id is not None and int(filtro_user_id) not in ids_permitidos:
            return {"registros": [], "usuarios": usuarios_permitidos}

    limite_seguro = max(1, min(int(limite or 200), 1000))
    registros_brutos = buscar_registros_auditoria_geral(
        ids_permitidos=ids_permitidos,
        filtro_modulo=filtro_modulo,
        filtro_user_id=filtro_user_id,
        busca=busca,
        limite=limite_seguro,
        somente_consultas=somente_consultas,
    )
    registros = [formatar_registro_auditoria(r) for r in registros_brutos]

    return {
        "registros": registros,
        "usuarios": usuarios_permitidos,
    }