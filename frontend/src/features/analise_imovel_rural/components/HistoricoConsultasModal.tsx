// frontend/src/features/analise_imovel_rural/components/HistoricoConsultasModal.tsx
import React from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type { ItemHistoricoAnaliseImovelRural } from "../types";
import styles from "./HistoricoConsultasModal.module.css";

interface HistoricoConsultasModalProps {
  isOpen: boolean;
  itens: ItemHistoricoAnaliseImovelRural[];
  carregando?: boolean;
  onClose: () => void;
  onReconsultar: (item: ItemHistoricoAnaliseImovelRural) => void | Promise<void>;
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
      title="Últimas 5 consultas · Análise Ambiental de Imóvel Rural"
      subtitle="Consultas recentes com os CARs informados e o total de registros encontrados."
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
            const carEst = (item.car_estadual || "").trim() || "-";
            const carFed = (item.car_federal || "").trim() || "-";
            const podeReconsultar = Boolean(
              (item.car_estadual || "").trim() ||
                (item.car_federal || "").trim()
            );

            const temTotal =
              item.total_registros !== null && item.total_registros !== undefined;
            const total = Number(item.total_registros ?? 0);
            const statusLabel = !temTotal
              ? "CONSULTADO"
              : total > 0
                ? `${total} REGISTRO(S)`
                : "SEM REGISTROS";

            return (
              <article key={item.id} className={styles.cardConsulta}>
                <div className={styles.topoCard}>
                  <div className={styles.metaGrupo}>
                    <span
                      className={`${styles.badgeStatus} ${
                        temTotal && total > 0
                          ? styles.statusAprovado
                          : styles.statusNeutro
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

                <div className={styles.gridCarTopo}>
                  <div className={styles.boxCar}>
                    <span className={styles.rotulo}>CAR Estadual</span>
                    <strong className={styles.valorDestaque}>{carEst}</strong>
                  </div>
                  <div className={styles.boxCar}>
                    <span className={styles.rotulo}>CAR Federal</span>
                    <strong className={styles.valorDestaque}>{carFed}</strong>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </Modal>
  );
};