// frontend/src/features/car_automatico/components/CarConfigModal.tsx
import React, { useEffect, useState } from "react";
import { Save, X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { Select } from "../../../components/ui/select/Select";
import { useToastContext } from "../../../contexts/ToastContext";
import {
  obterConfiguracoesCarApi,
  salvarConfiguracoesCarApi,
} from "../services/carAutomaticoApi";
import styles from "./CarConfigModal.module.css";

interface ConfigFormState {
  email_padrao: string;
  frequencia_envio: string;
  dia_envio: string;
  enviar_auto: boolean;
  smtp_server: string;
  smtp_port: string;
  smtp_email: string;
  smtp_password: string;
  smtp_enabled: boolean;
}

const ESTADO_INICIAL: ConfigFormState = {
  email_padrao: "",
  frequencia_envio: "semanal",
  dia_envio: "0",
  enviar_auto: true,
  smtp_server: "smtp.gmail.com",
  smtp_port: "587",
  smtp_email: "",
  smtp_password: "",
  smtp_enabled: true,
};

const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;

interface CarConfigModalProps {
  isOpen: boolean;
  usuarioLogadoTipo?: string;
  onFechar: () => void;
  onSalvo?: (mensagem: string) => void;
}

export const CarConfigModal: React.FC<CarConfigModalProps> = ({
  isOpen,
  usuarioLogadoTipo,
  onFechar,
  onSalvo,
}) => {
  const { toastSuccess, toastError } = useToastContext();

  const [form, setForm] = useState<ConfigFormState>(ESTADO_INICIAL);
  const [carregando, setCarregando] = useState<boolean>(false);
  const [salvando, setSalvando] = useState<boolean>(false);
  const [erroEmailPadrao, setErroEmailPadrao] = useState<string | undefined>(
    undefined
  );

  const podeSmtp =
    usuarioLogadoTipo === "master" || usuarioLogadoTipo === "gerente";

  useEffect(() => {
    if (!isOpen) return;

    let ativo = true;
    setCarregando(true);
    setErroEmailPadrao(undefined);

    void obterConfiguracoesCarApi()
      .then((res) => {
        if (!ativo) return;
        setForm({
          email_padrao: res.config?.email_padrao ?? res.email_padrao ?? "",
          frequencia_envio: res.config?.frequencia_envio || "semanal",
          dia_envio: String(res.config?.dia_envio ?? 0),
          enviar_auto: Number(res.config?.enviar_auto ?? 1) === 1,
          smtp_server: res.smtp?.server || "smtp.gmail.com",
          smtp_port: String(res.smtp?.port || 587),
          smtp_email: res.smtp?.email || "",
          smtp_password: "",
          smtp_enabled: Number(res.smtp?.enabled ?? 1) === 1,
        });
      })
      .catch((err) => {
        if (!ativo) return;
        const msg =
          err instanceof Error ? err.message : "Erro ao carregar configurações.";
        toastError(msg);
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });

    return () => {
      ativo = false;
    };
  }, [isOpen, toastError]);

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

  const validarEmailPadrao = (valor: string): string | null => {
    const limpo = valor.trim();
    if (!limpo) return null;
    const partes = limpo
      .split(/[,;]/)
      .map((p) => p.trim())
      .filter(Boolean);
    const invalidos = partes.filter((p) => !EMAIL_RE.test(p));
    if (invalidos.length > 0) {
      return `E-mail(s) padrão inválido(s): ${invalidos.join(", ")}`;
    }
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (salvando || carregando) return;

    const erroPadrao = validarEmailPadrao(form.email_padrao);
    if (erroPadrao) {
      setErroEmailPadrao(erroPadrao);
      toastError(erroPadrao);
      return;
    }

    setSalvando(true);
    try {
      const diaNum = Number(form.dia_envio);
      const portaNum = Number(form.smtp_port);

      const res = await salvarConfiguracoesCarApi({
        email_padrao: form.email_padrao.trim(),
        frequencia_envio: form.frequencia_envio,
        dia_envio: Number.isFinite(diaNum) ? diaNum : 0,
        enviar_auto: form.enviar_auto,
        ...(podeSmtp
          ? {
              smtp_server: form.smtp_server.trim() || "smtp.gmail.com",
              smtp_port: Number.isFinite(portaNum) && portaNum > 0 ? portaNum : 587,
              smtp_email: form.smtp_email.trim(),
              ...(form.smtp_password.trim()
                ? { smtp_password: form.smtp_password }
                : {}),
              smtp_enabled: form.smtp_enabled,
            }
          : {}),
      });

      toastSuccess(res.mensagem);
      onSalvo?.(res.mensagem);
      onFechar();
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Erro ao salvar configurações.";
      toastError(msg);
    } finally {
      setSalvando(false);
    }
  };

  return (
    <div
      className={styles.modalBackdrop}
      role="dialog"
      aria-modal="true"
      aria-labelledby="car-config-modal-titulo"
      onClick={(e) => {
        if (e.target === e.currentTarget && !salvando) {
          onFechar();
        }
      }}
    >
      <div className={styles.modalCard}>
        <div className={styles.modalHeader}>
          <div>
            <h3 id="car-config-modal-titulo">Configurações do CAR Automático</h3>
            <p className={styles.modalSubtitulo}>
              Defina frequência, destinatário padrão e parâmetros de envio.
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

        {carregando ? (
          <div className={styles.estadoCarregando}>
            Carregando configurações...
          </div>
        ) : (
          <form onSubmit={handleSubmit} className={styles.formBody} noValidate>
            <div className={styles.formCampos}>
            <section className={styles.secaoBloco}>
              <div className={styles.secaoTopo}>
                <h4 className={styles.secaoTitulo}>Envio Automático</h4>
                <span className={styles.tagEscopo}>Usuário</span>
              </div>

              <div className={styles.gridCampos}>
                <Input
                  id="cfg-email-padrao"
                  label="E-mail padrão destino"
                  type="text"
                  size="sm"
                  groupClassName={styles.colSpan2}
                  value={form.email_padrao}
                  disabled={salvando}
                  placeholder="safa@planatecflorestal.com.br, contato@..."
                  error={erroEmailPadrao}
                  onChange={(e) => {
                    setErroEmailPadrao(undefined);
                    setForm((prev) => ({
                      ...prev,
                      email_padrao: e.target.value,
                    }));
                  }}
                />

                <p className={`${styles.dicaCampo} ${styles.colSpan2}`}>
                  Usado quando o CAR não tiver e-mail próprio. Separe vários por
                  vírgula (,) ou ponto e vírgula (;).
                </p>

                <Select
                  id="cfg-frequencia"
                  label="Frequência de envio"
                  size="sm"
                  groupClassName={
                    form.frequencia_envio === "personalizado"
                      ? undefined
                      : styles.colSpan2
                  }
                  value={form.frequencia_envio}
                  disabled={salvando}
                  onChange={(e) =>
                    setForm((prev) => ({
                      ...prev,
                      frequencia_envio: e.target.value,
                    }))
                  }
                >
                  <option value="semanal">Semanal (Domingo)</option>
                  <option value="quinzenal">Quinzenal (Dias 1º e 15º)</option>
                  <option value="mensal">Mensal (Dia 1º)</option>
                  <option value="personalizado">Personalizado</option>
                </Select>

                {form.frequencia_envio === "personalizado" && (
                  <Input
                    id="cfg-dia-envio"
                    label="Dia do envio"
                    type="number"
                    size="sm"
                    value={form.dia_envio}
                    disabled={salvando}
                    onChange={(e) =>
                      setForm((prev) => ({ ...prev, dia_envio: e.target.value }))
                    }
                  />
                )}

                <div className={`${styles.checkboxRow} ${styles.colSpan2}`}>
                  <input
                    id="cfg-enviar-auto"
                    type="checkbox"
                    checked={form.enviar_auto}
                    disabled={salvando}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        enviar_auto: e.target.checked,
                      }))
                    }
                  />
                  <label htmlFor="cfg-enviar-auto">
                    Envio automático ativo para os CARs habilitados
                  </label>
                </div>
              </div>
            </section>

            {podeSmtp && (
              <section className={styles.secaoBloco}>
                <div className={styles.secaoTopo}>
                  <h4 className={styles.secaoTitulo}>
                    Servidor SMTP (E-mail de envio)
                  </h4>
                  <span className={styles.tagEscopo}>Gestão</span>
                </div>

                <div className={styles.gridCampos}>
                  <Input
                    id="cfg-smtp-server"
                    label="Servidor SMTP"
                    type="text"
                    size="sm"
                    value={form.smtp_server}
                    disabled={salvando}
                    placeholder="smtp.gmail.com"
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        smtp_server: e.target.value,
                      }))
                    }
                  />

                  <Input
                    id="cfg-smtp-port"
                    label="Porta"
                    type="number"
                    size="sm"
                    value={form.smtp_port}
                    disabled={salvando}
                    placeholder="587"
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        smtp_port: e.target.value,
                      }))
                    }
                  />

                  <Input
                    id="cfg-smtp-email"
                    label="E-mail SMTP"
                    type="email"
                    size="sm"
                    value={form.smtp_email}
                    disabled={salvando}
                    placeholder="safa@planatecflorestal.com.br"
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        smtp_email: e.target.value,
                      }))
                    }
                  />

                  <Input
                    id="cfg-smtp-password"
                    label="Senha de aplicativo"
                    type="password"
                    size="sm"
                    allowPasswordToggle
                    value={form.smtp_password}
                    disabled={salvando}
                    placeholder="Deixe vazio para manter atual"
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        smtp_password: e.target.value,
                      }))
                    }
                  />

                  <div className={`${styles.checkboxRow} ${styles.colSpan2}`}>
                    <input
                      id="cfg-smtp-enabled"
                      type="checkbox"
                      checked={form.smtp_enabled}
                      disabled={salvando}
                      onChange={(e) =>
                        setForm((prev) => ({
                          ...prev,
                          smtp_enabled: e.target.checked,
                        }))
                      }
                    />
                    <label htmlFor="cfg-smtp-enabled">
                      Envio de e-mail SMTP ativo
                    </label>
                  </div>
                </div>
              </section>
            )}
            </div>

            <div className={styles.modalFooter}>
              <Button
                type="submit"
                variant="primary"
                size="sm"
                isLoading={salvando}
                loadingText="Salvando..."
              >
                <Save size={14} strokeWidth={1.75} />
                <span>Salvar configurações</span>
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
        )}
      </div>
    </div>
  );
};