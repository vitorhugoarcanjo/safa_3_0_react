// frontend/src/features/importar_banco/components/EditarDataBaseModal.tsx
import React, { useEffect, useState } from "react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { Modal } from "../../../components/ui/modal/Modal";
import { dataLocalIso } from "../hooks";
import styles from "./EditarDataBaseModal.module.css";

interface EditarDataBaseModalProps {
  isOpen: boolean;
  dataAtualIso: string;
  observacaoAtual: string;
  salvando: boolean;
  onFechar: () => void;
  onSalvar: (params: { dataReferencia: string; observacao: string }) => void;
}

export const EditarDataBaseModal: React.FC<EditarDataBaseModalProps> = ({
  isOpen,
  dataAtualIso,
  observacaoAtual,
  salvando,
  onFechar,
  onSalvar,
}) => {
  const [dataReferencia, setDataReferencia] = useState(dataAtualIso);
  const [observacao, setObservacao] = useState(observacaoAtual);

  useEffect(() => {
    if (!isOpen) return;
    setDataReferencia(dataAtualIso || dataLocalIso());
    setObservacao(observacaoAtual || "");
  }, [isOpen, dataAtualIso, observacaoAtual]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!dataReferencia || salvando) return;
    onSalvar({ dataReferencia, observacao });
  };

  return (
    <Modal
      isOpen={isOpen}
      title="Alterar data da última atualização"
      subtitle="Variável oficial exibida nos módulos e relatórios (somente Master e Gerente)."
      size="sm"
      closeDisabled={salvando}
      onClose={onFechar}
      footer={
        <>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={salvando}
            onClick={onFechar}
          >
            Cancelar
          </Button>
          <Button
            type="submit"
            form="form-editar-data-base"
            variant="primary"
            size="sm"
            isLoading={salvando}
            loadingText="Salvando..."
            disabled={salvando || !dataReferencia}
          >
            Salvar data
          </Button>
        </>
      }
    >
      <form
        id="form-editar-data-base"
        onSubmit={handleSubmit}
        className={styles.formulario}
      >
        <p className={styles.textoAjuda}>
          Essa data é atualizada automaticamente após importações concluídas,
          mas pode ser ajustada manualmente quando necessário.
        </p>

        <Input
          id="editar-data-base-input"
          name="editar_data_base"
          label="Data oficial da base"
          type="date"
          size="sm"
          value={dataReferencia}
          disabled={salvando}
          required
          onChange={(e) => setDataReferencia(e.target.value)}
        />

        <Input
          id="editar-observacao-data-input"
          name="editar_observacao_data"
          label="Observação (opcional)"
          type="text"
          size="sm"
          maxLength={500}
          placeholder="Motivo do ajuste manual..."
          value={observacao}
          disabled={salvando}
          onChange={(e) => setObservacao(e.target.value)}
        />
      </form>
    </Modal>
  );
};