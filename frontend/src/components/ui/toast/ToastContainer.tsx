// frontend/src/components/ui/toast/ToastContainer.tsx
////////////////////////////////////////////
// --- Toast limpo no topo centralizado ---
////////////////////////////////////////////

import React from "react";

import type { ToastItem } from "../../../contexts/ToastContext";
import styles from "./ToastContainer.module.css";

interface ToastContainerProps {
  toasts: ToastItem[];
  onClose: (id: string) => void;
}

export const ToastContainer: React.FC<ToastContainerProps> = ({ toasts, onClose }) => {
  if (toasts.length === 0) return null;

  return (
    <div
      className={styles.wrapper}
      role="region"
      aria-live="polite"
      aria-label="Notificações"
    >
      {toasts.map((item) => (
        <div
          key={item.id}
          className={`${styles.toast} ${styles[item.type]}`}
          style={{ "--toast-duration": `${item.durationMs}ms` } as React.CSSProperties}
        >
          <span className={styles.indicator} aria-hidden="true" />
          <span className={styles.message}>{item.message}</span>
          <button
            type="button"
            className={styles.close}
            onClick={() => onClose(item.id)}
            aria-label="Fechar notificação"
          >
            ×
          </button>
          {item.durationMs > 0 && (
            <span
              key={`${item.id}-${item.cycle}`}
              className={styles.progress}
              aria-hidden="true"
            />
          )}
        </div>
      ))}
    </div>
  );
};