// frontend/src/features/importar_banco/types.ts

export type OrigemAtualizacaoBanco = "manual" | "automatico" | "ajuste_data";

export type StatusValidacaoSchema = "aprovado" | "com_avisos" | "critico";

export type SeveridadeAviso = "aviso" | "critico";

export interface AvisoSchemaItem {
  tipo: "tabela_ausente" | "colunas_ausentes";
  severidade: SeveridadeAviso;
  tabela: string;
  nome_tabela: string;
  modulos: string[];
  colunas_faltantes?: string[];
  mensagem: string;
  detalhe: string;
}

export interface TabelaFaltanteItem {
  tabela: string;
  nome: string;
  critica: boolean;
  modulos: string[];
  colunas_faltantes: string[];
}

export interface TabelaIncompletaItem {
  tabela: string;
  nome: string;
  critica?: boolean;
  modulos?: string[];
  colunas_faltantes: string[];
}

export interface ModuloInspecaoItem {
  modulo: string;
  nome: string;
  status: "ok" | "aviso" | "critico";
  tabelas_esperadas: number;
  tabelas_ok: number;
  tabelas_ausentes: string[];
  tabelas_incompletas: TabelaIncompletaItem[];
  critico: boolean;
}

export interface EncodingDetectadoItem {
  tabela: string;
  coluna: string;
  registros: number;
}

export interface InspecaoSchemaPayload {
  arquivo: string;
  tamanho_bytes: number;
  tamanho_formatado: string;
  status_validacao: StatusValidacaoSchema;
  possui_avisos: boolean;
  possui_criticos: boolean;
  total_avisos: number;
  total_tabelas_banco: number;
  total_tabelas_contrato: number;
  total_tabelas_ok: number;
  municipios_existentes: number;
  encoding_corrompido_total: number;
  encoding_detectado: EncodingDetectadoItem[];
  tabelas_faltantes: TabelaFaltanteItem[];
  tabelas_com_colunas_faltantes: TabelaIncompletaItem[];
  tabelas_extras: string[];
  modulos: ModuloInspecaoItem[];
  avisos: AvisoSchemaItem[];
}

export interface ResultadoInspecaoUpload {
  job_id: string;
  arquivo_original: string;
  nome_banco_final: string;
  inspecao: InspecaoSchemaPayload;
}

export interface ResultadoInspecaoAtiva {
  arquivo: string;
  inspecao: InspecaoSchemaPayload;
}

export interface ResumoPipelineExecucao {
  indices?: {
    tabelas_analisadas: number;
    indices_numeroesta: number;
    indices_codigo_car: number;
    total_indices: number;
  };
  municipios_importados?: number;
  encoding?: {
    total_corrigidos: number;
    detalhes: Array<{
      tabela: string;
      coluna: string;
      corrigidos: number;
    }>;
  };
}

export interface ResumoControleRegistro {
  pipeline?: ResumoPipelineExecucao;
  validacao?: {
    status_validacao?: StatusValidacaoSchema;
    total_avisos?: number;
    total_tabelas_ok?: number;
    total_tabelas_contrato?: number;
    avisos?: AvisoSchemaItem[];
    aceitou_avisos?: boolean;
  };
  ajuste_manual_inicial?: boolean;
}

export interface RegistroControleBase {
  id: number;
  arquivo_nome: string;
  arquivo_original: string;
  caminho_arquivo: string;
  tamanho_bytes: number;
  tamanho_formatado: string;
  origem: OrigemAtualizacaoBanco | string;
  status: string;
  ativo: boolean;
  data_referencia_iso: string;
  data_referencia_br: string;
  total_tabelas: number;
  total_avisos: number;
  resumo: ResumoControleRegistro;
  observacao: string;
  usuario_id?: number | null;
  usuario_nome: string;
  criado_em: string;
  atualizado_em: string;
}

export interface BaseAtivaInfo {
  disponivel: boolean;
  arquivo: string | null;
  tamanho_bytes: number;
  data_atualizacao_br: string;
  data_atualizacao_iso: string;
  origem_atualizacao: string;
  usuario_atualizacao: string | null;
  observacao: string;
  registro_controle: RegistroControleBase | null;
}

export interface PainelBancoPayload {
  base_ativa: BaseAtivaInfo;
  historico: RegistroControleBase[];
}

export interface ConfirmarImportacaoPayload {
  job_id: string;
  aceitar_avisos: boolean;
  observacao?: string;
  data_referencia?: string;
}

export interface ResultadoConfirmacaoPayload {
  registro_id: number;
  arquivo_ativo: string;
  data_referencia_iso: string;
  data_referencia_br: string;
  origem: string;
  pipeline: ResumoPipelineExecucao;
  total_avisos: number;
}

export interface AtualizarDataPayload {
  data_referencia: string;
  observacao?: string;
}

export interface ResultadoAtualizarDataPayload {
  data_referencia_iso: string;
  data_referencia_br: string;
  observacao: string;
}

export interface EtapaProgresso {
  id: string;
  rotulo: string;
  status: "pendente" | "atual" | "feito";
}

export interface ItemProgressoAoVivo {
  id: string;
  tabela: string;
  nome: string;
  coluna: string;
  status: "pendente" | "atual" | "feito";
  percentual: number;
  lidos: number;
  total: number;
  corrigidos: number;
}

export interface EventoProgresso {
  hora: string;
  texto: string;
}

export interface ContextoProgresso {
  tabela?: string;
  nome?: string;
  coluna?: string;
  acao?: string;
  percentual_item?: number;
  corrigidos?: number;
  indice?: number;
  total_itens?: number;
}

export interface ProgressoImportacao {
  etapa: string;
  titulo: string;
  detalhe: string;
  percentual: number;
  concluido: boolean;
  erro: string | null;
  atual?: number | null;
  total?: number | null;
  unidade?: string;
  etapas?: EtapaProgresso[];
  decorrido_seg?: number;
  etapa_seg?: number;
  atualizado_ha_seg?: number;
  contexto?: ContextoProgresso | null;
  itens?: ItemProgressoAoVivo[];
  eventos?: EventoProgresso[];
}