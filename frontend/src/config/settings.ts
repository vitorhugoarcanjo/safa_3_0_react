////////////////////////////////////////////
// --- Identidade do sistema (versão vem do backend) ---
////////////////////////////////////////////

import api from "../services/api";
import type { RespostaApi } from "../features/auth/types";

export interface IdentidadeSistema {
  titulo: string;
  subtitulo: string;
  versaoBruta: string;
  versaoFormatada: string;
  tituloComVersao: string;
}

interface IdentidadeParcial {
  titulo?: string;
  subtitulo?: string;
  versaoBruta?: string;
}

const FALLBACK_TITULO =
  (import.meta.env.VITE_TITULO_SISTEMA as string | undefined)?.trim() || "SAFA";
const FALLBACK_SUBTITULO =
  (import.meta.env.VITE_SUBTITULO_SISTEMA as string | undefined)?.trim() ||
  "Análise de Fornecedores";

const montarIdentidade = (parcial: IdentidadeParcial = {}): IdentidadeSistema => {
  const titulo = parcial.titulo?.trim() || FALLBACK_TITULO;
  const subtitulo = parcial.subtitulo?.trim() || FALLBACK_SUBTITULO;
  const versaoBruta = (parcial.versaoBruta || "").trim().replace(/^v/i, "");
  const versaoFormatada = versaoBruta ? `v${versaoBruta}` : "";

  return {
    titulo,
    subtitulo,
    versaoBruta,
    versaoFormatada,
    tituloComVersao: versaoBruta ? `${titulo} ${versaoBruta}` : titulo,
  };
};

let identidadeAtual = montarIdentidade();

export const obterIdentidadeSistema = (): IdentidadeSistema => identidadeAtual;

export const aplicarIdentidadeSistema = (
  parcial: IdentidadeParcial
): IdentidadeSistema => {
  identidadeAtual = montarIdentidade({
    titulo: parcial.titulo ?? identidadeAtual.titulo,
    subtitulo: parcial.subtitulo ?? identidadeAtual.subtitulo,
    versaoBruta: parcial.versaoBruta ?? identidadeAtual.versaoBruta,
  });
  return identidadeAtual;
};

export async function carregarIdentidadeSistema(): Promise<IdentidadeSistema> {
  try {
    const { data } = await api.get<
      RespostaApi<{ sistema?: string; subtitulo?: string; versao?: string }>
    >("/api/health");
    const versao = data.data?.versao?.trim();
    if (data.success && versao) {
      return aplicarIdentidadeSistema({ versaoBruta: versao });
    }
  } catch {
    // Sem o health, a UI segue sem versão inventada no frontend.
  }
  return identidadeAtual;
}

export const SISTEMA_CONFIG = {
  get titulo() {
    return identidadeAtual.titulo;
  },
  get subtitulo() {
    return identidadeAtual.subtitulo;
  },
  get versaoBruta() {
    return identidadeAtual.versaoBruta;
  },
  get versaoFormatada() {
    return identidadeAtual.versaoFormatada;
  },
  get tituloComVersao() {
    return identidadeAtual.tituloComVersao;
  },
};
