import { Button } from "../button/Button";
import { Modal, type ModalSize } from "../modal/Modal";
import styles from "./HistoricoConsultasModal.module.css";

export interface CampoHistoricoConsulta {
  rotulo: string;
  valor: string;
  destaque?: boolean;
}

export interface HistoricoConsultaCardItem<TPayload = unknown> {
  id: string | number;
  campos: CampoHistoricoConsulta[];
  statusTexto?: string;
  statusDestaque?: boolean;
  timestamp?: string;
  podeReconsultar?: boolean;
  payload: TPayload;
}

interface HistoricoConsultasModalProps<TPayload = unknown> {
  isOpen: boolean;
  title?: string;
  subtitle?: string;
  size?: ModalSize;
  itens: HistoricoConsultaCardItem<TPayload>[];
  carregando?: boolean;
  textoVazioTitulo?: string;
  textoVazioDescricao?: string;
  onClose: () => void;
  onReconsultar: (payload: TPayload) => void | Promise<void>;
}

export function HistoricoConsultasModal<TPayload = unknown>({
  isOpen,
  title = "Últimas consultas",
  subtitle = "Consultas recentes realizadas neste módulo.",
  size = "lg",
  itens,
  carregando = false,
  textoVazioTitulo = "Nenhuma consulta recente",
  textoVazioDescricao = "As consultas realizadas neste módulo aparecerão aqui.",
  onClose,
  onReconsultar,
}: HistoricoConsultasModalProps<TPayload>) {
  return (
    <Modal
      isOpen={isOpen}
      title={title}
      subtitle={subtitle}
      size={size}
      onClose={onClose}
      footer={
        <Button type="button" variant="secondary" size="sm" onClick={onClose}>
          Fechar
        </Button>
      }
    >
      {carregando ? (
        <div className={styles.estadoVazio}>
          <p className={styles.textoEstado}>Carregando últimas consultas...</p>
        </div>
      ) : itens.length === 0 ? (
        <div className={styles.estadoVazio}>
          <strong className={styles.tituloEstado}>{textoVazioTitulo}</strong>
          <p className={styles.textoEstado}>{textoVazioDescricao}</p>
        </div>
      ) : (
        <ul className={styles.lista}>
          {itens.map((item) => {
            const camposVisiveis = item.campos.filter(
              (campo) => campo.valor.trim().length > 0
            );

            return (
              <li key={item.id} className={styles.item}>
                <div className={styles.conteudoCard}>
                  <div className={styles.topoCard}>
                    <div className={styles.metaTopo}>
                      {item.statusTexto && (
                        <span
                          className={`${styles.status} ${
                            item.statusDestaque
                              ? styles.statusComDados
                              : styles.statusNormal
                          }`}
                        >
                          {item.statusTexto}
                        </span>
                      )}
                      {item.timestamp && (
                        <span className={styles.dataHora}>{item.timestamp}</span>
                      )}
                    </div>

                    {item.podeReconsultar && (
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        onClick={() => void onReconsultar(item.payload)}
                      >
                        Consultar novamente
                      </Button>
                    )}
                  </div>

                  {camposVisiveis.length > 0 ? (
                    <dl className={styles.gradeCampos}>
                      {camposVisiveis.map((campo, idx) => (
                        <div
                          key={`${item.id}-${campo.rotulo}-${idx}`}
                          className={styles.campoBox}
                        >
                          <dt className={styles.rotuloCampo}>{campo.rotulo}</dt>
                          <dd
                            className={`${styles.valorCampo} ${
                              campo.destaque ? styles.valorDestaque : ""
                            }`}
                          >
                            {campo.valor}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  ) : (
                    <span className={styles.valorCampo}>-</span>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Modal>
  );
}