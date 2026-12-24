// frontend/src/services/protocoloPrimi/api.ts (ajuste o caminho conforme a estrutura do seu projeto)
import type {
  ConsultaProtocoloPrimiPayload,
  ItemHistoricoProtocoloPrimi,
  ParametrosRelatorioProtocoloPrimi,
  RespostaAcaoProtocoloPrimi,
  RespostaApiProtocoloPrimi,
  RespostaHistoricoProtocoloPrimi,
} from "./types";

export interface ConsultarProtocoloPrimiParams {
  carEstadual: string;
  carFederal: string;
  cnpjcpf?: string;
  fazendasDestino?: string[];
}

export interface PendenciaDistanciaItem {
  id: number | string;
  origem: string;
  destino: string;
  distancia_km: number;
  status?: string | null;
}

export interface PendenciasProtocoloPrimiPayload {
  possui_pendencias: boolean;
  total_pendentes: number;
  total_trabalho_escravo: number;
  total_calculos_distancia: number;
  car_estadual?: string | null;
  car_federal?: string | null;
  cnpjcpfs_salvos: string[];
  calculos_distancia: PendenciaDistanciaItem[];
}

const BASE_URL = "/api/protocolo-primi";

async function lerJsonSeguro<T>(resposta: Response): Promise<T> {
  return (await resposta.json().catch(() => ({}))) as T;
}

async function executarRequisicaoAcao(
  url: string,
  method: "DELETE" | "POST",
  mensagemPadrao: string
): Promise<void> {
  const resposta = await fetch(url, {
    method,
    credentials: "include",
  });

  const dados = await lerJsonSeguro<RespostaAcaoProtocoloPrimi>(resposta);

  if (!resposta.ok || dados.ok === false) {
    throw new Error(
      dados.error || dados.message || `${mensagemPadrao} (${resposta.status}).`
    );
  }
}

export function temContextoPendenteProtocoloPrimi(
  pendencias: PendenciasProtocoloPrimiPayload | null | undefined
): boolean {
  if (!pendencias) return false;
  return Boolean(
    pendencias.possui_pendencias ||
      (pendencias.total_pendentes ?? 0) > 0 ||
      (pendencias.total_trabalho_escravo ?? 0) > 0 ||
      (pendencias.total_calculos_distancia ?? 0) > 0 ||
      (pendencias.cnpjcpfs_salvos?.length ?? 0) > 0 ||
      (pendencias.calculos_distancia?.length ?? 0) > 0 ||
      Boolean(pendencias.car_estadual?.trim()) ||
      Boolean(pendencias.car_federal?.trim())
  );
}

export async function buscarPendenciasProtocoloPrimi(
  signal?: AbortSignal
): Promise<PendenciasProtocoloPrimiPayload | null> {
  const resposta = await fetch(`${BASE_URL}/pendencias`, {
    method: "GET",
    credentials: "include",
    signal,
  });

  if (!resposta.ok) {
    return null;
  }

  const dados = await lerJsonSeguro<{
    ok?: boolean;
    data?: PendenciasProtocoloPrimiPayload;
  }>(resposta);

  if (dados.ok === false || !dados.data) {
    return null;
  }

  return dados.data;
}

export async function consultarProtocoloPrimi(
  params: ConsultarProtocoloPrimiParams,
  signal?: AbortSignal
): Promise<ConsultaProtocoloPrimiPayload> {
  const destinosLimpos = (params.fazendasDestino ?? [])
    .map((item) => item.trim().toUpperCase())
    .filter(Boolean);

  const resposta = await fetch(`${BASE_URL}/consultar`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    credentials: "include",
    signal,
    body: JSON.stringify({
      car_estadual: params.carEstadual,
      car_federal: params.carFederal,
      cnpjcpf: params.cnpjcpf ?? "",
      fazendas_destino: destinosLimpos,
    }),
  });

  const dados = await lerJsonSeguro<RespostaApiProtocoloPrimi>(resposta);

  if (!resposta.ok || dados.ok === false || !dados.data) {
    throw new Error(
      dados.error || dados.message || `Erro na consulta (${resposta.status}).`
    );
  }

  return dados.data;
}

export async function buscarHistoricoProtocoloPrimi(
  limite = 10,
  signal?: AbortSignal
): Promise<ItemHistoricoProtocoloPrimi[]> {
  const resposta = await fetch(
    `${BASE_URL}/historico?limite=${encodeURIComponent(String(limite))}`,
    {
      method: "GET",
      credentials: "include",
      signal,
    }
  );

  if (!resposta.ok) {
    throw new Error(`Erro ao carregar histórico: ${resposta.status}`);
  }

  const dados = await lerJsonSeguro<RespostaHistoricoProtocoloPrimi>(resposta);

  if (Array.isArray(dados.registros)) {
    return dados.registros;
  }

  if (dados.data && Array.isArray(dados.data.registros)) {
    return dados.data.registros;
  }

  return [];
}

export async function excluirCalculoDistanciaProtocoloPrimi(
  calculoId: number | string
): Promise<void> {
  await executarRequisicaoAcao(
    `${BASE_URL}/distancia/${encodeURIComponent(String(calculoId))}`,
    "DELETE",
    "Erro ao excluir cálculo"
  );
}

export async function excluirPesquisaTrabalhoEscravoProtocoloPrimi(
  cnpjcpfLimpo: string
): Promise<void> {
  await executarRequisicaoAcao(
    `${BASE_URL}/trabalho-escravo/${encodeURIComponent(cnpjcpfLimpo)}`,
    "DELETE",
    "Erro ao remover registro de trabalho escravo"
  );
}

export async function limparTudoProtocoloPrimi(): Promise<void> {
  await executarRequisicaoAcao(
    `${BASE_URL}/limpar`,
    "DELETE",
    "Erro ao limpar registros do Protocolo Primi"
  );
}

export async function baixarRelatorioPdfProtocoloPrimi(
  params: ParametrosRelatorioProtocoloPrimi,
  signal?: AbortSignal
): Promise<Blob> {
  const query = new URLSearchParams();
  if (params.carEstadual?.trim()) {
    query.set("car_estadual", params.carEstadual.trim().toUpperCase());
  }
  if (params.carFederal?.trim()) {
    query.set("car_federal", params.carFederal.trim().toUpperCase());
  }
  if (params.cnpjcpf?.trim()) {
    query.set("cnpjcpf", params.cnpjcpf.trim());
  }

  const sufixo = query.toString() ? `?${query.toString()}` : "";
  const resposta = await fetch(`${BASE_URL}/relatorio/pdf${sufixo}`, {
    method: "GET",
    credentials: "include",
    signal,
  });

  if (!resposta.ok) {
    let mensagemErro = `Erro ao gerar relatório PDF (${resposta.status}).`;
    const texto = await resposta.text().catch(() => "");
    if (texto) {
      try {
        const json = JSON.parse(texto) as { error?: string; message?: string };
        mensagemErro = json.error || json.message || mensagemErro;
      } catch {
        mensagemErro = texto;
      }
    }
    throw new Error(mensagemErro);
  }

  return resposta.blob();
}