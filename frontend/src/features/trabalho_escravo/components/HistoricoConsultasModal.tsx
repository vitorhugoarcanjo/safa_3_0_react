// frontend/src/features/trabalho_escravo/components/HistoricoConsultasModal.tsx
import React from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type { ItemHistoricoTrabalhoEscravo } from "../types";
import styles from "./HistoricoConsultasModal.module.css";

interface HistoricoConsultasModalProps {
  isOpen: boolean;
  itens: ItemHistoricoTrabalhoEscravo[];
  carregando?: boolean;
  onClose: () => void;
  onReconsultar: (item: ItemHistoricoTrabalhoEscravo) => void | Promise<void>;
}

function formatarDataHora(valor?: string | null): string {
  const bruto = (valor || "").trim();
  if (!bruto) return "-";

  const matchSql = bruto.match(
    /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/
  );
  if (matchSql) {
    const [, ano, mes, dia, hora, minuto] = matchSql;
    return `${dia}/${mes}/${ano} ${hora}:${minuto}`;
  }

  const data = new Date(bruto);
  if (Number.isNaN(data.getTime())) return bruto;

  return data.toLocaleString("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

export const HistoricoConsultasModal: React.FC<HistoricoConsultasModalProps> = ({
  isOpen,
  itens,
  carregando = false,
  onClose,
  onReconsultar,
}) => {
  const itensExibidos = itens.slice(0, 5);

  return (
    <Modal
      isOpen={isOpen}
      title="Últimas 5 consultas · Trabalho Escravo"
      subtitle="Consultas recentes por CPF/CNPJ com o total de ocorrências encontradas."
      size="xl"
      onClose={onClose}
      footer={
        <Button type="button" variant="secondary" size="sm" onClick={onClose}>
          Fechar
        </Button>
      }
    >
      
      {carregando ? (
        <div className={styles.lista} aria-busy="true" aria-label="Carregando histórico">
          <div className={styles.skeleton} />
          <div className={styles.skeleton} />
          <div className={styles.skeleton} />
        </div>
      ) : itensExibidos.length === 0 ? (
        <div className={styles.estadoVazio}>
          <strong className={styles.tituloEstado}>
            Nenhuma consulta recente encontrada
          </strong>
          <p className={styles.textoEstado}>
            As consultas realizadas neste módulo aparecerão aqui com seus
            parâmetros completos.
          </p>
        </div>
      ) : (
        <div className={styles.lista}>
          {itensExibidos.map((item) => {
            const documento = (item.cnpjcpf || "").trim();
            const podeReconsultar = Boolean(documento);
            const qtd = Number(item.qtd_trabalho_escravo || 0);
            const restricao = qtd > 0;
            const statusLabel = restricao
              ? `${qtd} OCORRÊNCIA(S)`
              : (item.status_geral || "SEM OCORRÊNCIA").toUpperCase();

            return (
              <article key={item.id} className={styles.cardConsulta}>
                <div className={styles.topoCard}>
                  <div className={styles.metaGrupo}>
                    <span
                      className={`${styles.badgeStatus} ${
                        restricao ? styles.statusRestricao : styles.statusNeutro
                      }`}
                    >
                      {statusLabel}
                    </span>
                    <span className={styles.metaItem}>
                      Última atualização:{" "}
                      <strong>{formatarDataHora(item.timestamp)}</strong>
                    </span>
                  </div>

                  {podeReconsultar && (
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={() => void onReconsultar(item)}
                    >
                      <RotateCcw size={14} strokeWidth={1.75} />
                      Consultar novamente
                    </Button>
                  )}
                </div>

                <div className={styles.boxCar}>
                  <span className={styles.rotulo}>CPF / CNPJ</span>
                  <strong className={styles.valorDestaque}>
                    {documento || "-"}
                  </strong>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </Modal>
  );
};