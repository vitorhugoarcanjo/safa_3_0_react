// frontend/src/features/analise_imovel_rural/hooks.ts
import { useEffect, useRef, useState } from "react";
import type { ConjuntoAccordionItem } from "../../components/ui/conjuntos/ConjuntosAccordion.types";
import { useToastContext } from "../../contexts/ToastContext";
import {
  buscarHistoricoAnaliseImovelRural,
  consultarAnaliseImovelRural,
} from "./api";
import type {
  ConsultaAnaliseImovelRuralPayload,
  ItemHistoricoAnaliseImovelRural,
} from "./types";

// Limites de segurança (iguais aos do backend: validators.py)
export const MAX_CAR_ESTADUAL = 30;
export const MAX_CAR_FEDERAL = 60;

/** Maiúsculas, sem espaços (inclusive de copiar/colar) e dentro do limite. */
function normalizarCodigoCar(valor: string, limite: number): string {
  return valor.replace(/\s+/g, "").toUpperCase().slice(0, limite);
}

interface CodigosConsulta {
  carEstadual?: string;
  carFederal?: string;
}

export function useAnaliseImovelRural() {
  const { toastSuccess, toastWarning, toastError } = useToastContext();

  const [carEstadual, setCarEstadual] = useState("");
  const [carFederal, setCarFederal] = useState("");
  const [ultimaConsulta, setUltimaConsulta] = useState<{
    carEstadual: string;
    carFederal: string;
  }>({ carEstadual: "", carFederal: "" });

  const [resultado, setResultado] =
    useState<ConsultaAnaliseImovelRuralPayload | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [buscou, setBuscou] = useState(false);

  const [conjuntoInfoSelecionado, setConjuntoInfoSelecionado] =
    useState<ConjuntoAccordionItem | null>(null);

  const [historicoAberto, setHistoricoAberto] = useState(false);
  const [historicoItens, setHistoricoItens] = useState<ItemHistoricoAnaliseImovelRural[]>([]);
  const [carregandoHistorico, setCarregandoHistorico] = useState(false);

  const montadoRef = useRef(true);
  const consultaSeqRef = useRef(0);
  const historicoSeqRef = useRef(0);

  useEffect(() => {
    montadoRef.current = true;
    return () => {
      montadoRef.current = false;
    };
  }, []);

  const atualizarCarEstadual = (valor: string) => {
    setCarEstadual(normalizarCodigoCar(valor, MAX_CAR_ESTADUAL));
    if (erro) setErro("");
  };

  const atualizarCarFederal = (valor: string) => {
    setCarFederal(normalizarCodigoCar(valor, MAX_CAR_FEDERAL));
    if (erro) setErro("");
  };

  /**
   * Sem argumentos usa o que está nos campos.
   * Com argumentos (ex.: "Consultar novamente" do histórico) usa esses códigos,
   * pois o estado do React ainda não atualizou no mesmo instante.
   */
  const consultar = async (codigos?: CodigosConsulta) => {
    if (carregando) return;

    const estadualLimpo = normalizarCodigoCar(
      codigos?.carEstadual ?? carEstadual,
      MAX_CAR_ESTADUAL
    );
    const federalLimpo = normalizarCodigoCar(
      codigos?.carFederal ?? carFederal,
      MAX_CAR_FEDERAL
    );

    setCarEstadual(estadualLimpo);
    setCarFederal(federalLimpo);

    if (!estadualLimpo && !federalLimpo) {
      const msg =
        "Informe o CAR Estadual ou o CAR Federal para consultar.";
      setErro(msg);
      toastWarning(msg);
      return;
    }

    const seq = ++consultaSeqRef.current;
    setErro("");
    setCarregando(true);
    setBuscou(true);
    setUltimaConsulta({
      carEstadual: estadualLimpo,
      carFederal: federalLimpo,
    });

    try {
      const dados = await consultarAnaliseImovelRural({
        carEstadual: estadualLimpo,
        carFederal: federalLimpo,
      });

      if (!montadoRef.current || seq !== consultaSeqRef.current) return;

      setResultado(dados);

      if (dados.total_registros > 0) {
        toastSuccess(
          `Consulta concluída: ${dados.total_registros} registro(s) encontrado(s).`
        );
      } else {
        toastWarning("Nenhum registro encontrado para os códigos informados.");
      }
    } catch (err) {
      if (!montadoRef.current || seq !== consultaSeqRef.current) return;
      const msgErro =
        err instanceof Error && err.message
          ? err.message
          : "Não foi possível concluir a consulta de Análise Ambiental.";
      setErro(msgErro);
      setResultado(null);
      toastError(msgErro);
    } finally {
      if (montadoRef.current && seq === consultaSeqRef.current) {
        setCarregando(false);
      }
    }
  };

  const limpar = () => {
    if (carregando) return;
    consultaSeqRef.current += 1;
    setCarEstadual("");
    setCarFederal("");
    setUltimaConsulta({ carEstadual: "", carFederal: "" });
    setResultado(null);
    setErro("");
    setBuscou(false);
    setConjuntoInfoSelecionado(null);
    toastSuccess("Consulta da Análise Ambiental limpa com sucesso.");
  };

  const abrirDescricaoConjunto = (conjunto: ConjuntoAccordionItem) => {
    setConjuntoInfoSelecionado(conjunto);
  };

  const fecharDescricaoConjunto = () => {
    setConjuntoInfoSelecionado(null);
  };

  // ---------- Histórico (últimas consultas) ----------
  const carregarHistorico = async () => {
    if (carregandoHistorico) return;
    const seq = ++historicoSeqRef.current;
    setCarregandoHistorico(true);
    try {
      const itens = await buscarHistoricoAnaliseImovelRural(8);
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      setHistoricoItens(itens);
    } catch {
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      toastError("Não foi possível carregar as últimas consultas.");
      setHistoricoItens([]);
    } finally {
      if (montadoRef.current && seq === historicoSeqRef.current) {
        setCarregandoHistorico(false);
      }
    }
  };

  const abrirHistorico = async () => {
    if (carregando) return;
    setHistoricoAberto(true);
    await carregarHistorico();
  };

  const fecharHistorico = () => {
    historicoSeqRef.current += 1;
    setHistoricoAberto(false);
    setCarregandoHistorico(false);
  };

  const reconsultarItem = async (item: ItemHistoricoAnaliseImovelRural) => {
    const estadual = (item.car_estadual || "").trim();
    const federal = (item.car_federal || "").trim();
    if ((!estadual && !federal) || carregando) return;

    setHistoricoAberto(false);
    setCarregandoHistorico(false);
    await consultar({ carEstadual: estadual, carFederal: federal });
  };

  return {
    carEstadual,
    setCarEstadual: atualizarCarEstadual,
    carFederal,
    setCarFederal: atualizarCarFederal,
    ultimaConsulta,
    resultado,
    carregando,
    erro,
    buscou,
    consultar,
    limpar,
    conjuntoInfoSelecionado,
    abrirDescricaoConjunto,
    fecharDescricaoConjunto,
    historicoAberto,
    historicoItens,
    carregandoHistorico,
    abrirHistorico,
    fecharHistorico,
    reconsultarItem,
  };
}