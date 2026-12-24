// frontend/src/services/protocoloPrimi/types.ts (ajuste o caminho conforme a estrutura do seu projeto)
import type { ConjuntoAccordionItem } from "../../components/ui/conjuntos/ConjuntosAccordion.types";

export interface ValidacaoAreaHa {
  avaliado: boolean;
  aprovado: boolean;
  area_61010100?: number;
  area_61010101?: number;
  mensagem?: string | null;
}

export interface RegistroTrabalhoEscravo {
  ano_acao_fiscal: string | number | null;
  uf: string | null;
  empregador: string | null;
  cnpjcpf: string | null;
  estabelecimento: string | null;
  trabalhadores_envolvidos: string | number | null;
  cnae: string | null;
  decisao_procedencia: string | null;
  inclusao_cadastro: string | null;
}

export interface ValidacaoTrabalhoEscravo {
  informado: boolean;
  aprovado: boolean | null;
  indisponivel?: boolean;
  ja_salvo?: boolean;
  aviso_duplicado?: string | null;
  total_ocorrencias: number;
  mensagem: string;
  registros: RegistroTrabalhoEscravo[];
}

export interface CalculoDistanciaItem {
  id: number | string;
  origem: string;
  destino: string;
  distancia_km: number;
  incluir_no_relatorio?: boolean;
  status: string;
  aprovado: boolean;
  vertices_utilizados?: [[number, number], [number, number]] | null;
}

export interface ValidacaoDistancia {
  calculos: CalculoDistanciaItem[];
  alertas: string[];
}

export interface ValidacoesProtocoloPrimi {
  area_ha: ValidacaoAreaHa;
  trabalho_escravo: ValidacaoTrabalhoEscravo;
  distancia: ValidacaoDistancia;
  pendencias_origem?: string[];
}

export interface ConsultaProtocoloPrimiPayload {
  car_estadual: string;
  car_federal: string;
  cnpjcpf: string;
  total_registros: number;
  aprovado_geral: boolean;
  avisos_toast?: string[];
  avisos_ja_salvos?: string[];
  conjuntos: ConjuntoAccordionItem[];
  validacoes: ValidacoesProtocoloPrimi;
}

export interface ParametrosRelatorioProtocoloPrimi {
  carEstadual?: string;
  carFederal?: string;
  cnpjcpf?: string;
}

export interface RespostaApiProtocoloPrimi {
  ok?: boolean;
  message?: string;
  error?: string;
  data?: ConsultaProtocoloPrimiPayload;
}

export interface RespostaAcaoProtocoloPrimi {
  ok?: boolean;
  message?: string;
  error?: string;
}

export interface ItemHistoricoProtocoloPrimi {
  id: number;
  car_estadual?: string | null;
  car_federal?: string | null;
  cnpjcpf?: string | null;
  fazendas_destino?: string[] | null;
  total_registros?: number | null;
  aprovado_geral?: boolean | null;
  timestamp?: string | null;
}

export interface RespostaHistoricoProtocoloPrimi {
  registros?: ItemHistoricoProtocoloPrimi[];
  data?: {
    registros?: ItemHistoricoProtocoloPrimi[];
  };
}