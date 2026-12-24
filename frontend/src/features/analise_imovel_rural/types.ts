// frontend/src/features/analise_imovel_rural/types.ts
import type { ConjuntoAccordionItem } from "../../components/ui/conjuntos/ConjuntosAccordion.types";

export interface ConsultaAnaliseImovelRuralPayload {
  car_estadual: string;
  car_federal: string;
  total_registros: number;
  conjuntos: ConjuntoAccordionItem[];
}

export interface RespostaApiAnaliseImovelRural {
  ok?: boolean;
  message?: string;
  error?: string;
  data?: ConsultaAnaliseImovelRuralPayload;
}

export interface ItemHistoricoAnaliseImovelRural {
  id: number;
  car_estadual?: string | null;
  car_federal?: string | null;
  total_registros?: number | null;
  timestamp?: string | null;
}

export interface RespostaHistoricoAnaliseImovelRural {
  registros?: ItemHistoricoAnaliseImovelRural[];
  data?: {
    registros?: ItemHistoricoAnaliseImovelRural[];
  };
}