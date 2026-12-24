// frontend/src/types/auth.ts
////////////////////////////////////////////
// --- Tipos de autenticação e sessão ---
////////////////////////////////////////////

export interface UsuarioSessao {
  id: number;
  login_id: string;
  name: string;
  tipo: string;
  acesso_car_automatico: number;
}

export interface RespostaApi<T = unknown> {
  success: boolean;
  message?: string;
  error?: string;
  data?: T;
}