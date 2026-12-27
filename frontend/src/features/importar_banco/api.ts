// frontend/src/features/importar_banco/api.ts
import type {
  AtualizarDataPayload,
  ConfirmarImportacaoPayload,
  PainelBancoPayload,
  ResultadoAtualizarDataPayload,
  ResultadoConfirmacaoPayload,
  ProgressoImportacao,
  ResultadoInspecaoAtiva,
  ResultadoInspecaoUpload,
} from "./types";

const BASE_URL = "/api/importar-banco";

interface RespostaEnvelope<T> {
  success?: boolean;
  ok?: boolean;
  message?: string;
  error?: string;
  data?: T;
}

async function lerJsonSeguro<T>(resposta: Response): Promise<RespostaEnvelope<T>> {
  try {
    return (await resposta.json()) as RespostaEnvelope<T>;
  } catch {
    return { success: false, error: "Resposta inválida do servidor." };
  }
}

function extrairErro<T>(
  resposta: Response,
  envelope: RespostaEnvelope<T>,
  mensagemPadrao: string
): string {
  return (
    envelope.error ||
    envelope.message ||
    `${mensagemPadrao} (${resposta.status}).`
  );
}

export async function buscarPainelBanco(
  params?: { origem?: string; busca?: string },
  signal?: AbortSignal
): Promise<PainelBancoPayload> {
  const query = new URLSearchParams();
  if (params?.origem) query.set("origem", params.origem);
  if (params?.busca) query.set("busca", params.busca);

  const sufixo = query.toString() ? `?${query.toString()}` : "";
  const resposta = await fetch(`${BASE_URL}/painel${sufixo}`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
    signal,
  });

  const envelope = await lerJsonSeguro<PainelBancoPayload>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao carregar painel do banco")
    );
  }

  return envelope.data;
}

export function criarProgressId(): string {
  const bytes = new Uint8Array(8);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export async function buscarProgressoImportacao(
  progressId: string
): Promise<ProgressoImportacao> {
  const resposta = await fetch(
    `${BASE_URL}/progresso/${encodeURIComponent(progressId)}`,
    {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    }
  );
  const envelope = await lerJsonSeguro<ProgressoImportacao>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao consultar progresso")
    );
  }
  return envelope.data;
}

let xhrUploadAtivo: XMLHttpRequest | null = null;

export function abortarUploadInspecao(): void {
  xhrUploadAtivo?.abort();
}

function enviarUploadComProgresso(
  arquivo: File,
  progressId: string,
  onUpload: (carregado: number, total: number) => void
): Promise<Response> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhrUploadAtivo = xhr;
    xhr.open("POST", `${BASE_URL}/inspecionar`);
    xhr.withCredentials = true;
    xhr.responseType = "text";

    xhr.upload.onprogress = (evento) => {
      if (evento.lengthComputable) {
        onUpload(evento.loaded, evento.total);
      }
    };

    xhr.onload = () => {
      if (xhrUploadAtivo === xhr) xhrUploadAtivo = null;
      resolve(
        new Response(xhr.responseText, {
          status: xhr.status,
          headers: { "Content-Type": "application/json" },
        })
      );
    };
    xhr.onerror = () => {
      if (xhrUploadAtivo === xhr) xhrUploadAtivo = null;
      reject(new Error("Falha de rede ao enviar o arquivo."));
    };
    xhr.onabort = () => {
      if (xhrUploadAtivo === xhr) xhrUploadAtivo = null;
      reject(new Error("Importação cancelada. A base em produção não foi alterada."));
    };

    const formData = new FormData();
    formData.append("arquivo", arquivo);
    formData.append("progress_id", progressId);
    xhr.send(formData);
  });
}

export async function inspecionarUploadBanco(
  arquivo: File,
  progressId: string,
  onUpload: (carregado: number, total: number) => void
): Promise<{ data: ResultadoInspecaoUpload; message?: string }> {
  const resposta = await enviarUploadComProgresso(arquivo, progressId, onUpload);

  const envelope = await lerJsonSeguro<ResultadoInspecaoUpload>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao analisar arquivo de banco")
    );
  }

  return { data: envelope.data, message: envelope.message };
}

export async function inspecionarBaseAtiva(
  progressId: string
): Promise<{
  data: ResultadoInspecaoAtiva;
  message?: string;
}> {
  const resposta = await fetch(`${BASE_URL}/inspecionar-ativa`, {
    method: "POST",
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ progress_id: progressId }),
  });

  const envelope = await lerJsonSeguro<ResultadoInspecaoAtiva>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao validar base ativa")
    );
  }

  return { data: envelope.data, message: envelope.message };
}

export async function confirmarImportacaoBanco(
  payload: ConfirmarImportacaoPayload
): Promise<{ data: ResultadoConfirmacaoPayload; message?: string }> {
  const resposta = await fetch(`${BASE_URL}/confirmar`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  const envelope = await lerJsonSeguro<ResultadoConfirmacaoPayload>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao processar e ativar banco")
    );
  }

  return { data: envelope.data, message: envelope.message };
}

export async function cancelarProcessoImportacao(progressId: string): Promise<string> {
  const resposta = await fetch(
    `${BASE_URL}/progresso/${encodeURIComponent(progressId)}/cancelar`,
    {
      method: "POST",
      credentials: "include",
      headers: { Accept: "application/json" },
    }
  );
  const envelope = await lerJsonSeguro<unknown>(resposta);
  if (!resposta.ok || envelope.success === false || envelope.ok === false) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao cancelar a importação")
    );
  }
  return envelope.message || "Cancelamento solicitado.";
}

export async function cancelarStagingBanco(jobId: string): Promise<string> {
  const resposta = await fetch(
    `${BASE_URL}/staging/${encodeURIComponent(jobId)}`,
    {
      method: "DELETE",
      credentials: "include",
      headers: { Accept: "application/json" },
    }
  );

  const envelope = await lerJsonSeguro<unknown>(resposta);
  if (!resposta.ok || envelope.success === false || envelope.ok === false) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao cancelar importação")
    );
  }

  return (
    envelope.message ||
    "Importação cancelada. O banco de dados atual permaneceu intacto."
  );
}

export async function atualizarDataBaseManual(
  payload: AtualizarDataPayload
): Promise<{ data: ResultadoAtualizarDataPayload; message?: string }> {
  const resposta = await fetch(`${BASE_URL}/data-atualizacao`, {
    method: "PATCH",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  const envelope = await lerJsonSeguro<ResultadoAtualizarDataPayload>(resposta);
  if (
    !resposta.ok ||
    envelope.success === false ||
    envelope.ok === false ||
    !envelope.data
  ) {
    throw new Error(
      extrairErro(resposta, envelope, "Erro ao atualizar data da base")
    );
  }

  return { data: envelope.data, message: envelope.message };
}
