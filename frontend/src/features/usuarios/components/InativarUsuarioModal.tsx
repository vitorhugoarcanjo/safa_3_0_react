// frontend/src/features/usuarios/components/InativarUsuarioModal.tsx
import React, { useEffect } from "react";
import { X } from "lucide-react";

import { Button } from "../../../components/ui/button/Button";
import type { Usuario } from "../types";
import styles from "./InativarUsuarioModal.module.css";

interface InativarUsuarioModalProps {
  isOpen: boolean;
  usuario: Usuario | null;
  salvando: boolean;
  onFechar: () => void;
  onConfirmar: (userId: number) => Promise<boolean>;
}

export const InativarUsuarioModal: React.FC<InativarUsuarioModalProps> = ({
  isOpen,
  usuario,
  salvando,
  onFechar,
  onConfirmar,
}) => {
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

  if (!isOpen || !usuario) return null;

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget && !salvando) {
      onFechar();
    }
  };

  const handleConfirmar = async () => {
    if (salvando) return;
    const ok = await onConfirmar(usuario.id);
    if (ok) {
      onFechar();
    }
  };

  return (
    <div
      className={styles.modalBackdrop}
      role="dialog"
      aria-modal="true"
      aria-labelledby="inativar-usuario-titulo"
      onClick={handleBackdropClick}
    >
      <div className={styles.modalCard}>
        <div className={styles.modalHeader}>
          <div>
            <h3 id="inativar-usuario-titulo">Inativar Usuário</h3>
            <p className={styles.subtitulo}>
              O acesso será bloqueado sem apagar o registro do banco.
            </p>
          </div>
          <button
            type="button"
            className={styles.closeBtn}
            onClick={onFechar}
            disabled={salvando}
            aria-label="Fechar modal de inativação"
            title="Fechar"
          >
            <X size={18} strokeWidth={1.75} />
          </button>
        </div>

        <div className={styles.corpo}>
          <p className={styles.textoAviso}>
            Confirma a inativação do usuário abaixo?
          </p>

          <div className={styles.resumoBox}>
            <div className={styles.resumoLinha}>
              <span>Login:</span>
              <strong className={styles.mono}>{usuario.login_id}</strong>
            </div>
            <div className={styles.resumoLinha}>
              <span>Nome:</span>
              <strong>{usuario.name}</strong>
            </div>
            <div className={styles.resumoLinha}>
              <span>Perfil:</span>
              <strong className={styles.uppercase}>{usuario.tipo}</strong>
            </div>
          </div>
        </div>

        <div className={styles.modalFooter}>
          <Button
            type="button"
            variant="danger"
            size="sm"
            isLoading={salvando}
            loadingText="Inativando..."
            onClick={() => void handleConfirmar()}
          >
            Confirmar inativação
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={onFechar}
            disabled={salvando}
          >
            Cancelar
          </Button>
        </div>
      </div>
    </div>
  );
};