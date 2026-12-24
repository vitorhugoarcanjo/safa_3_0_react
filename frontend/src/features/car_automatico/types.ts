// frontend/src/features/car_automatico/types.ts
export type FrequenciaEnvio =
  | "diario"
  | "semanal"
  | "quinzenal"
  | "mensal"
  | "personalizado";

export type StatusEnvio = "pendente" | "enviado" | "erro";

export interface CarAutomaticoItem {
  id: number;
  usuario_id: number | string;
  car_estadual: string;
  car_federal?: string;
  nome_proprietario?: string;
  email_destino: string;
  ativo: number;
  enviar_auto: number;
  frequencia_envio: FrequenciaEnvio | string;
  dia_envio: number;
  consultar_tela_3: number;
  consultar_primi: number;
  consultar_monitoramento: number;
  status_envio: StatusEnvio | string;
  ultima_consulta?: string;
  ultimo_envio?: string;
  ultima_mensagem?: string;
  criado_em?: string;
  atualizado_em?: string;
}

export interface CarFormPayload {
  car_estadual: string;
  car_federal?: string;
  nome_proprietario?: string;
  email_destino: string;
  consultar_tela_3: boolean;
  consultar_primi: boolean;
  consultar_monitoramento: boolean;
  ativo: boolean;
  enviar_auto?: boolean;
  frequencia_envio?: string;
  dia_envio?: number;
}

export interface CarConfigUsuario {
  email_padrao: string;
  frequencia_envio: string;
  dia_envio: number;
  enviar_auto: number;
}

export interface CarSmtpConfig {
  server: string;
  port: number;
  email: string;
  password?: string;
  enabled: number;
  has_password?: boolean;
}

export interface ImportarLoteResumo {
  total_lidas: number;
  importados: number;
  ignorados_duplicados: number;
  ignorados_invalidos: number;
  mensagem?: string;
}

export interface ListarCarsParams {
  busca?: string;
  status?: string;
  statusEnvio?: string;
}

export type CarAutomaticoFormPayload = CarFormPayload;
export type ImportarLoteResposta = ImportarLoteResumo;