// frontend/src/contexts/ToastContext.tsx
////////////////////////////////////////////
// --- Contexto Toast sem duplicar e com timer confiável ---
////////////////////////////////////////////

import React, {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
} from "react";

import { ToastContainer } from "../components/ui/toast/ToastContainer";
import { TOAST_DURATION_MS, TOAST_ERROR_DURATION_MS } from "../constants";

export type TipoToast = "success" | "error" | "warning" | "info";

export interface ToastItem {
  id: string;
  type: TipoToast;
  message: string;
  durationMs: number;
  cycle: number;
}

interface ToastContextValue {
  toasts: ToastItem[];
  showToast: (
    message: string,
    type?: TipoToast,
    durationMs?: number,
    cooldownMs?: number
  ) => void;
  toastSuccess: (message: string) => void;
  toastError: (message: string) => void;
  toastWarning: (message: string) => void;
  toastInfo: (message: string) => void;
  removeToast: (id: string) => void;
}

const ToastContext = createContext<ToastContextValue | undefined>(undefined);

const criarIdToast = () =>
  `toast-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const toastsRef = useRef<ToastItem[]>([]);
  toastsRef.current = toasts;

  const timersRef = useRef(new Map<string, number>());
  const bloqueioAteRef = useRef(new Map<string, number>());

  const clearTimer = useCallback((id: string) => {
    const timerId = timersRef.current.get(id);
    if (timerId !== undefined) {
      window.clearTimeout(timerId);
      timersRef.current.delete(id);
    }
  }, []);

  const removeToast = useCallback(
    (id: string) => {
      clearTimer(id);
      setToasts((prev) => prev.filter((item) => item.id !== id));
    },
    [clearTimer]
  );

  const scheduleRemoval = useCallback(
    (id: string, durationMs: number) => {
      clearTimer(id);
      if (durationMs > 0) {
        const timerId = window.setTimeout(() => {
          timersRef.current.delete(id);
          setToasts((prev) => prev.filter((item) => item.id !== id));
        }, durationMs);
        timersRef.current.set(id, timerId);
      }
    },
    [clearTimer]
  );

  const showToast = useCallback(
    (
      message: string,
      type: TipoToast = "info",
      durationMs = TOAST_DURATION_MS,
      cooldownMs?: number
    ) => {
      const normalized = message.trim();
      if (!normalized) return;

      const chave = `${type}::${normalized}`;
      const agora = Date.now();

      // Se ainda está visível na tela, não dispara de novo enquanto o tempo não acabar
      const jaVisivel = toastsRef.current.some(
        (item) => item.type === type && item.message === normalized
      );
      if (jaVisivel) return;

      // Se ainda está dentro do prazo de bloqueio/cooldown, ignora
      const bloqueioAte = bloqueioAteRef.current.get(chave) ?? 0;
      if (agora < bloqueioAte) return;

      const tempoBloqueio = cooldownMs ?? Math.max(durationMs, 0);
      if (tempoBloqueio > 0) {
        bloqueioAteRef.current.set(chave, agora + tempoBloqueio);
        window.setTimeout(() => {
          if ((bloqueioAteRef.current.get(chave) ?? 0) <= Date.now()) {
            bloqueioAteRef.current.delete(chave);
          }
        }, tempoBloqueio + 50);
      }

      const id = criarIdToast();
      scheduleRemoval(id, durationMs);
      setToasts((prev) => [
        ...prev,
        { id, type, message: normalized, durationMs, cycle: 1 },
      ]);
    },
    [scheduleRemoval]
  );

  const toastSuccess = useCallback(
    (message: string) => showToast(message, "success"),
    [showToast]
  );

  const toastError = useCallback(
    (message: string) => showToast(message, "error", TOAST_ERROR_DURATION_MS),
    [showToast]
  );

  const toastWarning = useCallback(
    (message: string) => showToast(message, "warning"),
    [showToast]
  );

  const toastInfo = useCallback(
    (message: string) => showToast(message, "info"),
    [showToast]
  );

  return (
    <ToastContext.Provider
      value={{
        toasts,
        showToast,
        toastSuccess,
        toastError,
        toastWarning,
        toastInfo,
        removeToast,
      }}
    >
      {children}
      <ToastContainer toasts={toasts} onClose={removeToast} />
    </ToastContext.Provider>
  );
};

export function useToastContext(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToastContext deve ser usado dentro de ToastProvider.");
  }
  return ctx;
}