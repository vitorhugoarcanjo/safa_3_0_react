// frontend/src/features/importar_banco/components/InspecaoBancoModal.tsx
import React, { useEffect, useState } from "react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { Modal } from "../../../components/ui/modal/Modal";
import { dataLocalIso, type ContextoInspecaoModal } from "../hooks";
import styles from "./InspecaoBancoModal.module.css";

interface InspecaoBancoModalProps {
  contexto: ContextoInspecaoModal | null;
  confirmando: boolean;
  onCancelar: () => void;
  onConfirmar: (params: {
    aceitarAvisos: boolean;
    observacao: string;
    dataReferencia: string;
  }) => void;
}

export const InspecaoBancoModal: React.FC<InspecaoBancoModalProps> = ({
  contexto,
  confirmando,
  onCancelar,
  onConfirmar,
}) => {
  const [aceitarAvisos, setAceitarAvisos] = useState(false);
  const [observacao, setObservacao] = useState("");
  const [dataReferencia, setDataReferencia] = useState(dataLocalIso);

  useEffect(() => {
    if (!contexto) return;
    setAceitarAvisos(false);
    setObservacao("");
    setDataReferencia(dataLocalIso());
  }, [contexto]);

  if (!contexto) return null;

  const { modo, arquivoOriginal, inspecao } = contexto;
  const ehUpload = modo === "upload";
  const possuiAvisos = inspecao.possui_avisos;

  const titulo = ehUpload
    ? "Diagnóstico da Nova Base GeoPackage"
    : "Diagnóstico da Base GeoPackage Ativa";

  const subtitulo = ehUpload
    ? `Arquivo analisado: ${arquivoOriginal} (${inspecao.tamanho_formatado}). O banco em produção ainda não foi alterado.`
    : `Base em produção: ${arquivoOriginal} (${inspecao.tamanho_formatado}).`;

  return (
    <Modal
      isOpen={Boolean(contexto)}
      title={titulo}
      subtitle={subtitulo}
      size="lg"
      closeDisabled={confirmando}
      closeOnOverlayClick={!ehUpload}
      onClose={onCancelar}
      footer={
        <>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={confirmando}
            onClick={onCancelar}
          >
            {ehUpload ? "Cancelar e manter banco atual" : "Fechar"}
          </Button>

          {ehUpload && (
            <Button
              type="button"
              variant={possuiAvisos ? "danger" : "primary"}
              size="sm"
              isLoading={confirmando}
              loadingText="Processando base..."
              disabled={confirmando || (possuiAvisos && !aceitarAvisos)}
              onClick={() =>
                onConfirmar({
                  aceitarAvisos: !possuiAvisos || aceitarAvisos,
                  observacao,
                  dataReferencia,
                })
              }
            >
              {possuiAvisos
                ? "Continuar mesmo com avisos"
                : "Confirmar e ativar base"}
            </Button>
          )}
        </>
      }
    >
      <div className={styles.conteudo}>
        <div className={styles.resumoGrid}>
          <div className={styles.metricaCard}>
            <span className={styles.metricaRotulo}>Contrato de Schema</span>
            <span className={styles.metricaValor}>
              {inspecao.total_tabelas_ok} / {inspecao.total_tabelas_contrato} OK
            </span>
          </div>
          <div className={styles.metricaCard}>
            <span className={styles.metricaRotulo}>Tabelas no Arquivo</span>
            <span className={styles.metricaValor}>
              {inspecao.total_tabelas_banco}
            </span>
          </div>
          <div className={styles.metricaCard}>
            <span className={styles.metricaRotulo}>Municípios</span>
            <span className={styles.metricaValor}>
              {inspecao.municipios_existentes > 0
                ? `${inspecao.municipios_existentes} reg.`
                : ehUpload
                ? "Será importado"
                : "Ausente"}
            </span>
          </div>
          <div className={styles.metricaCard}>
            <span className={styles.metricaRotulo}>Saneamento Encoding</span>
            <span className={styles.metricaValor}>
              {inspecao.encoding_corrompido_total > 0
                ? `${inspecao.encoding_corrompido_total} a corrigir`
                : "Limpo"}
            </span>
          </div>
        </div>

        <div>
          <h4 className={styles.secaoTitulo}>Compatibilidade por Módulo</h4>
          <div className={styles.modulosGrid}>
            {inspecao.modulos.map((mod) => {
              const classeBadge =
                mod.status === "ok"
                  ? styles.badgeOk
                  : mod.status === "critico"
                  ? styles.badgeErro
                  : styles.badgeAviso;
              const textoStatus =
                mod.status === "ok"
                  ? "Compatível"
                  : mod.status === "critico"
                  ? "Crítico"
                  : "Com avisos";

              return (
                <div key={mod.modulo} className={styles.moduloCard}>
                  <div className={styles.moduloTopo}>
                    <span className={styles.moduloNome}>{mod.nome}</span>
                    <span
                      className={`${styles.badge} ${styles.badgeComPonto} ${classeBadge}`}
                    >
                      {textoStatus}
                    </span>
                  </div>
                  <span className={styles.moduloDetalhe}>
                    {mod.tabelas_ok} de {mod.tabelas_esperadas} camadas prontas
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {possuiAvisos && (
          <div>
            <h4 className={styles.secaoTitulo}>
              Avisos detectados ({inspecao.total_avisos})
            </h4>
            <div className={styles.listaAvisos}>
              {inspecao.avisos.map((aviso, index) => (
                <div
                  key={`${aviso.tabela}-${aviso.tipo}-${index}`}
                  className={`${styles.avisoItem} ${
                    aviso.severidade === "critico"
                      ? styles.avisoItemCritico
                      : ""
                  }`}
                >
                  <div className={styles.avisoCabecalho}>
                    <span className={styles.avisoTitulo}>{aviso.mensagem}</span>
                    <span
                      className={`${styles.badge} ${
                        aviso.severidade === "critico"
                          ? styles.badgeErro
                          : styles.badgeAviso
                      }`}
                    >
                      {aviso.severidade === "critico" ? "Crítico" : "Aviso"}
                    </span>
                  </div>
                  <span className={styles.avisoImpacto}>{aviso.detalhe}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {ehUpload && (
          <>
            <div className={styles.camposConfirmacao}>
              <Input
                id="confirmar-data-base-input"
                name="confirmar_data_base"
                label="Data oficial da atualização"
                type="date"
                size="sm"
                value={dataReferencia}
                disabled={confirmando}
                onChange={(e) => setDataReferencia(e.target.value)}
              />
              <Input
                id="confirmar-observacao-input"
                name="confirmar_observacao"
                label="Observação desta atualização (opcional)"
                type="text"
                size="sm"
                maxLength={500}
                placeholder="Ex.: Carga mensal SEMA-MT atualizada"
                value={observacao}
                disabled={confirmando}
                onChange={(e) => setObservacao(e.target.value)}
              />
            </div>

            {possuiAvisos && (
              <label className={styles.alertaConfirmacao}>
                <input
                  type="checkbox"
                  checked={aceitarAvisos}
                  disabled={confirmando}
                  onChange={(e) => setAceitarAvisos(e.target.checked)}
                />
                <span>
                  Estou ciente das tabelas/colunas ausentes ou alteradas acima e
                  desejo prosseguir com a criação de índices, municípios,
                  saneamento e ativação desta base.
                </span>
              </label>
            )}
          </>
        )}
      </div>
    </Modal>
  );
};