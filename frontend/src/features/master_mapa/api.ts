// frontend/src/features/master_mapa/api.ts
import type {
  ModuleMapResponse,
  RegenerarMapaResponse,
  RespostaApiMapaModulos,
} from "./types";

export type {
  BackendRouteInfo,
  ModuleDocInfo,
  ModuleMapItem,
  ModuleMapMeta,
  ModuleMapResponse,
  RegenerarMapaResponse,
} from "./types";

const BASE_URL = "/api/master/mapa-modulos";

async function lerJsonSeguro<T>(resposta: Response): Promise<T> {
  return (await resposta.json().catch(() => ({}))) as T;
}

export async function buscarMapaModulos(
  signal?: AbortSignal
): Promise<ModuleMapResponse> {
  const resposta = await fetch(BASE_URL, {
    method: "GET",
    credentials: "include",
    signal,
  });

  const dados =
    await lerJsonSeguro<RespostaApiMapaModulos<ModuleMapResponse>>(resposta);

  if (!resposta.ok || dados.ok === false || !dados.data) {
    throw new Error(
      dados.error ||
        dados.message ||
        `Falha ao carregar o mapa de módulos (${resposta.status}).`
    );
  }

  return dados.data;
}

export async function regenerarMapaModulos(
  signal?: AbortSignal
): Promise<RegenerarMapaResponse> {
  const resposta = await fetch(`${BASE_URL}/regenerar`, {
    method: "POST",
    credentials: "include",
    signal,
  });

  const dados =
    await lerJsonSeguro<RespostaApiMapaModulos<RegenerarMapaResponse>>(resposta);

  if (!resposta.ok || dados.ok === false || !dados.data) {
    throw new Error(
      dados.error ||
        dados.message ||
        `Falha ao regenerar o mapa de módulos (${resposta.status}).`
    );
  }

  return dados.data;
}