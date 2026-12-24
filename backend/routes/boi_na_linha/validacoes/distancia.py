"""Cálculo de distância mínima entre vértices (Haversine) e validação de pendências."""

import math
import sqlite3
from typing import Any

from backend.routes.boi_na_linha.configs import LIMITE_DISTANCIA_KM
from backend.routes.boi_na_linha.queries import (
    buscar_vertices_car,
    listar_calculos_distancia_db,
    salvar_calculo_distancia_db,
)
from backend.routes.boi_na_linha.relatorio.validacoes_camadas import (
    checar_pendencias_car,
    listar_pendencias,
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula distância em km entre duas coordenadas geográficas (Haversine)."""
    raio_terra_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return raio_terra_km * c


def _coordenadas_validas(
    vertices: list[tuple[Any, Any]],
) -> list[tuple[float, float]]:
    coords: list[tuple[float, float]] = []
    for lat_raw, lon_raw in vertices:
        try:
            coords.append((float(lat_raw), float(lon_raw)))
        except (TypeError, ValueError):
            continue
    return coords


def calcular_menor_distancia_vertices(
    cursor: sqlite3.Cursor,
    car_origem: str,
    car_destino: str,
) -> tuple[float | None, tuple[tuple[float, float], tuple[float, float]] | None]:
    """Calcula a menor distância em km entre quaisquer vértices dos dois CARs."""
    coords_origem = _coordenadas_validas(buscar_vertices_car(cursor, car_origem))
    coords_destino = _coordenadas_validas(buscar_vertices_car(cursor, car_destino))

    if not coords_origem or not coords_destino:
        return None, None

    menor_distancia = float("inf")
    melhor_par: tuple[tuple[float, float], tuple[float, float]] | None = None

    for lat1, lon1 in coords_origem:
        for lat2, lon2 in coords_destino:
            dist = haversine_km(lat1, lon1, lat2, lon2)
            if dist < menor_distancia:
                menor_distancia = dist
                melhor_par = ((lat1, lon1), (lat2, lon2))

    if menor_distancia == float("inf"):
        return None, None

    return menor_distancia, melhor_par


def listar_pendencias_destino(
    cursor: sqlite3.Cursor,
    car_destino: str,
) -> list[str]:
    """
    Lista as pendências do CAR destino usando as mesmas checagens da origem,
    exceto a validação de redução de área (que vale só para a origem).
    """
    mensagens = checar_pendencias_car(cursor, car_destino.strip().upper())
    return listar_pendencias(mensagens)


def destino_possui_pendencias(cursor: sqlite3.Cursor, car_destino: str) -> bool:
    """Verifica se o CAR destino tem alguma pendência."""
    return bool(listar_pendencias_destino(cursor, car_destino))


def avaliar_distancia_entre_fazendas(
    cursor: sqlite3.Cursor,
    car_origem: str,
    car_destino: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """
    Aplica a regra de distância (< LIMITE_DISTANCIA_KM exige verificação de pendências):
    - distância < limite E destino com pendências -> REPROVADO
    - distância < limite E destino sem pendências -> APROVADO
    - distância >= limite -> APROVADO (nem consulta pendências)
    """
    distancia_km, melhor_par = calcular_menor_distancia_vertices(
        cursor, car_origem, car_destino
    )
    if distancia_km is None:
        return (
            None,
            f"Não foi possível calcular distância entre '{car_origem}' e '{car_destino}'.",
        )

    if distancia_km < LIMITE_DISTANCIA_KM:
        pendencias = listar_pendencias_destino(cursor, car_destino)
        if pendencias:
            status = (
                f"✖ REPROVADO: CAR destino '{car_destino}' a {distancia_km:.2f} km "
                f"possui pendências: {', '.join(pendencias)}."
            )
            aprovado = False
        else:
            status = (
                f"✔ APROVADO: CAR destino '{car_destino}' a {distancia_km:.2f} km "
                "sem pendências."
            )
            aprovado = True
    else:
        status = (
            f"✔ APROVADO: CAR destino '{car_destino}' a {distancia_km:.2f} km "
            f"(acima de {LIMITE_DISTANCIA_KM:.0f} km)."
        )
        aprovado = True

    return {
        "origem": car_origem,
        "destino": car_destino,
        "distancia_km": round(distancia_km, 2),
        "status": status,
        "aprovado": aprovado,
        "vertices_utilizados": melhor_par,
    }, None


def processar_calculos_distancia(
    cursor_gpkg: sqlite3.Cursor,
    conn_validacao: sqlite3.Connection | None,
    *,
    user_id: Any,
    car_origem: str,
    fazendas_destino: list[str],
    modulo: str = "boi_na_linha",
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """
    Calcula e persiste novos destinos (quando há base de validação) e lista cálculos.
    Retorna (lista_calculos, alertas_exibicao, avisos_toast).
    """
    alertas: list[str] = []
    avisos_toast: list[str] = []
    avaliacoes_recentes: dict[str, dict[str, Any]] = {}

    if conn_validacao is not None and user_id and car_origem:
        for destino in fazendas_destino:
            resultado, erro_dist = avaliar_distancia_entre_fazendas(
                cursor_gpkg, car_origem, destino
            )
            if erro_dist or not resultado:
                alertas.append(erro_dist or f"Falha ao calcular distância para {destino}.")
                continue

            avaliacoes_recentes[destino] = resultado

            try:
                _, ja_existia = salvar_calculo_distancia_db(
                    conn_validacao,
                    user_id=user_id,
                    origem=car_origem,
                    destino=destino,
                    distancia_km=resultado["distancia_km"],
                    status=resultado["status"],
                    aprovado=resultado["aprovado"],
                    modulo=modulo,
                )
                if ja_existia:
                    avisos_toast.append(
                        f"Propriedade auxiliar '{destino}' já estava salva para este usuário; "
                        "cálculo atualizado sem duplicar."
                    )
            except sqlite3.Error as exc:
                alertas.append(f"Erro ao salvar distância para {destino}: {exc}")

    lista_calculos: list[dict[str, Any]] = []
    if conn_validacao is not None and user_id and car_origem:
        try:
            registros = listar_calculos_distancia_db(
                conn_validacao,
                user_id=user_id,
                origem=car_origem,
                modulo=modulo,
            )
            for row in registros:
                calc_id = row[0]
                origem_val = str(row[1])
                destino_val = str(row[2])
                dist_salva = row[3]
                incluir_val = row[4] if len(row) > 4 else 1
                status_salvo = row[5] if len(row) > 5 else None
                aprovado_salvo = row[6] if len(row) > 6 else 1

                if origem_val == car_origem and destino_val in avaliacoes_recentes:
                    avaliacao = avaliacoes_recentes[destino_val]
                    erro_aval = None
                else:
                    avaliacao, erro_aval = avaliar_distancia_entre_fazendas(
                        cursor_gpkg, origem_val, destino_val
                    )

                lista_calculos.append(
                    {
                        "id": calc_id,
                        "origem": origem_val,
                        "destino": destino_val,
                        "distancia_km": (
                            avaliacao["distancia_km"]
                            if avaliacao
                            else round(float(dist_salva or 0.0), 2)
                        ),
                        "incluir_no_relatorio": bool(incluir_val),
                        "status": (
                            avaliacao["status"]
                            if avaliacao
                            else (status_salvo or f"Erro na validação: {erro_aval}")
                        ),
                        "aprovado": (
                            bool(avaliacao["aprovado"])
                            if avaliacao
                            else bool(aprovado_salvo)
                        ),
                    }
                )
        except sqlite3.Error as exc:
            alertas.append(f"Erro ao listar cálculos de distância: {exc}")

    return lista_calculos, alertas, avisos_toast