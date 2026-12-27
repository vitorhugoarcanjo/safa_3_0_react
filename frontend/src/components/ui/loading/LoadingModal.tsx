// frontend/src/components/ui/loading/LoadingModal.tsx
////////////////////////////////////////////
// --- Modal de carregamento bloqueante ---
////////////////////////////////////////////
//
// Barra de progresso (3 modos):
// 1) `progress` informado (0 a 100): mostra exatamente esse valor (progresso real).
// 2) Sem `progress`: barra ADAPTATIVA. Aprende quanto cada operação costuma demorar neste
//    navegador (mediana das últimas execuções, ver progressoEstimado.ts) e enche nesse
//    ritmo: ~85% no tempo esperado, no máximo 97% até o processo realmente terminar.
// 3) Sem histórico ainda: assume 3s e passa a aprender a partir da primeira execução.
//
// Em todos os modos, a barra só vai a 100% quando `isOpen` vira false (processo concluído).
// A operação é identificada por `chave` (padrão: o próprio `title`).

import React, { useEffect, useId, useRef, useState } from "react";
import { TreePine } from "lucide-react";
import styles from "./LoadingModal.module.css";
import {
  calcularProgresso,
  DURACAO_PADRAO_MS,
  estimarDuracao,
  registrarDuracao,
} from "./progressoEstimado";

export interface LoadingModalProps {
  isOpen: boolean;
  title?: string;
  subtitle?: string;
  /** Opcional: progresso real de 0 a 100. Sem ele, a barra usa a estimativa adaptativa. */
  progress?: number;
  /**
   * Opcional: identifica a operação para aprender a duração (ex.: "car:importar-lote").
   * Padrão: o `title`. Use quando duas telas usam o mesmo título para operações diferentes.
   */
  chave?: string;
}

// O card só fica visível depois de 0.12s (animation-delay no CSS). Se o processo termina
// antes disso, o modal nunca chegou a aparecer e some na hora, sem "piscar".
const ATRASO_VISIVEL_MS = 150;
// Tempo para a barra completar em 100% e o modal desaparecer.
const DURACAO_CONCLUSAO_MS = 420;
const INTERVALO_ATUALIZACAO_MS = 120;
// Aviso "demorando mais que o normal": passou de 8s E de 2,5x o tempo esperado.
const LIMITE_AVISO_MS = 8000;
const FATOR_AVISO = 2.5;

const limitar = (valor: number): number => Math.min(100, Math.max(0, valor));

export const LoadingModal: React.FC<LoadingModalProps> = ({
  isOpen,
  title = "Carregando SAFA...",
  subtitle = "Preparando módulos e páginas do sistema.",
  progress,
  chave,
}) => {
  const idTitulo = useId();
  const idSubtitulo = useId();

  const [montado, setMontado] = useState<boolean>(isOpen);
  const [concluindo, setConcluindo] = useState<boolean>(false);
  const [estimado, setEstimado] = useState<number>(0);
  const [demorando, setDemorando] = useState<boolean>(false);

  const abertoEmRef = useRef<number>(0);
  const esperadoRef = useRef<number>(DURACAO_PADRAO_MS);
  const chaveRef = useRef<string>("");
  const timerSaidaRef = useRef<number | null>(null);

  const limparTimerSaida = () => {
    if (timerSaidaRef.current !== null) {
      window.clearTimeout(timerSaidaRef.current);
      timerSaidaRef.current = null;
    }
  };

  useEffect(() => {
    if (isOpen) {
      limparTimerSaida();

      const chaveAtual = chave ?? title;
      chaveRef.current = chaveAtual;
      esperadoRef.current = estimarDuracao(chaveAtual);
      abertoEmRef.current = Date.now();

      setConcluindo(false);
      setEstimado(0);
      setDemorando(false);
      setMontado(true);

      const intervalo = window.setInterval(() => {
        const decorrido = Date.now() - abertoEmRef.current;
        setEstimado(calcularProgresso(decorrido, esperadoRef.current));
        setDemorando(
          decorrido > Math.max(LIMITE_AVISO_MS, esperadoRef.current * FATOR_AVISO)
        );
      }, INTERVALO_ATUALIZACAO_MS);

      return () => window.clearInterval(intervalo);
    }

    if (abertoEmRef.current === 0) return;

    const duracao = Date.now() - abertoEmRef.current;
    registrarDuracao(chaveRef.current, duracao);
    abertoEmRef.current = 0;

    if (duracao <= ATRASO_VISIVEL_MS) {
      setMontado(false);
      return;
    }

    setDemorando(false);
    setConcluindo(true);
    timerSaidaRef.current = window.setTimeout(() => {
      setMontado(false);
      setConcluindo(false);
      timerSaidaRef.current = null;
    }, DURACAO_CONCLUSAO_MS);
  }, [isOpen]); // eslint-disable-line react-hooks/exhaustive-deps -- chave/title só valem no instante da abertura

  useEffect(() => limparTimerSaida, []);

  if (!montado) return null;

  const valor = concluindo
    ? 100
    : progress !== undefined
      ? limitar(progress)
      : estimado;

  return (
    <div
      className={`${styles.backdrop} ${concluindo ? styles.saindo : ""}`.trim()}
      role="dialog"
      aria-modal="true"
      aria-busy={!concluindo}
      aria-live="polite"
      aria-labelledby={idTitulo}
      aria-describedby={idSubtitulo}
    >
      <div className={styles.card}>
        <div className={styles.marca} aria-hidden="true">
          <span className={styles.anel} />
          <TreePine className={styles.icone} size={22} strokeWidth={1.75} />
        </div>

        <h3 id={idTitulo} className={styles.title}>
          {title}
        </h3>
        <p id={idSubtitulo} className={styles.subtitle}>
          {subtitle}
        </p>

        {demorando && progress === undefined && !concluindo ? (
          <p className={styles.aviso} role="status">
            Isso está demorando mais que o normal. Aguarde...
          </p>
        ) : null}

        {progress !== undefined && !concluindo ? (
          <p className={styles.percentual}>{Math.round(limitar(progress))}%</p>
        ) : null}

        <div className={styles.track} aria-hidden="true">
          <div
            className={styles.bar}
            style={{ transform: `scaleX(${valor / 100})` }}
          />
        </div>
      </div>
    </div>
  );
};