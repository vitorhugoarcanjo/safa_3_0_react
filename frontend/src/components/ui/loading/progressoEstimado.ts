// frontend/src/components/ui/loading/progressoEstimado.ts
////////////////////////////////////////////
// --- Estimativa de progresso do LoadingModal ---
////////////////////////////////////////////
//
// O sistema não sabe quanto falta de verdade, então a barra APRENDE:
// - Cada vez que uma operação termina, a duração é guardada (por chave) no navegador.
// - Na próxima vez, a barra é calculada em cima da MEDIANA das últimas durações:
//   chega em ~85% no tempo esperado e nunca passa de 97% até o processo terminar.
// - Sem histórico, assume DURACAO_PADRAO_MS.
//
// Funções puras + localStorage protegido por try/catch (pode estar bloqueado ou vazio).

export const DURACAO_PADRAO_MS = 3000;
export const DURACAO_MINIMA_MS = 400;
export const DURACAO_MAXIMA_MS = 60_000;
export const MAX_AMOSTRAS = 8;

const CHAVE_STORAGE = "safa:loading:duracoes:v1";
const TETO_PROGRESSO = 97; // a barra nunca passa disso antes do fim real
const FATOR_CURVA = 2.09; // com isso, no tempo esperado a barra está em ~85%

type Historico = Record<string, number[]>;

const limitar = (valor: number, minimo: number, maximo: number): number =>
  Math.min(maximo, Math.max(minimo, valor));

const ehDuracaoValida = (valor: unknown): valor is number =>
  typeof valor === "number" && Number.isFinite(valor) && valor > 0;

export const mediana = (valores: number[]): number => {
  const ordenados = [...valores].sort((a, b) => a - b);
  const meio = Math.floor(ordenados.length / 2);
  return ordenados.length % 2 === 0
    ? (ordenados[meio - 1] + ordenados[meio]) / 2
    : ordenados[meio];
};

const lerHistorico = (): Historico => {
  try {
    const bruto = window.localStorage.getItem(CHAVE_STORAGE);
    if (!bruto) return {};
    const dado: unknown = JSON.parse(bruto);
    return dado && typeof dado === "object" && !Array.isArray(dado)
      ? (dado as Historico)
      : {};
  } catch {
    return {};
  }
};

/** Duração esperada (ms) da operação, pela mediana das últimas execuções. */
export const estimarDuracao = (chave: string): number => {
  const amostras = lerHistorico()[chave];
  if (!Array.isArray(amostras)) return DURACAO_PADRAO_MS;

  const validas = amostras.filter(ehDuracaoValida);
  if (validas.length === 0) return DURACAO_PADRAO_MS;

  return limitar(mediana(validas), DURACAO_MINIMA_MS, DURACAO_MAXIMA_MS);
};

/** Guarda quanto a operação demorou (mantém só as últimas MAX_AMOSTRAS). */
export const registrarDuracao = (chave: string, duracaoMs: number): void => {
  if (!ehDuracaoValida(duracaoMs)) return;

  try {
    const historico = lerHistorico();
    const anteriores = Array.isArray(historico[chave])
      ? historico[chave].filter(ehDuracaoValida)
      : [];
    historico[chave] = [...anteriores, Math.round(duracaoMs)].slice(-MAX_AMOSTRAS);
    window.localStorage.setItem(CHAVE_STORAGE, JSON.stringify(historico));
  } catch {
    // storage indisponível: a barra continua funcionando com a duração padrão
  }
};

/**
 * Progresso (0 a 97) para o tempo decorrido. Curva suave: começa rápida, chega perto de
 * 85% no tempo esperado e desacelera depois, sem nunca chegar a 100%.
 */
export const calcularProgresso = (decorridoMs: number, esperadoMs: number): number => {
  if (decorridoMs <= 0 || esperadoMs <= 0) return 0;
  const razao = decorridoMs / esperadoMs;
  return TETO_PROGRESSO * (1 - Math.exp(-FATOR_CURVA * razao));
};