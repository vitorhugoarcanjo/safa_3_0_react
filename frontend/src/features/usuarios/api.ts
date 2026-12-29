// frontend\src\features\usuarios\api.ts
import type {
  CriarUsuarioPayload,
  EditarUsuarioPayload,
  ListarUsuariosResponse,
  MutacaoUsuarioResponse,
} from "./types";

const BASE_URL = "/api/usuarios";

async function parseJsonSafe<T>(res: Response): Promise<T> {
  try {
    return (await res.json()) as T;
  } catch {
    return { ok: false, error: "Resposta inválida do servidor." } as T;
  }
}

export async function listarUsuarios(params?: {
  tipo?: string;
  busca?: string;
  carAuto?: string;
  status?: string;
  presenca?: string;
}): Promise<ListarUsuariosResponse> {
  const search = new URLSearchParams();
  if (params?.tipo) search.set("tipo", params.tipo);
  if (params?.busca) search.set("busca", params.busca);
  if (params?.carAuto) search.set("car_auto", params.carAuto);
  if (params?.status) search.set("status", params.status);
  if (params?.presenca) search.set("presenca", params.presenca);

  const query = search.toString() ? `/?${search.toString()}` : "/";
  const res = await fetch(`${BASE_URL}${query}`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
  });

  const data = await parseJsonSafe<ListarUsuariosResponse>(res);
  if (!res.ok && data.ok !== false) {
    return { ok: false, error: data.error || `Erro HTTP ${res.status}` };
  }
  return data;
}

export async function criarUsuario(
  payload: CriarUsuarioPayload
): Promise<MutacaoUsuarioResponse> {
  const res = await fetch(`${BASE_URL}/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await parseJsonSafe<MutacaoUsuarioResponse>(res);
  if (!res.ok && data.ok !== false) {
    return { ok: false, error: data.error || `Erro HTTP ${res.status}` };
  }
  return data;
}

export async function editarUsuario(
  userId: number,
  payload: EditarUsuarioPayload
): Promise<MutacaoUsuarioResponse> {
  const res = await fetch(`${BASE_URL}/${userId}`, {
    method: "PUT",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await parseJsonSafe<MutacaoUsuarioResponse>(res);
  if (!res.ok && data.ok !== false) {
    return { ok: false, error: data.error || `Erro HTTP ${res.status}` };
  }
  return data;
}

export async function excluirUsuario(
  userId: number
): Promise<MutacaoUsuarioResponse> {
  const res = await fetch(`${BASE_URL}/${userId}`, {
    method: "DELETE",
    credentials: "include",
    headers: { Accept: "application/json" },
  });

  const data = await parseJsonSafe<MutacaoUsuarioResponse>(res);
  if (!res.ok && data.ok !== false) {
    return { ok: false, error: data.error || `Erro HTTP ${res.status}` };
  }
  return data;
}

export async function reativarUsuario(
  userId: number
): Promise<MutacaoUsuarioResponse> {
  const res = await fetch(`${BASE_URL}/${userId}/reativar`, {
    method: "PATCH",
    credentials: "include",
    headers: { Accept: "application/json" },
  });

  const data = await parseJsonSafe<MutacaoUsuarioResponse>(res);
  if (!res.ok && data.ok !== false) {
    return { ok: false, error: data.error || `Erro HTTP ${res.status}` };
  }
  return data;
}