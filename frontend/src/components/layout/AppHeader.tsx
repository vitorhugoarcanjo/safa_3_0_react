////////////////////////////////////////////
// --- Header fixo no topo com tela, descrição, perfil e versão ---
////////////////////////////////////////////

// frontend/src/components/layout/AppHeader.tsx
import React from "react";
import { SISTEMA_CONFIG } from "../../config/settings";
import styles from "./AppHeader.module.css";

export interface AppHeaderProps {
  titulo: string;
  descricao?: string;
  perfil?: string;
  versao?: string;
  menuExpandido?: boolean;
}

export const AppHeader: React.FC<AppHeaderProps> = ({
  titulo,
  descricao,
  perfil,
  versao = SISTEMA_CONFIG.versaoFormatada,
  menuExpandido = false,
}) => {
  const headerClassName = menuExpandido
    ? `${styles["app-header"]} ${styles["app-header--expanded"]}`
    : styles["app-header"];

  const metaTexto = [perfil, versao].filter(Boolean).join(" · ");

  return (
    <header className={headerClassName} role="banner">
      <div className={styles["app-header__titles"]}>
        <h1 className={styles["app-header__title"]}>{titulo}</h1>
        {descricao ? (
          <span className={styles["app-header__subtitle"]}>· {descricao}</span>
        ) : null}
      </div>

      {metaTexto ? (
        <span className={styles["app-header__meta"]} title={metaTexto}>
          {metaTexto}
        </span>
      ) : null}
    </header>
  );
};