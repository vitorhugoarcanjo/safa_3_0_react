// frontend/src/components/ui/input/Input.tsx
// --- Campo de entrada (ver senha, limpar, bloqueio, erro, dica) ---

import React, { useEffect, useRef, useState } from "react";

import styles from "./Input.module.css";

// "md" = 44px (formulários, login) | "sm" = 40px (filtros de telas de consulta)
export type InputSize = "sm" | "md";

export interface InputProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "size"> {
  label: string;
  id: string;
  icon?: React.ReactNode;
  allowPasswordToggle?: boolean;
  size?: InputSize;
  /** Aplica o visual de campo bloqueado/travado (ex.: após consulta) */
  locked?: boolean;
  /** true = só pinta de vermelho | texto = pinta e mostra a mensagem abaixo */
  error?: boolean | string;
  /** Texto de ajuda abaixo do campo (some quando há mensagem de erro) */
  hint?: React.ReactNode;
  /** Mostra o botão "×" quando o campo tem valor (campo controlado) */
  onClear?: () => void;
  clearLabel?: string;
  /** Permite exibir o botão "×" mesmo com o input desabilitado */
  allowClearWhenDisabled?: boolean;
  /** Soma este número (ex.: contador) para fazer o campo tremer, sem recriá-lo */
  shakeSignal?: number;
  /** Classe extra para o bloco todo (label + campo), útil para largura */
  groupClassName?: string;
}

const EyeIcon: React.FC = () => (
  <svg
    width="17"
    height="17"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
    <circle cx="12" cy="12" r="3" />
  </svg>
);

const EyeOffIcon: React.FC = () => (
  <svg
    width="17"
    height="17"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a21.77 21.77 0 0 1 5.06-5.94" />
    <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a21.85 21.85 0 0 1-2.16 3.19" />
    <path d="M14.12 14.12a3 3 0 1 1-4.24-4.24" />
    <line x1="1" y1="1" x2="23" y2="23" />
  </svg>
);

const ClearIcon: React.FC = () => (
  <svg
    width="16"
    height="16"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <line x1="18" y1="6" x2="6" y2="18" />
    <line x1="6" y1="6" x2="18" y2="18" />
  </svg>
);

export const Input: React.FC<InputProps> = ({
  label,
  id,
  icon,
  type = "text",
  allowPasswordToggle,
  size = "md",
  locked = false,
  error,
  hint,
  onClear,
  clearLabel = "Limpar campo",
  allowClearWhenDisabled = false,
  shakeSignal,
  groupClassName = "",
  disabled,
  className = "",
  "aria-describedby": ariaDescribedBy,
  ...rest
}) => {
  const [showPassword, setShowPassword] = useState(false);
  const wrapperRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!shakeSignal) return;
    const el = wrapperRef.current;
    if (!el) return;
    el.classList.remove(styles.shake);
    void el.offsetWidth; // força o navegador a reiniciar a animação
    el.classList.add(styles.shake);
  }, [shakeSignal]);

  const canToggle = allowPasswordToggle ?? type === "password";
  const resolvedType =
    canToggle && type === "password"
      ? showPassword
        ? "text"
        : "password"
      : type;

  const isDisabled = Boolean(disabled || locked);
  const hasError = Boolean(error);
  const errorMessage = typeof error === "string" ? error : "";
  const hasValue = String(rest.value ?? "").length > 0;
  // O botão de limpar não aparece junto do "ver senha" (ocupam o mesmo lugar).
  const showClear =
    Boolean(onClear) &&
    hasValue &&
    (!isDisabled || allowClearWhenDisabled) &&
    !canToggle;

  const describedBy =
    [
      ariaDescribedBy,
      errorMessage ? `${id}-error` : "",
      hint && !errorMessage ? `${id}-hint` : "",
    ]
      .filter(Boolean)
      .join(" ") || undefined;

  const inputClasses = [
    styles.input,
    size === "sm" ? styles.sm : "",
    icon ? styles.withIcon : "",
    canToggle ? styles.withToggle : showClear ? styles.withClear : "",
    locked ? styles.locked : "",
    hasError ? styles.inputError : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={`${styles.group} ${groupClassName}`.trim()}>
      <label
        htmlFor={id}
        className={`${styles.label} ${hasError ? styles.labelError : ""}`.trim()}
      >
        {label}
      </label>
      <div
        ref={wrapperRef}
        className={styles.fieldWrapper}
        onAnimationEnd={() => wrapperRef.current?.classList.remove(styles.shake)}
      >
        {icon && (
          <span className={styles.icon} aria-hidden="true">
            {icon}
          </span>
        )}
        <input
          id={id}
          type={resolvedType}
          disabled={isDisabled}
          aria-disabled={locked || undefined}
          className={inputClasses}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          {...rest}
        />
        {canToggle && (
          <button
            type="button"
            className={styles.toggleBtn}
            onClick={() => setShowPassword((prev) => !prev)}
            onMouseDown={(e) => e.preventDefault()}
            disabled={isDisabled}
            tabIndex={-1}
            aria-label={showPassword ? "Ocultar senha" : "Mostrar senha"}
            title={showPassword ? "Ocultar senha" : "Mostrar senha"}
          >
            {showPassword ? <EyeOffIcon /> : <EyeIcon />}
          </button>
        )}
        {showClear && (
          <button
            type="button"
            className={styles.clearBtn}
            onClick={onClear}
            onMouseDown={(e) => e.preventDefault()}
            tabIndex={-1}
            aria-label={clearLabel}
            title={clearLabel}
          >
            <ClearIcon />
          </button>
        )}
      </div>
      {errorMessage && (
        <span id={`${id}-error`} className={styles.errorText} role="alert">
          {errorMessage}
        </span>
      )}
      {hint && !errorMessage && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
    </div>
  );
};