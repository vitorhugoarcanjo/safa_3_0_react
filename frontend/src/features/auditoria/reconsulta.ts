import {
  listarCarsEstaduaisRegistro,
  listarCarsFederaisRegistro,
  listarDestinosRegistro,
  listarDocumentosRegistro,
} from "./exibicao";
import type { RegistroAuditoria } from "./types";

export type ModuloReconsulta =
  | "protocolo_primi"
  | "boi_na_linha"
  | "analise_imovel_rural"
  | "trabalho_escravo";

export interface PedidoReconsultaAuditoria {
  modulo: ModuloReconsulta;
  carEstadual: string;
  carFederal: string;
  cnpjcpf: string;
  fazendasDestino: string[];
}

export interface ConsultaPageReconsultaProps {
  reconsultaInicial?: PedidoReconsultaAuditoria | null;
  onReconsultaConsumida?: () => void;
}

const MODULOS_RECONSULTA: readonly ModuloReconsulta[] = [
  "protocolo_primi",
  "boi_na_linha",
  "analise_imovel_rural",
  "trabalho_escravo",
];

export function ehModuloReconsulta(
  modulo?: string | null
): modulo is ModuloReconsulta {
  return MODULOS_RECONSULTA.includes(modulo as ModuloReconsulta);
}

const CHAVE_RECONSULTA_URL = "reconsulta";

export function montarUrlReconsulta(pedido: PedidoReconsultaAuditoria): string {
  const url = new URL(window.location.href);
  url.search = "";
  url.hash = "";
  url.searchParams.set(CHAVE_RECONSULTA_URL, "1");
  url.searchParams.set("modulo", pedido.modulo);

  if (pedido.carEstadual.trim()) {
    url.searchParams.set("carEstadual", pedido.carEstadual.trim());
  }
  if (pedido.carFederal.trim()) {
    url.searchParams.set("carFederal", pedido.carFederal.trim());
  }
  if (pedido.cnpjcpf.trim()) {
    url.searchParams.set("cnpjcpf", pedido.cnpjcpf.trim());
  }

  pedido.fazendasDestino.slice(0, 3).forEach((destino, indice) => {
    const valor = destino.trim();
    if (valor) {
      url.searchParams.set(`destino${indice + 1}`, valor);
    }
  });

  return url.toString();
}

export function lerPedidoReconsultaDaUrl(
  search = window.location.search
): PedidoReconsultaAuditoria | null {
  const params = new URLSearchParams(search);
  if (params.get(CHAVE_RECONSULTA_URL) !== "1") return null;

  const modulo = params.get("modulo");
  if (!ehModuloReconsulta(modulo)) return null;

  const carEstadual = (params.get("carEstadual") || "").trim();
  const carFederal = (params.get("carFederal") || "").trim();
  const cnpjcpf = (params.get("cnpjcpf") || "").trim();
  const fazendasDestino = [1, 2, 3]
    .map((indice) => (params.get(`destino${indice}`) || "").trim())
    .filter(Boolean);

  if (modulo === "trabalho_escravo") {
    if (!cnpjcpf) return null;
  } else if (!carEstadual && !carFederal) {
    return null;
  }

  return {
    modulo,
    carEstadual,
    carFederal,
    cnpjcpf,
    fazendasDestino,
  };
}

export function limparParametrosReconsultaDaUrl(): void {
  const url = new URL(window.location.href);
  if (!url.searchParams.has(CHAVE_RECONSULTA_URL)) return;
  url.search = "";
  window.history.replaceState({}, "", `${url.pathname}${url.hash}`);
}

export function montarPedidoReconsulta(
  registro: RegistroAuditoria
): PedidoReconsultaAuditoria | null {
  if (!ehModuloReconsulta(registro.modulo)) return null;

  const carsEst = listarCarsEstaduaisRegistro(registro);
  const carsFed = listarCarsFederaisRegistro(registro);
  const docs = listarDocumentosRegistro(registro);
  const destinos = listarDestinosRegistro(registro).slice(0, 3);

  if (registro.modulo === "trabalho_escravo") {
    if (!docs[0]) return null;
  } else if (!carsEst[0] && !carsFed[0]) {
    return null;
  }

  return {
    modulo: registro.modulo,
    carEstadual: carsEst[0] || "",
    carFederal: carsFed[0] || "",
    cnpjcpf: docs[0] || "",
    fazendasDestino: destinos,
  };
}
