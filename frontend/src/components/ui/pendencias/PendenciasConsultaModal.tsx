// frontend/src/components/ui/pendencias/PendenciasConsultaModal.tsx
import React from "react";
import { RotateCcw, Trash2 } from "lucide-react";
import { Button } from "../button/Button";
import { Modal } from "../modal/Modal";
import styles from "./PendenciasConsultaModal.module.css";

export interface ItemDistanciaPendencia {
  id: string | number;
  origem: string;
  destino: string;
  distanciaKm: number;
  status?: string | null;
}

interface PendenciasConsultaModalProps {
  isOpen: boolean;
  carEstadual?: string | null;
  carFederal?: string | null;
  totalTrabalhoEscravo: number;
  cpfsTrabalhoEscravo: string[];
  totalDistancia: number;
  calculosDistancia?: ItemDistanciaPendencia[];
  origensDistancia?: string[];
  carregando?: boolean;
  onRetomar: () => void;
  onLimpar: () => void;
}

function verificarAprovacaoDistancia(status?: string | null): boolean {
  const normalizado = String(status ?? "")
    .trim()
    .toUpperCase();

  if (!normalizado) return true;

  return (
    !normalizado.includes("REPROV") &&
    !normalizado.includes("NAO_APROV") &&
    !normalizado.includes("NÃO_APROV") &&
    !normalizado.includes("RESTRIC") &&
    !normalizado.includes("RESTRIÇ") &&
    !normalizado.includes("FORA") &&
    !normalizado.includes("BLOQUE")
  );
}

export const PendenciasConsultaModal: React.FC<PendenciasConsultaModalProps> = ({
  isOpen,
  carEstadual,
  carFederal,
  totalTrabalhoEscravo,
  cpfsTrabalhoEscravo,
  totalDistancia,
  calculosDistancia = [],
  origensDistancia = [],
  carregando = false,
  onRetomar,
  onLimpar,
}) => {
  const origemEstadual = (carEstadual || "").trim();
  const origemFederal = (carFederal || "").trim();
  const origemFallback =
    origensDistancia.find(Boolean) ||
    calculosDistancia.find((c) => c.origem?.trim())?.origem?.trim() ||
    "";

  const temOrigem = Boolean(origemEstadual || origemFederal || origemFallback);
  const qtdTrabalhoEscravo =
    totalTrabalhoEscravo > 0 ? totalTrabalhoEscravo : cpfsTrabalhoEscravo.length;
  const qtdDistancia =
    calculosDistancia.length > 0 ? calculosDistancia.length : totalDistancia;

  return (
    <Modal
      isOpen={isOpen}
      title="Consulta pendente encontrada"
      subtitle="Escolha retomar os dados salvos ou limpar para iniciar uma nova consulta sem resíduos."
      size="md"
      closeOnOverlayClick={false}
      closeDisabled={carregando}
      onClose={onLimpar}
      footer={
        <div className={styles.rodapeAcoes}>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={onLimpar}
            disabled={carregando}
          >
            <Trash2 size={14} strokeWidth={1.75} />
            Limpar
          </Button>
          <Button
            type="button"
            variant="primary"
            size="sm"
            onClick={onRetomar}
            disabled={carregando}
          >
            <RotateCcw size={14} strokeWidth={1.75} />
            Retomar consulta
          </Button>
        </div>
      }
    >
      <div className={styles.container}>
        <section className={styles.blocoOrigem}>
          <span className={styles.rotuloTopo}>CAR consultado / Origem</span>
          {temOrigem ? (
            <div className={styles.listaOrigem}>
              {origemEstadual && (
                <div className={styles.linhaOrigem}>
                  <span className={styles.badgeCar}>Estadual</span>
                  <code className={styles.codigoCar}>{origemEstadual}</code>
                </div>
              )}
              {origemFederal && (
                <div className={styles.linhaOrigem}>
                  <span className={styles.badgeCar}>Federal</span>
                  <code className={styles.codigoCar}>{origemFederal}</code>
                </div>
              )}
              {!origemEstadual && !origemFederal && origemFallback && (
                <div className={styles.linhaOrigem}>
                  <span className={styles.badgeCar}>Origem</span>
                  <code className={styles.codigoCar}>{origemFallback}</code>
                </div>
              )}
            </div>
          ) : (
            <span className={styles.vazioLinha}>
              Nenhum CAR de origem salvo (apenas registros auxiliares).
            </span>
          )}
        </section>

        <section className={styles.secao}>
          <div className={styles.cabecalhoSecao}>
            <h4 className={styles.tituloSecao}>Trabalho Escravo</h4>
            <span className={styles.contador}>{qtdTrabalhoEscravo}</span>
          </div>

          {cpfsTrabalhoEscravo.length > 0 ? (
            <ul className={styles.listaLinhas}>
              {cpfsTrabalhoEscravo.map((doc, idx) => (
                <li key={`${doc}-${idx}`} className={styles.linhaDetalhe}>
                  <span className={styles.tipoLinha}>CPF / CNPJ</span>
                  <strong className={styles.valorLinha}>{doc}</strong>
                </li>
              ))}
            </ul>
          ) : (
            <p className={styles.vazioLinha}>
              {qtdTrabalhoEscravo > 0
                ? `${qtdTrabalhoEscravo} consulta(s) de trabalho escravo salva(s).`
                : "Nenhuma consulta de trabalho escravo salva."}
            </p>
          )}
        </section>

        <section className={styles.secao}>
          <div className={styles.cabecalhoSecao}>
            <h4 className={styles.tituloSecao}>Cálculos de Distância</h4>
            <span className={styles.contador}>{qtdDistancia}</span>
          </div>

          {calculosDistancia.length > 0 ? (
            <ul className={styles.listaLinhas}>
              {calculosDistancia.map((calc) => {
                const aprovado = verificarAprovacaoDistancia(calc.status);
                const kmFormatado = Number(calc.distanciaKm ?? 0).toFixed(2);

                return (
                  <li key={String(calc.id)} className={styles.linhaDetalhe}>
                    <div className={styles.parDistancia}>
                      <span className={styles.tipoLinha}>Destino</span>
                      <strong className={styles.valorLinha}>
                        {calc.destino || "-"}
                      </strong>
                    </div>
                    <span className={styles.metaDistancia}>
                      {kmFormatado} km ·{" "}
                      <strong
                        className={
                          aprovado ? styles.statusOk : styles.statusNaoOk
                        }
                      >
                        {aprovado ? "Aprovado" : "Não aprovado"}
                      </strong>
                    </span>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className={styles.vazioLinha}>
              {qtdDistancia > 0
                ? `${qtdDistancia} cálculo(s) de distância salvo(s).`
                : "Nenhum cálculo de distância salvo."}
            </p>
          )}
        </section>
      </div>
    </Modal>
  );
};