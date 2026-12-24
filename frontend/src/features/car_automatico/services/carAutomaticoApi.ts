// frontend/src/features/car_automatico/services/carAutomaticoApi.ts
import type {
  CarAutomaticoItem,
  CarConfigUsuario,
  CarFormPayload,
  CarSmtpConfig,
  ImportarLoteResumo,
} from "../types";

const BASE_URL = "/api/car-automatico";

interface ApiEnvelope<T> {
  status?: string;
  success?: boolean;
  message?: string;
  error?: string;
  data?: T;
  cars?: CarAutomaticoItem[];
  total?: number;
  car?: CarAutomaticoItem;
  id?: number;
  ativo?: number;
  alterados?: number;
  excluidos?: number;
  ids?: number[];
  enviados?: number;
  erros?: string[];
  email_padrao?: string;
  config?: CarConfigUsuario;
  smtp?: CarSmtpConfig;
  total_lidas?: number;
  importados?: number;
  ignorados_duplicados?: number;
  ignorados_invalidos?: number;
}

async function requestJson<T>(
  url: string,
  init?: RequestInit
): Promise<ApiEnvelope<T> & T> {
  const response = await fetch(url, {
    credentials: "same-origin",
    ...init,
  });

  let payload: ApiEnvelope<T> & Record<string, unknown> = {};
  try {
    payload = (await response.json()) as ApiEnvelope<T> & Record<string, unknown>;
  } catch {
    if (!response.ok) {
      throw new Error(`Erro HTTP ${response.status}`);
    }
  }

  const okFlag =
    response.ok &&
    payload.status !== "error" &&
    payload.success !== false;

  if (!okFlag) {
    const msg =
      (typeof payload.message === "string" && payload.message) ||
      (typeof payload.error === "string" && payload.error) ||
      `Falha na requisição (${response.status}).`;
    throw new Error(msg);
  }

  return payload as ApiEnvelope<T> & T;
}

export async function listarCarsApi(filtros?: {
  busca?: string;
  status?: string;
  statusEnvio?: string;
}): Promise<{ cars: CarAutomaticoItem[]; total: number }> {
  const params = new URLSearchParams();
  if (filtros?.busca?.trim()) params.set("busca", filtros.busca.trim());
  if (filtros?.status?.trim()) params.set("status", filtros.status.trim());
  if (filtros?.statusEnvio?.trim()) params.set("status_envio", filtros.statusEnvio.trim());

  const query = params.toString();
  const res = await requestJson<{ cars?: CarAutomaticoItem[]; total?: number }>(
    `${BASE_URL}/cars${query ? `?${query}` : ""}`
  );
  const fonte = res.data ?? res;
  const cars = Array.isArray(fonte.cars) ? fonte.cars : [];
  return { cars, total: typeof fonte.total === "number" ? fonte.total : cars.length };
}

export async function buscarCarApi(id: number): Promise<CarAutomaticoItem> {
  const res = await requestJson<{ car?: CarAutomaticoItem } & CarAutomaticoItem>(
    `${BASE_URL}/cars/${id}`
  );
  const fonte = res.data ?? res;
  if (fonte.car) return fonte.car;
  return fonte as CarAutomaticoItem;
}

export async function cadastrarCarApi(
  payload: CarFormPayload
): Promise<{ id?: number; mensagem: string }> {
  const res = await requestJson<{ id?: number; mensagem?: string; message?: string }>(
    `${BASE_URL}/cars`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );
  const fonte = res.data ?? res;
  return {
    id: fonte.id,
    mensagem:
      fonte.mensagem || fonte.message || res.message || "CAR cadastrado com sucesso!",
  };
}

export async function editarCarApi(
  id: number,
  payload: CarFormPayload
): Promise<{ id?: number; mensagem: string }> {
  const res = await requestJson<{ id?: number; mensagem?: string; message?: string }>(
    `${BASE_URL}/cars/${id}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );
  const fonte = res.data ?? res;
  return {
    id: fonte.id ?? id,
    mensagem:
      fonte.mensagem || fonte.message || res.message || "CAR atualizado com sucesso!",
  };
}

export async function alternarAtivoCarApi(
  id: number,
  ativo?: boolean
): Promise<{ id: number; ativo: number; mensagem: string }> {
  const res = await requestJson<{ id?: number; ativo?: number; mensagem?: string }>(
    `${BASE_URL}/cars/${id}/ativo`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(ativo !== undefined ? { ativo } : {}),
    }
  );
  const fonte = res.data ?? res;
  return {
    id: fonte.id ?? id,
    ativo: Number(fonte.ativo ?? (ativo ? 1 : 0)),
    mensagem: fonte.mensagem || res.message || "Status atualizado com sucesso!",
  };
}

export async function alternarLoteCarsApi(
  ids: number[],
  acao: "ativar" | "inativar"
): Promise<{ alterados: number; ativo: number; mensagem: string }> {
  const res = await requestJson<{
    alterados?: number;
    ativo?: number;
    mensagem?: string;
  }>(`${BASE_URL}/cars/alternar-lote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids, acao }),
  });
  const fonte = res.data ?? res;
  return {
    alterados: Number(fonte.alterados ?? ids.length),
    ativo: Number(fonte.ativo ?? (acao === "ativar" ? 1 : 0)),
    mensagem: fonte.mensagem || res.message || "Status em lote atualizado!",
  };
}

export async function excluirCarApi(
  id: number
): Promise<{ id: number; mensagem: string }> {
  const res = await requestJson<{ id?: number; mensagem?: string }>(`${BASE_URL}/cars/${id}`, {
    method: "DELETE",
  });
  const fonte = res.data ?? res;
  return {
    id: fonte.id ?? id,
    mensagem: fonte.mensagem || res.message || "CAR excluído com sucesso!",
  };
}

export async function excluirLoteCarsApi(
  ids: number[]
): Promise<{ excluidos: number; ids: number[]; mensagem: string }> {
  const res = await requestJson<{
    excluidos?: number;
    ids?: number[];
    mensagem?: string;
  }>(`${BASE_URL}/cars/excluir-lote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });
  const fonte = res.data ?? res;
  return {
    excluidos: Number(fonte.excluidos ?? ids.length),
    ids: Array.isArray(fonte.ids) ? fonte.ids : ids,
    mensagem: fonte.mensagem || res.message || "CAR(s) excluído(s) com sucesso!",
  };
}

export function getUrlModeloXlsx(): string {
  return `${BASE_URL}/modelo-xlsx`;
}

export async function importarLoteCarsApi(
  arquivo: File
): Promise<ImportarLoteResumo> {
  const formData = new FormData();
  formData.append("arquivo", arquivo);

  const res = await requestJson<ImportarLoteResumo>(`${BASE_URL}/cars/importar-lote`, {
    method: "POST",
    body: formData,
  });
  const fonte = res.data ?? res;
  return {
    total_lidas: Number(fonte.total_lidas ?? 0),
    importados: Number(fonte.importados ?? 0),
    ignorados_duplicados: Number(fonte.ignorados_duplicados ?? 0),
    ignorados_invalidos: Number(fonte.ignorados_invalidos ?? 0),
    mensagem: fonte.mensagem || res.message || "Importação concluída.",
  };
}

export async function obterConfiguracoesCarApi(): Promise<{
  config: CarConfigUsuario;
  email_padrao: string;
  smtp?: CarSmtpConfig;
}> {
  const res = await requestJson<{
    config?: CarConfigUsuario;
    email_padrao?: string;
    smtp?: CarSmtpConfig;
  }>(`${BASE_URL}/configuracoes`);
  const fonte = res.data ?? res;
  const config: CarConfigUsuario = fonte.config ?? {
    email_padrao: fonte.email_padrao ?? "",
    frequencia_envio: "semanal",
    dia_envio: 0,
    enviar_auto: 1,
  };
  return {
    config,
    email_padrao: fonte.email_padrao ?? config.email_padrao ?? "",
    smtp: fonte.smtp,
  };
}

export async function salvarConfiguracoesCarApi(payload: {
  email_padrao: string;
  frequencia_envio: string;
  dia_envio?: number;
  enviar_auto: boolean;
  smtp_server?: string;
  smtp_port?: number;
  smtp_email?: string;
  smtp_password?: string;
  smtp_enabled?: boolean;
}): Promise<{ mensagem: string }> {
  const res = await requestJson<{ mensagem?: string }>(`${BASE_URL}/configuracoes`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const fonte = res.data ?? res;
  return {
    mensagem: fonte.mensagem || res.message || "Configurações salvas com sucesso!",
  };
}

export async function enviarManualCarApi(
  id: number
): Promise<{ ok: boolean; mensagem: string }> {
  const res = await requestJson<{ ok?: boolean; mensagem?: string }>(
    `${BASE_URL}/cars/${id}/executar`,
    { method: "POST" }
  );
  const fonte = res.data ?? res;
  return {
    ok: fonte.ok !== false,
    mensagem: fonte.mensagem || res.message || "Relatório enviado com sucesso!",
  };
}

export async function enviarLoteCarsApi(ids: number[]): Promise<{
  total: number;
  enviados: number;
  erros: string[];
  mensagem: string;
}> {
  const res = await requestJson<{
    total?: number;
    enviados?: number;
    erros?: string[];
    mensagem?: string;
  }>(`${BASE_URL}/cars/executar-lote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });
  const fonte = res.data ?? res;
  return {
    total: Number(fonte.total ?? ids.length),
    enviados: Number(fonte.enviados ?? 0),
    erros: Array.isArray(fonte.erros) ? fonte.erros : [],
    mensagem: fonte.mensagem || res.message || "Processamento em lote concluído.",
  };
}