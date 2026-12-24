// frontend/src/features/auditoria/types.ts
export interface AlteracaoAuditoria {
  antes?: unknown;
  depois?: unknown;
}

export interface DetalhesAuditoria {
  alvo_id?: number | string | null;
  alvo_login?: string | null;
  alvo_nome?: string | null;
  antes?: Record<string, unknown> | null;
  depois?: Record<string, unknown> | null;
  alteracoes?: Record<string, AlteracaoAuditoria> | null;
  [chave: string]: unknown;
}

export interface RegistroAuditoria {
  id: number;
  user_id: number | null;
  login_id?: string | null;
  usuario_nome: string;
  usuario_tipo?: string | null;
  modulo: string;
  modulo_formatado?: string | null;
  acao?: string | null;
  status_geral?: string | null;
  detalhes?: DetalhesAuditoria | null;
  detalhes_json?: string | null;
  car_estadual?: string | null;
  car_estadual_itens?: string[];
  car_federal?: string | null;
  car_federal_itens?: string[];
  cnpjcpf?: string | null;
  cnpjcpf_itens?: string[];
  fazenda_destino?: string | null;
  fazenda_destino_itens?: string[];
  qtd_calculos_distancia?: number | null;
  qtd_trabalho_escravo?: number | null;
  timestamp?: string | null;
  ip_address?: string | null;
  user_agent?: string | null;
}

export interface UsuarioFiltroAuditoria {
  id: number;
  login_id?: string | null;
  name: string;
  tipo: string;
}

export interface FiltrosAuditoria {
  modulo: string;
  userId: string;
  busca: string;
}

export interface RespostaAuditoriaGeral {
  registros: RegistroAuditoria[];
  usuarios: UsuarioFiltroAuditoria[];
}