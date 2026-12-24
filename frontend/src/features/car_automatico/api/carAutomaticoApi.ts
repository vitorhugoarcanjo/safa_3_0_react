// frontend/src/features/car_automatico/api/carAutomaticoApi.ts
import type {
  CarAutomaticoFormPayload,
  CarAutomaticoItem,
  ImportarLoteResposta,
  ListarCarsParams,
} from "../types";

const BASE_URL = "/api/car-automatico";

interface RespostaApiErro {
  erro?: string;
  error?: string;
  mensagem?: string;
  message?: string;
}

async function lerErroResposta(resp: Response, fallback: string): Promise<string> {
  try {
    const data = (await resp.json()) as RespostaApiErro;
    return data.erro || data.error || data.mensagem || data.message || fallback;
  } catch {
    return fallback;
  }
}

function normalizarItemCar(raw: Record<string, unknown>): CarAutomaticoItem {
  const usuarioIdRaw = raw.usuario_id;
  const usuarioId: string | number =
    typeof usuarioIdRaw === "number" || typeof usuarioIdRaw === "string"
      ? usuarioIdRaw
      : 0;

  return {
    id: Number(raw.id ?? 0),
    usuario_id: usuarioId,
    car_estadual: String(raw.car_estadual ?? ""),
    car_federal: raw.car_federal ? String(raw.car_federal) : "",
    nome_proprietario: raw.nome_proprietario ? String(raw.nome_proprietario) : "",
    email_destino: String(raw.email_destino ?? ""),
    ativo: Number(raw.ativo ?? 1),
    enviar_auto: Number(raw.enviar_auto ?? 1),
    frequencia_envio: raw.frequencia_envio
      ? String(raw.frequencia_envio)
      : "semanal",
    dia_envio: Number(raw.dia_envio ?? 1),
    consultar_tela_3: Number(raw.consultar_tela_3 ?? 1),
    consultar_primi: Number(raw.consultar_primi ?? 0),
    consultar_monitoramento: Number(raw.consultar_monitoramento ?? 0),
    status_envio: String(raw.status_envio ?? "pendente"),
    ultima_consulta: raw.ultima_consulta ? String(raw.ultima_consulta) : undefined,
    ultimo_envio: raw.ultimo_envio ? String(raw.ultimo_envio) : undefined,
    ultima_mensagem: raw.ultima_mensagem ? String(raw.ultima_mensagem) : "",
    criado_em: raw.criado_em ? String(raw.criado_em) : undefined,
    atualizado_em: raw.atualizado_em ? String(raw.atualizado_em) : undefined,
  };
}

export async function listarCarsApi(
  params: ListarCarsParams = {},
  signal?: AbortSignal
): Promise<CarAutomaticoItem[]> {
  const qs = new URLSearchParams();
  if (params.busca && params.busca.trim()) {
    qs.set("busca", params.busca.trim());
  }
  if (params.status && params.status.trim()) {
    qs.set("status", params.status.trim());
  }
  if (params.statusEnvio && params.statusEnvio.trim()) {
    qs.set("status_envio", params.statusEnvio.trim());
  }

  const queryStr = qs.toString();
  const url = queryStr ? `${BASE_URL}/cars?${queryStr}` : `${BASE_URL}/cars`;

  const resp = await fetch(url, {
    method: "GET",
    credentials: "include",
    signal,
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao listar registros de CAR.");
    throw new Error(msg);
  }

  const data = await resp.json();
  const lista = Array.isArray(data)
    ? data
    : Array.isArray(data?.cars)
      ? data.cars
      : [];

  return lista.map((item: Record<string, unknown>) => normalizarItemCar(item));
}

export async function criarCarApi(
  payload: CarAutomaticoFormPayload
): Promise<CarAutomaticoItem> {
  const resp = await fetch(`${BASE_URL}/cars`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao cadastrar CAR.");
    throw new Error(msg);
  }

  const data = await resp.json();
  return normalizarItemCar(
    data?.car && typeof data.car === "object" ? data.car : data
  );
}

export async function atualizarCarApi(
  id: number,
  payload: CarAutomaticoFormPayload
): Promise<CarAutomaticoItem> {
  const resp = await fetch(`${BASE_URL}/cars/${id}`, {
    method: "PUT",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao atualizar CAR.");
    throw new Error(msg);
  }

  const data = await resp.json();
  return normalizarItemCar(
    data?.car && typeof data.car === "object" ? data.car : data
  );
}

export async function alternarAtivoCarApi(
  id: number,
  ativo?: boolean
): Promise<CarAutomaticoItem> {
  const resp = await fetch(`${BASE_URL}/cars/${id}/ativo`, {
    method: "PATCH",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ativo !== undefined ? { ativo } : {}),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao alterar situação do CAR.");
    throw new Error(msg);
  }

  const data = await resp.json();
  return normalizarItemCar(
    data?.car && typeof data.car === "object" ? data.car : data
  );
}

export async function alternarLoteCarsApi(
  ids: number[],
  acao: "ativar" | "inativar"
): Promise<void> {
  const resp = await fetch(`${BASE_URL}/cars/alternar-lote`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids, acao }),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao atualizar seleção em lote.");
    throw new Error(msg);
  }
}

export async function excluirCarApi(id: number): Promise<void> {
  const resp = await fetch(`${BASE_URL}/cars/${id}`, {
    method: "DELETE",
    credentials: "include",
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao excluir CAR.");
    throw new Error(msg);
  }
}

export async function excluirLoteCarsApi(ids: number[]): Promise<void> {
  const resp = await fetch(`${BASE_URL}/cars/excluir-lote`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao excluir CARs em lote.");
    throw new Error(msg);
  }
}

export async function importarLoteCarsApi(
  arquivo: File
): Promise<ImportarLoteResposta> {
  const formData = new FormData();
  formData.append("file", arquivo);

  const resp = await fetch(`${BASE_URL}/importar`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao importar planilha.");
    throw new Error(msg);
  }

  return (await resp.json()) as ImportarLoteResposta;
}

export async function enviarManualCarApi(id: number): Promise<string> {
  const resp = await fetch(`${BASE_URL}/cars/${id}/executar`, {
    method: "POST",
    credentials: "include",
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao executar envio manual.");
    throw new Error(msg);
  }

  const data = (await resp.json()) as RespostaApiErro;
  return data.mensagem || data.message || "Envio manual executado com sucesso.";
}

export async function enviarLoteCarsApi(ids: number[]): Promise<string> {
  const resp = await fetch(`${BASE_URL}/cars/executar-lote`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });

  if (!resp.ok) {
    const msg = await lerErroResposta(resp, "Erro ao executar envio em lote.");
    throw new Error(msg);
  }

  const data = (await resp.json()) as RespostaApiErro;
  return (
    data.mensagem ||
    data.message ||
    `Envio em lote concluído para ${ids.length} CAR(s).`
  );
}