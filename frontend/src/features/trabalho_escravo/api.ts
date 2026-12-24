// frontend/src/features/trabalho_escravo/api.ts
import type {
  ItemHistoricoTrabalhoEscravo,
  RegistroTrabalhoEscravo,
} from "./types";

interface RespostaConsultaTrabalhoEscravo {
  resultados?: RegistroTrabalhoEscravo[];
  data?: {
    resultados?: RegistroTrabalhoEscravo[];
    registros?: RegistroTrabalhoEscravo[];
  };
}

interface RespostaHistoricoTrabalhoEscravo {
  registros?: ItemHistoricoTrabalhoEscravo[];
  data?: {
    registros?: ItemHistoricoTrabalhoEscravo[];
  };
}

export async function consultarTrabalhoEscravo(
  cnpjcpf: string
): Promise<RegistroTrabalhoEscravo[]> {
  const resposta = await fetch("/api/trabalho-escravo/consultar", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    credentials: "include",
    body: JSON.stringify({ cnpjcpf }),
  });

  if (!resposta.ok) {
    throw new Error(`Erro na consulta: ${resposta.status}`);
  }

  const dados = (await resposta.json()) as
    | RegistroTrabalhoEscravo[]
    | RespostaConsultaTrabalhoEscravo;

  if (Array.isArray(dados)) {
    return dados;
  }

  if (Array.isArray(dados.resultados)) {
    return dados.resultados;
  }

  if (dados.data && Array.isArray(dados.data.resultados)) {
    return dados.data.resultados;
  }

  if (dados.data && Array.isArray(dados.data.registros)) {
    return dados.data.registros;
  }

  return [];
}

export async function buscarHistoricoTrabalhoEscravo(
  limite = 8
): Promise<ItemHistoricoTrabalhoEscravo[]> {
  const resposta = await fetch(
    `/api/trabalho-escravo/historico?limite=${encodeURIComponent(String(limite))}`,
    {
      method: "GET",
      credentials: "include",
    }
  );

  if (!resposta.ok) {
    throw new Error(`Erro ao carregar histórico: ${resposta.status}`);
  }

  const dados = (await resposta.json()) as RespostaHistoricoTrabalhoEscravo;

  if (Array.isArray(dados.registros)) {
    return dados.registros;
  }

  if (dados.data && Array.isArray(dados.data.registros)) {
    return dados.data.registros;
  }

  return [];
}