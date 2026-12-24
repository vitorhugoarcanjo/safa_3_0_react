// frontend/src/features/protocolo_primi/components/HistoricoConsultasModal.tsx
import React from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type { ItemHistoricoProtocoloPrimi } from "../types";
import { formatarCpfCnpj } from "../utils/formatarCpfCnpj";
import styles from "./HistoricoConsultasModal.module.css";

interface HistoricoConsultasModalProps {
  isOpen: boolean;
  itens: ItemHistoricoProtocoloPrimi[];
  carregando?: boolean;
  onClose: () => void;
  onReconsultar: (item: ItemHistoricoProtocoloPrimi) => void | Promise<void>;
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

function listarDocumentosItem(item: ItemHistoricoProtocoloPrimi): string[] {
  const bruto = String(item.cnpjcpf ?? "");
  const lista = bruto
    .split(/[,;\n|]+/)
    .map((parte) => parte.trim())
    .filter(Boolean);

  return Array.from(new Set(lista.map((doc) => formatarCpfCnpj(doc))));
}

function listarDestinosItem(item: ItemHistoricoProtocoloPrimi): string[] {
  const raw = item.fazendas_destino as unknown;
  const listaBruta: unknown[] = Array.isArray(raw)
    ? raw
    : typeof raw === "string"
      ? raw.split(/[,;\n|]+/)
      : [];

  return Array.from(
    new Set(
      listaBruta
        .map((dest) => String(dest ?? "").trim().toUpperCase())
        .filter(Boolean)
    )
  );
}

export const HistoricoConsultasModal: React.FC<
  HistoricoConsultasModalProps
> = ({ isOpen, itens, carregando = false, onClose, onReconsultar }) => {
  const itensExibidos = itens.slice(0, 5);

  return (
    <Modal
      isOpen={isOpen}
      title="Últimas 5 consultas · Protocolo Primi"
      subtitle="Registro consolidado por CAR de origem com atualização incremental de CPFs/CNPJs e propriedades de destino."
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
            const documentos = listarDocumentosItem(item);
            const destinos = listarDestinosItem(item);
            const podeReconsultar = Boolean(
              (item.car_estadual || "").trim() ||
                (item.car_federal || "").trim()
            );

            const aprovado = item.aprovado_geral;
            const statusLabel =
              aprovado === true
                ? "APROVADO GERAL"
                : aprovado === false
                  ? "RESTRIÇÃO DETECTADA"
                  : "CONSULTADO";

            return (
              <article key={item.id} className={styles.cardConsulta}>
                <div className={styles.topoCard}>
                  <div className={styles.metaGrupo}>
                    <span
                      className={`${styles.badgeStatus} ${
                        aprovado === true
                          ? styles.statusAprovado
                          : aprovado === false
                            ? styles.statusRestricao
                            : styles.statusNeutro
                      }`}
                    >
                      {statusLabel}
                    </span>
                    <span className={styles.metaItem}>
                      Última atualização:{" "}
                      <strong>{formatarDataHora(item.timestamp)}</strong>
                    </span>
                    {typeof item.total_registros === "number" && (
                      <span className={styles.metaItem}>
                        Registros: <strong>{item.total_registros}</strong>
                      </span>
                    )}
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
                    <span className={styles.rotulo}>CAR Estadual (Origem)</span>
                    <strong className={styles.valorDestaque}>{carEst}</strong>
                  </div>
                  <div className={styles.boxCar}>
                    <span className={styles.rotulo}>CAR Federal (Origem)</span>
                    <strong className={styles.valorDestaque}>{carFed}</strong>
                  </div>
                </div>

                <div className={styles.gridDetalhes}>
                  <div className={styles.boxDetalhe}>
                    <span className={styles.rotulo}>
                      CPF / CNPJ — Trabalho Escravo ({documentos.length})
                    </span>
                    {documentos.length > 0 ? (
                      <ul className={styles.listaVisual}>
                        {documentos.map((doc, idx) => (
                          <li
                            key={`${item.id}-doc-${idx}`}
                            className={styles.linhaVisual}
                          >
                            <span className={styles.indiceItem}>{idx + 1}.</span>
                            <strong className={styles.textoItem}>{doc}</strong>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.valorTexto}>-</p>
                    )}
                  </div>

                  <div className={styles.boxDetalhe}>
                    <span className={styles.rotulo}>
                      Propriedades auxiliares / Destino ({destinos.length})
                    </span>
                    {destinos.length > 0 ? (
                      <ul className={styles.listaVisual}>
                        {destinos.map((destino, idx) => (
                          <li
                            key={`${item.id}-dest-${idx}`}
                            className={styles.linhaVisual}
                          >
                            <span className={styles.indiceItem}>{idx + 1}.</span>
                            <strong className={styles.textoItem}>
                              {destino}
                            </strong>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.valorTexto}>-</p>
                    )}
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