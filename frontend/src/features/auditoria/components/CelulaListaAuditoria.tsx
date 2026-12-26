import React from "react";
import styles from "./CelulaListaAuditoria.module.css";

interface CelulaListaAuditoriaProps {
  itens: string[];
  vazio?: string;
}

export const CelulaListaAuditoria: React.FC<CelulaListaAuditoriaProps> = ({
  itens,
  vazio = "-",
}) => {
  if (itens.length === 0) {
    return <span className={styles.textoTruncado}>{vazio}</span>;
  }

  const principal = itens[0];
  const extras = itens.length - 1;
  const titulo = itens.join("\n");

  return (
    <span className={styles.celula} title={titulo}>
      <span className={styles.textoTruncado}>{principal}</span>
      {extras > 0 ? (
        <span className={styles.mais} aria-label={`Mais ${extras} item(ns)`}>
          +{extras}
        </span>
      ) : null}
    </span>
  );
};
