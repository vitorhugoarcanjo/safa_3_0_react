// frontend/src/config/sistema.ts
const versaoBruta =
  (import.meta.env.VITE_VERSAO_SISTEMA as string | undefined)?.trim() ||
  "3.0.0";

const versaoFormatada = versaoBruta.startsWith("v")
  ? versaoBruta
  : `v${versaoBruta}`;

export const SISTEMA_CONFIG = {
  titulo:
    (import.meta.env.VITE_TITULO_SISTEMA as string | undefined)?.trim() ||
    "SAFA",
  subtitulo:
    (import.meta.env.VITE_SUBTITULO_SISTEMA as string | undefined)?.trim() ||
    "Análise de Fornecedores",
  versaoBruta,
  versaoFormatada,
  tituloComVersao: `${
    (import.meta.env.VITE_TITULO_SISTEMA as string | undefined)?.trim() ||
    "SAFA"
  } ${versaoBruta}`,
} as const;