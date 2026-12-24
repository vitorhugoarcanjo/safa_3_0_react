// frontend/src/features/protocolo-primi/hooks/useConsultaProtocoloPrimi.ts
import { useEffect, useRef, useState } from "react";
import type { ConjuntoAccordionItem } from "../../../components/ui/conjuntos/ConjuntosAccordion.types";
import { useToastContext } from "../../../contexts/ToastContext";
import {
  buscarPendenciasProtocoloPrimi,
  consultarProtocoloPrimi,
  excluirCalculoDistanciaProtocoloPrimi,
  excluirPesquisaTrabalhoEscravoProtocoloPrimi,
  limparTudoProtocoloPrimi,
  temContextoPendenteProtocoloPrimi,
  type PendenciasProtocoloPrimiPayload,
} from "../api";
import type { ConsultaProtocoloPrimiPayload } from "../types";
import { formatarCpfCnpj, somenteDigitos } from "../utils/formatarCpfCnpj";

export const MAX_CAR_ESTADUAL = 30;
export const MAX_CAR_FEDERAL = 60;
export const MAX_DESTINOS_V1 = 3;
export const MAX_CNPJCPF_DIGITOS = 18;

export function normalizarCodigoCar(valor: string, limite: number): string {
  return valor.replace(/\s+/g, "").toUpperCase().slice(0, limite);
}

export function normalizarDocumento(valor: string): string {
  return somenteDigitos(valor).slice(0, 14);
}

export function criarDestinosIniciais(destinos?: string[]): string[] {
  return Array.from({ length: MAX_DESTINOS_V1 }, (_, idx) =>
    normalizarCodigoCar(destinos?.[idx] ?? "", MAX_CAR_FEDERAL)
  );
}

export interface ParametrosConsultaProtocoloPrimi {
  carEstadual?: string;
  carFederal?: string;
  cnpjcpf?: string;
  fazendasDestino?: string[];
  retomandoPendencia?: boolean;
}

export function useConsultaProtocoloPrimi() {
  const { toastSuccess, toastWarning, toastError } = useToastContext();

  const [carEstadual, setCarEstadual] = useState("");
  const [carFederal, setCarFederal] = useState("");
  const [cnpjcpf, setCnpjcpf] = useState("");
  const [fazendasDestino, setFazendasDestino] = useState<string[]>(() =>
    criarDestinosIniciais()
  );

  const [ultimaConsulta, setUltimaConsulta] = useState({
    carEstadual: "",
    carFederal: "",
    cnpjcpf: "",
    fazendasDestino: [] as string[],
  });
  const [documentosTrabalhoEscravo, setDocumentosTrabalhoEscravo] = useState<
    string[]
  >([]);

  const [pendenciasSalvas, setPendenciasSalvas] =
    useState<PendenciasProtocoloPrimiPayload | null>(null);
  const [pendenciasModalAberto, setPendenciasModalAberto] = useState(false);

  const [resultado, setResultado] =
    useState<ConsultaProtocoloPrimiPayload | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [excluindoId, setExcluindoId] = useState<string | number | null>(null);
  const [erro, setErro] = useState("");
  const [buscou, setBuscou] = useState(false);
  const [conjuntoInfoSelecionado, setConjuntoInfoSelecionado] =
    useState<ConjuntoAccordionItem | null>(null);

  const montadoRef = useRef(true);
  const seqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    montadoRef.current = true;
    return () => {
      montadoRef.current = false;
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    let ativo = true;
    const controller = new AbortController();

    buscarPendenciasProtocoloPrimi(controller.signal)
      .then((pendencias) => {
        if (!ativo || !temContextoPendenteProtocoloPrimi(pendencias)) return;
        setPendenciasSalvas(pendencias);
        setPendenciasModalAberto(true);
      })
      .catch(() => {});

    return () => {
      ativo = false;
      controller.abort();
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

  const atualizarCnpjcpf = (valor: string) => {
    setCnpjcpf(formatarCpfCnpj(valor));
    if (erro) setErro("");
  };

  const atualizarDestino = (indice: number, valor: string) => {
    setFazendasDestino((prev) => {
      if (indice < 0 || indice >= MAX_DESTINOS_V1) return prev;
      const copia = [...prev];
      copia[indice] = normalizarCodigoCar(valor, MAX_CAR_FEDERAL);
      return copia;
    });
    if (erro) setErro("");
  };

  const resetarCamposEEstado = () => {
    seqRef.current += 1;
    abortRef.current?.abort();
    setCarEstadual("");
    setCarFederal("");
    setCnpjcpf("");
    setFazendasDestino(criarDestinosIniciais());
    setUltimaConsulta({
      carEstadual: "",
      carFederal: "",
      cnpjcpf: "",
      fazendasDestino: [],
    });
    setDocumentosTrabalhoEscravo([]);
    setPendenciasSalvas(null);
    setPendenciasModalAberto(false);
    setResultado(null);
    setErro("");
    setBuscou(false);
    setConjuntoInfoSelecionado(null);
  };

  const consultar = async (parametros?: ParametrosConsultaProtocoloPrimi) => {
    if (carregando) return;

    const estadualLimpo = normalizarCodigoCar(
      parametros?.carEstadual ?? carEstadual,
      MAX_CAR_ESTADUAL
    );
    const federalLimpo = normalizarCodigoCar(
      parametros?.carFederal ?? carFederal,
      MAX_CAR_FEDERAL
    );
    const docLimpo = normalizarDocumento(parametros?.cnpjcpf ?? cnpjcpf);
    const destinosLimpos = (parametros?.fazendasDestino ?? fazendasDestino)
      .map((item) => normalizarCodigoCar(item, MAX_CAR_FEDERAL))
      .filter(Boolean)
      .slice(0, MAX_DESTINOS_V1);

    if (estadualLimpo) setCarEstadual(estadualLimpo);
    if (federalLimpo) setCarFederal(federalLimpo);

    if (!estadualLimpo && !federalLimpo) {
      const msg = "Informe o CAR Estadual ou o CAR Federal para consultar.";
      setErro(msg);
      toastWarning(msg);
      return;
    }

    const seq = ++seqRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setErro("");
    setCarregando(true);
    setBuscou(true);

    try {
      const dados = await consultarProtocoloPrimi(
        {
          carEstadual: estadualLimpo,
          carFederal: federalLimpo,
          cnpjcpf: docLimpo,
          fazendasDestino: destinosLimpos,
        },
        controller.signal
      );

      if (!montadoRef.current || seq !== seqRef.current) return;

      const finalEst = normalizarCodigoCar(
        dados.car_estadual || estadualLimpo,
        MAX_CAR_ESTADUAL
      );
      const finalFed = normalizarCodigoCar(
        dados.car_federal || federalLimpo,
        MAX_CAR_FEDERAL
      );
      const finalDoc = normalizarDocumento(dados.cnpjcpf || docLimpo);

      if (finalEst) setCarEstadual(finalEst);
      if (finalFed) setCarFederal(finalFed);

      setUltimaConsulta({
        carEstadual: finalEst,
        carFederal: finalFed,
        cnpjcpf: finalDoc,
        fazendasDestino: destinosLimpos,
      });

      if (finalDoc) {
        setDocumentosTrabalhoEscravo((prev) =>
          Array.from(new Set([...prev, finalDoc]))
        );
      }

      setResultado(dados);
      setPendenciasSalvas(null);
      setPendenciasModalAberto(false);
      setCnpjcpf("");
      setFazendasDestino(criarDestinosIniciais());

      if (dados.total_registros > 0) {
        toastSuccess(
          `Consulta concluída: ${dados.total_registros} registro(s) encontrado(s).`
        );
      }
    } catch (err) {
      if (!montadoRef.current || seq !== seqRef.current) return;
      if (err instanceof DOMException && err.name === "AbortError") return;

      const msg =
        err instanceof Error && err.message
          ? err.message
          : "Não foi possível concluir a consulta do Protocolo Primi.";
      setErro(msg);
      setResultado(null);
      toastError(msg);
    } finally {
      if (montadoRef.current && seq === seqRef.current) {
        setCarregando(false);
      }
    }
  };

  const retomarPendencias = async () => {
    if (!pendenciasSalvas || carregando) return;

    const origemSalva =
      pendenciasSalvas.calculos_distancia?.[0]?.origem?.trim() || "";
    const carEstSalvo = normalizarCodigoCar(
      pendenciasSalvas.car_estadual || origemSalva,
      MAX_CAR_ESTADUAL
    );
    const carFedSalvo = normalizarCodigoCar(
      pendenciasSalvas.car_federal || "",
      MAX_CAR_FEDERAL
    );
    const docsSalvos = (pendenciasSalvas.cnpjcpfs_salvos ?? [])
      .map((d) => normalizarDocumento(String(d)))
      .filter(Boolean);

    setDocumentosTrabalhoEscravo(Array.from(new Set(docsSalvos)));
    setPendenciasModalAberto(false);

    if (carEstSalvo || carFedSalvo) {
      await consultar({
        carEstadual: carEstSalvo,
        carFederal: carFedSalvo,
        cnpjcpf: docsSalvos[0] || "",
        retomandoPendencia: true,
      });
    }
  };

  const limpar = async (onLimpo?: () => void) => {
    if (carregando || excluindoId !== null) return;

    setExcluindoId("limpar_tudo");
    try {
      await limparTudoProtocoloPrimi();
      if (!montadoRef.current) return;
      resetarCamposEEstado();
      onLimpo?.();
      toastSuccess("Registros e CARs do Protocolo Primi limpos com sucesso.");
    } catch (err) {
      if (!montadoRef.current) return;
      const msg =
        err instanceof Error && err.message
          ? err.message
          : "Não foi possível limpar os registros do Protocolo Primi.";
      toastError(msg);
    } finally {
      if (montadoRef.current) {
        setExcluindoId(null);
      }
    }
  };

  const fecharPendenciasModal = async () => {
    await limpar();
  };

  const excluirCalculoDistancia = async (calculoId: number | string) => {
    if (excluindoId !== null) return;
    setExcluindoId(calculoId);
    try {
      await excluirCalculoDistanciaProtocoloPrimi(calculoId);
      if (!montadoRef.current) return;
      setResultado((prev) => {
        if (!prev) return prev;
        const calculos = prev.validacoes.distancia.calculos.filter(
          (item) => String(item.id) !== String(calculoId)
        );
        return {
          ...prev,
          validacoes: {
            ...prev.validacoes,
            distancia: { ...prev.validacoes.distancia, calculos },
          },
        };
      });
      toastSuccess("Cálculo de distância removido.");
    } catch (err) {
      if (!montadoRef.current) return;
      toastError(
        err instanceof Error && err.message
          ? err.message
          : "Erro ao excluir cálculo de distância."
      );
    } finally {
      if (montadoRef.current) setExcluindoId(null);
    }
  };

  const excluirRegistroTrabalhoEscravo = async (docAlvo?: string) => {
    const doc = normalizarDocumento(docAlvo ?? ultimaConsulta.cnpjcpf ?? "");
    if (!doc || excluindoId !== null) return;
    setExcluindoId(`te_${doc}`);
    try {
      await excluirPesquisaTrabalhoEscravoProtocoloPrimi(doc);
      if (!montadoRef.current) return;
      setDocumentosTrabalhoEscravo((prev) =>
        prev.filter((item) => normalizarDocumento(item) !== doc)
      );
      toastSuccess("Registro de trabalho escravo removido.");
    } catch (err) {
      if (!montadoRef.current) return;
      toastError(
        err instanceof Error && err.message
          ? err.message
          : "Erro ao remover registro de trabalho escravo."
      );
    } finally {
      if (montadoRef.current) setExcluindoId(null);
    }
  };

  const possuiDestinoInformado = Boolean(
    resultado &&
      ((resultado.validacoes?.distancia?.calculos?.length ?? 0) > 0 ||
        ultimaConsulta.fazendasDestino.length > 0)
  );

  const possuiCnpjCpfInformado = Boolean(
    resultado &&
      (documentosTrabalhoEscravo.length > 0 ||
        Boolean(ultimaConsulta.cnpjcpf) ||
        Boolean(resultado.cnpjcpf))
  );

  return {
    carEstadual,
    setCarEstadual: atualizarCarEstadual,
    carFederal,
    setCarFederal: atualizarCarFederal,
    cnpjcpf,
    setCnpjcpf: atualizarCnpjcpf,
    fazendasDestino,
    atualizarDestino,
    documentosTrabalhoEscravo,
    ultimaConsulta,
    pendenciasSalvas,
    pendenciasModalAberto,
    resultado,
    carregando,
    excluindoId,
    erro,
    buscou,
    possuiDestinoInformado,
    possuiCnpjCpfInformado,
    consultar,
    retomarPendencias,
    fecharPendenciasModal,
    limpar,
    excluirCalculoDistancia,
    excluirRegistroTrabalhoEscravo,
    conjuntoInfoSelecionado,
    abrirDescricaoConjunto: setConjuntoInfoSelecionado,
    fecharDescricaoConjunto: () => setConjuntoInfoSelecionado(null),
  };
}