// frontend/src/features/car_automatico/components/CarImportarLoteModal.tsx
import React, { useEffect, useState } from "react";
import { Download, Upload, X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { useToastContext } from "../../../contexts/ToastContext";
import { getUrlModeloXlsx } from "../services/carAutomaticoApi";
import styles from "./CarImportarLoteModal.module.css";

interface CarImportarLoteModalProps {
  isOpen: boolean;
  salvando: boolean;
  onFechar: () => void;
  onImportar: (arquivo: File) => Promise<boolean>;
}

const EXTENSOES_PERMITIDAS = [".xlsx", ".xls", ".csv"];

export const CarImportarLoteModal: React.FC<CarImportarLoteModalProps> = ({
  isOpen,
  salvando,
  onFechar,
  onImportar,
}) => {
  const { toastError } = useToastContext();
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [inputKey, setInputKey] = useState<number>(0);

  useEffect(() => {
    if (isOpen) {
      setArquivo(null);
      setInputKey((k) => k + 1);
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !salvando) {
        e.preventDefault();
        onFechar();
      }
    };
    window.addEventListener("keydown", handleEsc);
    return () => window.removeEventListener("keydown", handleEsc);
  }, [isOpen, salvando, onFechar]);

  if (!isOpen) return null;

  const validarArquivo = (file: File | null): string | null => {
    if (!file) return "Selecione uma planilha (.xlsx, .xls ou .csv).";
    const nome = file.name.toLowerCase();
    const ok = EXTENSOES_PERMITIDAS.some((ext) => nome.endsWith(ext));
    if (!ok) {
      return "Formato inválido. Use arquivos .xlsx, .xls ou .csv.";
    }
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (salvando) return;

    const erroArquivo = validarArquivo(arquivo);
    if (erroArquivo || !arquivo) {
      toastError(erroArquivo || "Selecione um arquivo para importar.");
      return;
    }

    const ok = await onImportar(arquivo);
    if (ok) {
      onFechar();
    }
  };

  return (
    <div
      className={styles.modalBackdrop}
      role="dialog"
      aria-modal="true"
      aria-labelledby="car-lote-modal-titulo"
      onClick={(e) => {
        if (e.target === e.currentTarget && !salvando) {
          onFechar();
        }
      }}
    >
      <div className={styles.modalCard}>
        <div className={styles.modalHeader}>
          <div>
            <h3 id="car-lote-modal-titulo">Importar CARs em Lote</h3>
            <p className={styles.modalSubtitulo}>
              Cadastre múltiplos CARs de uma vez usando planilha Excel ou CSV.
            </p>
          </div>
          <button
            type="button"
            className={styles.closeModalBtn}
            onClick={onFechar}
            disabled={salvando}
            aria-label="Fechar modal"
            title="Fechar"
          >
            <X size={18} strokeWidth={1.75} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className={styles.corpoModal}>
          <div className={styles.caixaInstrucoes}>
            <strong>Instruções de preenchimento</strong>
            <ul>
              <li>Baixe o modelo de planilha e preencha os dados dos CARs.</li>
              <li>
                Colunas principais: <strong>CAR Estadual</strong> e{" "}
                <strong>E-mail Destino</strong>.
              </li>
              <li>
                Programas aceitam <strong>1</strong> (sim) ou <strong>0</strong>{" "}
                (não).
              </li>
            </ul>
          </div>

          <div className={styles.linhaModelo}>
            <a
              href={getUrlModeloXlsx()}
              download="modelo_car_automatico.xlsx"
              className={styles.linkModelo}
            >
              <Download size={15} strokeWidth={1.75} />
              <span>Baixar modelo de planilha (.xlsx)</span>
            </a>
            <span className={styles.dicaFormato}>
              Formatos: .xlsx, .xls, .csv
            </span>
          </div>

          <div className={styles.dropzone}>
            <label htmlFor="arquivo-lote-car" className={styles.dropzoneLabel}>
              Selecione o arquivo
            </label>
            <input
              key={inputKey}
              id="arquivo-lote-car"
              type="file"
              accept=".xlsx,.xls,.csv"
              disabled={salvando}
              onChange={(e) => {
                const selecionado = e.target.files?.[0] ?? null;
                setArquivo(selecionado);
              }}
            />
          </div>

          <div className={styles.avisoRegras}>
            Linhas com e-mail inválido ou CAR já cadastrado para o usuário são
            ignoradas e contabilizadas no resumo.
          </div>

          <div className={styles.modalFooter}>
            <Button
              type="submit"
              variant="primary"
              size="sm"
              isLoading={salvando}
              loadingText="Importando..."
            >
              <Upload size={14} strokeWidth={1.75} />
              <span>Importar</span>
            </Button>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={salvando}
              onClick={onFechar}
            >
              Cancelar
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};