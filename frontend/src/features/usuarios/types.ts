// frontend/src/features/usuarios/types.ts
export type TipoUsuario = "master" | "gerente" | "usuario";

export interface Usuario {
  id: number;
  login_id: string;
  name: string;
  email: string;
  telefone: string;
  endereco: string;
  tipo: TipoUsuario;
  acesso_car_automatico: boolean;
  ativo: boolean;
}

export interface CriarUsuarioPayload {
  login_id: string;
  name: string;
  password: string;
  tipo: TipoUsuario;
  email: string;
  telefone: string;
  endereco?: string;
  acesso_car_automatico?: boolean;
}

export interface EditarUsuarioPayload {
  name?: string;
  password?: string;
  tipo?: TipoUsuario;
  email?: string;
  telefone?: string;
  endereco?: string;
  acesso_car_automatico?: boolean;
}

export interface ListarUsuariosResponse {
  ok: boolean;
  usuarios?: Usuario[];
  pode_criar?: boolean;
  pode_excluir?: boolean;
  pode_alterar_tipo?: boolean;
  error?: string;
}

export interface MutacaoUsuarioResponse {
  ok: boolean;
  message?: string;
  usuario?: Usuario;
  error?: string;
}