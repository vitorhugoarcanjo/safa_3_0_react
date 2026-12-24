// frontend/src/features/analise_imovel_rural/api.ts
import type {
  ConsultaAnaliseImovelRuralPayload,
  ItemHistoricoAnaliseImovelRural,
  RespostaApiAnaliseImovelRural,
  RespostaHistoricoAnaliseImovelRural,
} from "./types";

export async function consultarAnaliseImovelRural(params: {
  carEstadual: string;
  carFederal: string;
}): Promise<ConsultaAnaliseImovelRuralPayload> {
  const resposta = await fetch("/api/analise-imovel-rural/consultar", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    credentials: "include",
    body: JSON.stringify({
      car_estadual: params.carEstadual,
      car_federal: params.carFederal,
    }),
  });

  const dados = (await resposta.json().catch(() => ({}))) as RespostaApiAnaliseImovelRural;

  if (!resposta.ok || dados.ok === false || !dados.data) {
    throw new Error(
      dados.error || dados.message || `Erro na consulta (${resposta.status}).`
    );
  }

  return dados.data;
}

export async function buscarHistoricoAnaliseImovelRural(
  limite = 8
): Promise<ItemHistoricoAnaliseImovelRural[]> {
  const resposta = await fetch(
    `/api/analise-imovel-rural/historico?limite=${encodeURIComponent(String(limite))}`,
    {
      method: "GET",
      credentials: "include",
    }
  );

  if (!resposta.ok) {
    throw new Error(`Erro ao carregar histórico: ${resposta.status}`);
  }

  const dados = (await resposta.json()) as RespostaHistoricoAnaliseImovelRural;

  if (Array.isArray(dados.registros)) {
    return dados.registros;
  }

  if (dados.data && Array.isArray(dados.data.registros)) {
    return dados.data.registros;
  }

  return [];
}