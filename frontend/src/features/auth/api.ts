// frontend/src/features/auth/api.ts
////////////////////////////////////////////
// --- Chamadas da API de autenticação ---
////////////////////////////////////////////

import api from "../../services/api";
import type { LoginPayload, RespostaApi, UsuarioSessao } from "./types";

export async function solicitarLogin(
  payload: LoginPayload
): Promise<RespostaApi<{ user: UsuarioSessao }>> {
  const { data } = await api.post<RespostaApi<{ user: UsuarioSessao }>>(
    "/api/auth/login",
    payload
  );
  return data;
}

export async function solicitarLogout(): Promise<void> {
  await api.post("/api/auth/logout");
}

export async function consultarSessao(): Promise<
  RespostaApi<{ authenticated: boolean; user: UsuarioSessao | null }>
> {
  const { data } = await api.get<
    RespostaApi<{ authenticated: boolean; user: UsuarioSessao | null }>
  >("/api/auth/sessao");
  return data;
}

export async function solicitarHeartbeat(): Promise<RespostaApi<{ ok: boolean }>> {
  const { data } = await api.post<RespostaApi<{ ok: boolean }>>(
    "/api/auth/heartbeat"
  );
  return data;
}