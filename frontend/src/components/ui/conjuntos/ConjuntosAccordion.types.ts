import type React from "react";

export type ValorCelulaPreview =
  | string
  | number
  | boolean
  | null
  | undefined
  | React.ReactNode;

export interface TabelaPreviewItem {
  codigo?: string;
  tabela: string;
  total: number;
  colunas: string[];
  preview: ValorCelulaPreview[][];
  erro_tabela?: string;
  itens_erro?: string[];
}

export interface ConjuntoAccordionItem {
  nome: string;
  descricao?: string;
  total_registros: number;
  possui_dados?: boolean;
  tabelas: TabelaPreviewItem[];
}

export interface ConjuntosAccordionProps {
  conjuntos: ConjuntoAccordionItem[];
  onAbrirDescricao?: (conjunto: ConjuntoAccordionItem) => void;
  textoSemDadosTabela?: string;
  tituloPrevia?: string;
  className?: string;
}