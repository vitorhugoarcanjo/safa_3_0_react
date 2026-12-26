// frontend/src/features/protocolo-primi/hooks/useHistoricoProtocoloPrimi.ts
import { useEffect, useRef, useState } from "react";
import { useToastContext } from "../../../contexts/ToastContext";
import { buscarHistoricoProtocoloPrimi } from "../api";
import type { ItemHistoricoProtocoloPrimi } from "../types";
import { formatarCpfCnpj } from "../utils/formatarCpfCnpj";
import type { ParametrosConsultaProtocoloPrimi } from "./useConsultaProtocoloPrimi";

export const LIMITE_ULTIMAS_CONSULTAS = 5;

export interface ItemHistoricoConsolidado extends ItemHistoricoProtocoloPrimi {
  documentos: string[];
  destinos: string[];
}

interface EstadoVigentePorCar {
  documentos: string[];
  destinos: string[];
}

const estadoVigentePorCar = new Map<string, EstadoVigentePorCar>();

export function chaveConsolidacaoCar(item: {
  car_estadual?: string | null;
  car_federal?: string | null;
  id?: string | number;
}): string {
  const estadual = (item.car_estadual || "").trim().toUpperCase();
  const federal = (item.car_federal || "").trim().toUpperCase();
  if (estadual && federal) return `PAR:${estadual}__${federal}`;
  if (estadual) return `EST:${estadual}`;
  if (federal) return `FED:${federal}`;
  return `ID:${item.id ?? "sem-id"}`;
}

function normalizarListaDocumentos(bruto: unknown): string[] {
  const listaBruta: unknown[] = Array.isArray(bruto)
    ? bruto
    : typeof bruto === "string"
      ? bruto.split(/[,;\n|]+/)
      : [];

  const unicos = new Map<string, string>();
  for (const item of listaBruta) {
    const texto = String(item ?? "").trim();
    if (!texto) continue;
    const formatado = formatarCpfCnpj(texto);
    const chave = formatado.replace(/\D/g, "") || formatado.toUpperCase();
    if (!unicos.has(chave)) {
      unicos.set(chave, formatado);
    }
  }
  return Array.from(unicos.values());
}

function extrairDocumentos(item: ItemHistoricoProtocoloPrimi): string[] {
  const estendido = item as ItemHistoricoProtocoloPrimi & {
    cnpjcpfs?: unknown;
  };
  if (Array.isArray(estendido.cnpjcpfs) && estendido.cnpjcpfs.length > 0) {
    return normalizarListaDocumentos(estendido.cnpjcpfs);
  }
  return normalizarListaDocumentos(item.cnpjcpf);
}

function extrairDestinos(item: ItemHistoricoProtocoloPrimi): string[] {
  const raw = item.fazendas_destino as unknown;
  const listaBruta: unknown[] = Array.isArray(raw)
    ? raw
    : typeof raw === "string"
      ? raw.split(/[,;\n|]+/)
      : [];

  return Array.from(
    new Set(
      listaBruta
        .map((dest) => String(dest ?? "").trim().toUpperCase())
        .filter(Boolean)
    )
  );
}

export function sincronizarEstadoHistoricoCar(params: {
  carEstadual?: string | null;
  carFederal?: string | null;
  cnpjcpf?: string | null;
  destinosValidos?: string[] | null;
}): void {
  const chave = chaveConsolidacaoCar({
    car_estadual: params.carEstadual,
    car_federal: params.carFederal,
  });
  if (chave.startsWith("ID:")) return;

  const docsAtuais = normalizarListaDocumentos(params.cnpjcpf);
  const destinosAtuais = Array.from(
    new Set(
      (params.destinosValidos ?? [])
        .map((d) => String(d ?? "").trim().toUpperCase())
        .filter(Boolean)
    )
  );

  estadoVigentePorCar.set(chave, {
    documentos: docsAtuais,
    destinos: destinosAtuais,
  });
}

export function consolidarUltimasConsultas(
  itens: ItemHistoricoProtocoloPrimi[],
  limite = LIMITE_ULTIMAS_CONSULTAS
): ItemHistoricoConsolidado[] {
  const mapa = new Map<string, ItemHistoricoConsolidado>();

  for (const item of itens) {
    const chave = chaveConsolidacaoCar(item);
    if (mapa.has(chave)) continue;

    const vigente = estadoVigentePorCar.get(chave);
    const docs = vigente ? vigente.documentos : extrairDocumentos(item);
    const destinos = vigente ? vigente.destinos : extrairDestinos(item);

    mapa.set(chave, {
      ...item,
      cnpjcpf: docs.join(", ") || null,
      fazendas_destino: destinos,
      documentos: docs,
      destinos,
    });

    if (mapa.size >= limite) break;
  }

  return Array.from(mapa.values());
}

export function useHistoricoProtocoloPrimi(
  executarConsulta: (
    params?: ParametrosConsultaProtocoloPrimi
  ) => Promise<void>,
  bloqueado: boolean
) {
  const { toastError } = useToastContext();

  const [historicoAberto, setHistoricoAberto] = useState(false);
  const [historicoItens, setHistoricoItens] = useState<
    ItemHistoricoConsolidado[]
  >([]);
  const [carregandoHistorico, setCarregandoHistorico] = useState(false);

  const montadoRef = useRef(true);
  const historicoSeqRef = useRef(0);
  const historicoAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    montadoRef.current = true;
    return () => {
      montadoRef.current = false;
      historicoAbortRef.current?.abort();
    };
  }, []);

  const carregarHistorico = async () => {
    if (carregandoHistorico) return;
    const seq = ++historicoSeqRef.current;
    historicoAbortRef.current?.abort();
    const controller = new AbortController();
    historicoAbortRef.current = controller;

    setCarregandoHistorico(true);
    try {
      const itens = await buscarHistoricoProtocoloPrimi(
        LIMITE_ULTIMAS_CONSULTAS,
        controller.signal
      );
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      setHistoricoItens(
        consolidarUltimasConsultas(itens, LIMITE_ULTIMAS_CONSULTAS)
      );
    } catch (err) {
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      if (err instanceof DOMException && err.name === "AbortError") return;
      toastError("Não foi possível carregar as últimas consultas.");
      setHistoricoItens([]);
    } finally {
      if (montadoRef.current && seq === historicoSeqRef.current) {
        setCarregandoHistorico(false);
      }
    }
  };

  const abrirHistorico = async () => {
    if (bloqueado) return;
    setHistoricoAberto(true);
    await carregarHistorico();
  };

  const fecharHistorico = () => {
    historicoSeqRef.current += 1;
    historicoAbortRef.current?.abort();
    setHistoricoAberto(false);
    setCarregandoHistorico(false);
  };

  const reconsultarItem = async (item: ItemHistoricoProtocoloPrimi) => {
    const estadual = (item.car_estadual || "").trim();
    const federal = (item.car_federal || "").trim();
    const doc = extrairDocumentos(item)[0] || "";
    const destinos = extrairDestinos(item);

    if ((!estadual && !federal) || bloqueado) return;

    setHistoricoAberto(false);
    setCarregandoHistorico(false);
    await executarConsulta({
      carEstadual: estadual,
      carFederal: federal,
      cnpjcpf: doc,
      fazendasDestino: destinos,
    });
  };

  const limparHistoricoLocal = () => {
    historicoSeqRef.current += 1;
    historicoAbortRef.current?.abort();
    estadoVigentePorCar.clear();
    setHistoricoItens([]);
    setCarregandoHistorico(false);
  };

  return {
    historicoAberto,
    historicoItens,
    carregandoHistorico,
    abrirHistorico,
    fecharHistorico,
    reconsultarItem,
    limparHistoricoLocal,
  };
}