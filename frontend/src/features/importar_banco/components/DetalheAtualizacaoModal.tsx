// frontend/src/features/importar_banco/components/DetalheAtualizacaoModal.tsx
import React from "react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import { formatarOrigemRotulo } from "../hooks";
import type { RegistroControleBase } from "../types";
import styles from "./DetalheAtualizacaoModal.module.css";

interface DetalheAtualizacaoModalProps {
  registro: RegistroControleBase | null;
  onFechar: () => void;
}

export const DetalheAtualizacaoModal: React.FC<
  DetalheAtualizacaoModalProps
> = ({ registro, onFechar }) => {
  if (!registro) return null;

  const pipeline = registro.resumo?.pipeline;
  const validacao = registro.resumo?.validacao;
  const avisosAceitos = validacao?.avisos ?? [];

  return (
    <Modal
      isOpen={Boolean(registro)}
      title={`Detalhes da Atualização #${registro.id}`}
      subtitle={`${registro.arquivo_nome} • ${registro.data_referencia_br}`}
      size="md"
      onClose={onFechar}
      footer={
        <Button type="button" variant="secondary" size="sm" onClick={onFechar}>
          Fechar
        </Button>
      }
    >
      <div className={styles.conteudo}>
        <div className={styles.gradeInfo}>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Arquivo original</span>
            <span className={styles.valor}>{registro.arquivo_original}</span>
          </div>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Tamanho</span>
            <span className={styles.valor}>{registro.tamanho_formatado}</span>
          </div>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Origem</span>
            <span className={styles.valor}>
              {formatarOrigemRotulo(registro.origem)}
            </span>
          </div>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Responsável</span>
            <span className={styles.valor}>{registro.usuario_nome}</span>
          </div>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Índices criados</span>
            <span className={styles.valor}>
              {pipeline?.indices?.total_indices ?? "—"}
            </span>
          </div>
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Municípios / Encoding</span>
            <span className={styles.valor}>
              {pipeline
                ? `${pipeline.municipios_importados ?? 0} mun. • ${
                    pipeline.encoding?.total_corrigidos ?? 0
                  } corrig.`
                : "—"}
            </span>
          </div>
        </div>

        {registro.observacao && (
          <div className={styles.blocoInfo}>
            <span className={styles.rotulo}>Observação</span>
            <span className={styles.valor}>{registro.observacao}</span>
          </div>
        )}

        {avisosAceitos.length > 0 && (
          <div>
            <h4 className={styles.secaoTitulo}>
              Avisos registrados na importação ({avisosAceitos.length})
            </h4>
            <div className={styles.listaAvisos}>
              {avisosAceitos.map((aviso, idx) => (
                <div key={`${aviso.tabela}-${idx}`} className={styles.avisoLinha}>
                  <strong>{aviso.mensagem}</strong> — {aviso.detalhe}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
};