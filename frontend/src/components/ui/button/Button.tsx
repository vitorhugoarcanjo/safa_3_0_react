// frontend/src/components/ui/button/Button.tsx
////////////////////////////////////////////
// --- Botão global reutilizável ---
////////////////////////////////////////////

import React from "react";

import styles from "./Button.module.css";

// "dangerSoft"  = vermelho suave, para ações destrutivas de destaque.
// "ghost"       = sem borda/fundo em repouso, para ações repetidas em tabelas.
// "ghostDanger" = igual ao ghost, mas fica vermelho no hover (excluir em tabelas).
export type ButtonVariant =
  | "primary"
  | "secondary"
  | "danger"
  | "dangerSoft"
  | "ghost"
  | "ghostDanger";
export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Botão quadrado só com ícone. Sempre passe aria-label (e title) ao usar. */
  iconOnly?: boolean;
  isLoading?: boolean;
  loadingText?: string;
  /** Quando informado, renderiza um link com o mesmo visual do botão. */
  href?: string;
  target?: string;
  rel?: string;
}

const CLASSE_VARIANTE: Record<ButtonVariant, string> = {
  primary: styles.primary,
  secondary: styles.secondary,
  danger: styles.danger,
  dangerSoft: styles.dangerSoft,
  ghost: styles.ghost,
  ghostDanger: styles.ghostDanger,
};

const CLASSE_TAMANHO: Record<ButtonSize, string> = {
  sm: styles.sm,
  md: "",
  lg: styles.lg,
};

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  iconOnly = false,
  isLoading = false,
  loadingText = "Carregando...",
  disabled,
  children,
  className = "",
  href,
  target,
  rel,
  ...rest
}) => {
  const classes = [
    styles.btn,
    CLASSE_VARIANTE[variant],
    CLASSE_TAMANHO[size],
    iconOnly ? styles.iconOnly : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  if (href && !disabled && !isLoading) {
    return (
      <a
        href={href}
        target={target}
        rel={rel}
        className={classes}
        title={rest.title}
        aria-label={rest["aria-label"]}
      >
        {children}
      </a>
    );
  }

  return (
    <button
      type={rest.type || "button"}
      className={classes}
      disabled={disabled || isLoading}
      aria-busy={isLoading || undefined}
      {...rest}
    >
      {isLoading ? (
        <>
          <span className={styles.spinner} aria-hidden="true" />
          {loadingText}
        </>
      ) : (
        children
      )}
    </button>
  );
};