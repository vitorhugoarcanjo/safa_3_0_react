// frontend/src/components/ui/select/Select.tsx
////////////////////////////////////////////
// --- Lista de seleção (mesmo visual do Input) ---
////////////////////////////////////////////

import React from "react";

import inputStyles from "../input/Input.module.css";
import type { InputSize } from "../input/Input";
import styles from "./Select.module.css";

export interface SelectProps
  extends Omit<React.SelectHTMLAttributes<HTMLSelectElement>, "size"> {
  label: string;
  id: string;
  size?: InputSize;
  /** true = só pinta de vermelho | texto = pinta e mostra a mensagem abaixo */
  error?: boolean | string;
  hint?: React.ReactNode;
  /** Classe extra para o bloco todo (label + campo), útil para largura */
  groupClassName?: string;
}

const ChevronIcon: React.FC = () => (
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
    <polyline points="6 9 12 15 18 9" />
  </svg>
);

export const Select: React.FC<SelectProps> = ({
  label,
  id,
  size = "md",
  error,
  hint,
  groupClassName = "",
  className = "",
  disabled,
  children,
  "aria-describedby": ariaDescribedBy,
  ...rest
}) => {
  const hasError = Boolean(error);
  const errorMessage = typeof error === "string" ? error : "";

  const describedBy =
    [
      ariaDescribedBy,
      errorMessage ? `${id}-error` : "",
      hint && !errorMessage ? `${id}-hint` : "",
    ]
      .filter(Boolean)
      .join(" ") || undefined;

  const selectClasses = [
    inputStyles.input,
    styles.select,
    size === "sm" ? inputStyles.sm : "",
    hasError ? inputStyles.inputError : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={`${inputStyles.group} ${groupClassName}`.trim()}>
      <label
        htmlFor={id}
        className={`${inputStyles.label} ${
          hasError ? inputStyles.labelError : ""
        }`.trim()}
      >
        {label}
      </label>
      <div className={`${inputStyles.fieldWrapper} ${styles.selectWrap}`}>
        <select
          id={id}
          disabled={disabled}
          className={selectClasses}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          {...rest}
        >
          {children}
        </select>
        <span className={styles.chevron} aria-hidden="true">
          <ChevronIcon />
        </span>
      </div>
      {errorMessage && (
        <span id={`${id}-error`} className={inputStyles.errorText} role="alert">
          {errorMessage}
        </span>
      )}
      {hint && !errorMessage && (
        <span id={`${id}-hint`} className={inputStyles.hint}>
          {hint}
        </span>
      )}
    </div>
  );
};