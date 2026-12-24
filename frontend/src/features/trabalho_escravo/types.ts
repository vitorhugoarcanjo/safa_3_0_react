// frontend/src/features/trabalho_escravo/types.ts
export interface RegistroTrabalhoEscravo {
  id?: number;
  ano_acao_fiscal: string;
  uf: string;
  empregador: string;
  cnpjcpf: string;
  estabelecimento: string;
  trabalhadores_envolvidos: string;
  cnae: string;
  decisao_procedencia: string;
  inclusao_cadastro: string;
}

export interface ItemHistoricoTrabalhoEscravo {
  id: number;
  cnpjcpf?: string | null;
  qtd_trabalho_escravo?: number | null;
  status_geral?: string | null;
  timestamp?: string | null;
}