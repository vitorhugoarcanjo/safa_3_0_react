// frontend/src/features/auth/types.ts
////////////////////////////////////////////
// --- Tipos de autenticação e API ---
////////////////////////////////////////////

export interface UsuarioSessao {
  id: number;
  login_id: string;
  name: string;
  tipo: string;
  acesso_car_automatico: number;
  ativo?: boolean;
}

export interface RespostaApi<T = unknown> {
  success: boolean;
  message?: string;
  error?: string;
  data?: T;
}

export interface LoginPayload {
  login_id: string;
  password_hash: string;
}

export interface ResultadoLogin {
  ok: boolean;
  message: string;
}