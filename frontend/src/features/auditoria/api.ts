// frontend/src/features/auditoria/api.ts
import type { FiltrosAuditoria, RespostaAuditoriaGeral } from "./types";

interface EnvelopeRespostaAuditoria {
  registros?: RespostaAuditoriaGeral["registros"];
  usuarios?: RespostaAuditoriaGeral["usuarios"];
  data?: RespostaAuditoriaGeral;
}

export async function buscarAuditoriaGeral(
  filtros: FiltrosAuditoria,
  limite = 200,
  somenteConsultas = false
): Promise<RespostaAuditoriaGeral> {
  const params = new URLSearchParams();
  params.set("limite", String(limite));
  if (somenteConsultas) {
    params.set("somente_consultas", "1");
  }

  if (filtros.modulo.trim()) {
    params.set("modulo", filtros.modulo.trim());
  }
  if (filtros.userId.trim() && filtros.userId !== "todos") {
    params.set("user_id", filtros.userId.trim());
  }
  if (filtros.busca.trim()) {
    params.set("busca", filtros.busca.trim());
  }

  const resposta = await fetch(`/api/auditoria/?${params.toString()}`, {
    method: "GET",
    credentials: "include",
  });

  if (!resposta.ok) {
    throw new Error(`Erro ao carregar auditoria: ${resposta.status}`);
  }

  const dados = (await resposta.json()) as EnvelopeRespostaAuditoria;

  if (dados.data && Array.isArray(dados.data.registros)) {
    return {
      registros: dados.data.registros,
      usuarios: Array.isArray(dados.data.usuarios) ? dados.data.usuarios : [],
    };
  }

  return {
    registros: Array.isArray(dados.registros) ? dados.registros : [],
    usuarios: Array.isArray(dados.usuarios) ? dados.usuarios : [],
  };
}