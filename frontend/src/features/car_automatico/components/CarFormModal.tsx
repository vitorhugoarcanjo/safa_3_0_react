// frontend/src/features/car_automatico/components/CarFormModal.tsx
import React, { useEffect, useMemo, useRef, useState } from "react";
import { X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { useToastContext } from "../../../contexts/ToastContext";
import { obterConfiguracoesCarApi } from "../services/carAutomaticoApi";
import type { CarAutomaticoItem, CarFormPayload } from "../types";
import styles from "./CarFormModal.module.css";

interface FormState {
  car_estadual: string;
  car_federal: string;
  nome_proprietario: string;
  email_destino: string;
  consultar_tela_3: boolean;
  consultar_primi: boolean;
  consultar_monitoramento: boolean;
  ativo: boolean;
}

type CampoErro = "car_estadual" | "email_destino";

const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;

const FORM_VAZIO: FormState = {
  car_estadual: "",
  car_federal: "",
  nome_proprietario: "",
  email_destino: "",
  consultar_tela_3: true,
  consultar_primi: false,
  consultar_monitoramento: false,
  ativo: true,
};

function criarEstadoInicial(car: CarAutomaticoItem | null): FormState {
  if (!car) {
    return { ...FORM_VAZIO };
  }
  return {
    car_estadual: car.car_estadual ?? "",
    car_federal: car.car_federal ?? "",
    nome_proprietario: car.nome_proprietario ?? "",
    email_destino: car.email_destino ?? "",
    consultar_tela_3: Number(car.consultar_tela_3 ?? 1) === 1,
    consultar_primi: Number(car.consultar_primi ?? 0) === 1,
    consultar_monitoramento: Number(car.consultar_monitoramento ?? 0) === 1,
    ativo: Number(car.ativo ?? 1) === 1,
  };
}

function validarListaEmails(bruto: string): string | null {
  const partes = bruto
    .split(/[,;]/)
    .map((e) => e.trim())
    .filter(Boolean);

  if (partes.length === 0) {
    return "Informe ao menos um e-mail de destino.";
  }

  const invalidos = partes.filter((e) => !EMAIL_RE.test(e));
  if (invalidos.length > 0) {
    return `E-mail(s) inválido(s): ${invalidos.join(", ")}`;
  }
  return null;
}

interface CarFormModalProps {
  isOpen: boolean;
  editandoCar: CarAutomaticoItem | null;
  salvando: boolean;
  onFechar: () => void;
  onCriar: (payload: CarFormPayload) => Promise<boolean>;
  onEditar: (id: number, payload: CarFormPayload) => Promise<boolean>;
}

export const CarFormModal: React.FC<CarFormModalProps> = ({
  isOpen,
  editandoCar,
  salvando,
  onFechar,
  onCriar,
  onEditar,
}) => {
  const { toastError } = useToastContext();

  const [form, setForm] = useState<FormState>(() =>
    criarEstadoInicial(editandoCar)
  );
  const [confirmarSaida, setConfirmarSaida] = useState<boolean>(false);
  const [errosCampos, setErrosCampos] = useState<
    Partial<Record<CampoErro, string>>
  >({});
  const [shakeCampos, setShakeCampos] = useState<
    Partial<Record<CampoErro, number>>
  >({});

  const snapshotInicialRef = useRef<string>(
    JSON.stringify(criarEstadoInicial(editandoCar))
  );

  useEffect(() => {
    if (!isOpen) return;

    const inicial = criarEstadoInicial(editandoCar);
    setForm(inicial);
    snapshotInicialRef.current = JSON.stringify(inicial);
    setConfirmarSaida(false);
    setErrosCampos({});
    setShakeCampos({});

    if (!editandoCar) {
      let ativoEfeito = true;
      void obterConfiguracoesCarApi()
        .then((res) => {
          if (!ativoEfeito || !res.email_padrao) return;
          setForm((prev) => {
            if (prev.email_destino.trim()) return prev;
            const proximo = { ...prev, email_destino: res.email_padrao };
            snapshotInicialRef.current = JSON.stringify(proximo);
            return proximo;
          });
        })
        .catch(() => {
          // Fallback silencioso caso não haja e-mail padrão configurado
        });

      return () => {
        ativoEfeito = false;
      };
    }
  }, [isOpen, editandoCar]);

  const temAlteracao = useMemo(() => {
    return JSON.stringify(form) !== snapshotInicialRef.current;
  }, [form]);

  useEffect(() => {
    if (!isOpen) return;

    const handleEsc = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || salvando) return;
      e.preventDefault();
      if (confirmarSaida) {
        setConfirmarSaida(false);
        return;
      }
      if (temAlteracao) {
        setConfirmarSaida(true);
      } else {
        onFechar();
      }
    };

    window.addEventListener("keydown", handleEsc);
    return () => window.removeEventListener("keydown", handleEsc);
  }, [isOpen, confirmarSaida, temAlteracao, salvando, onFechar]);

  useEffect(() => {
    if (!temAlteracao && confirmarSaida) {
      setConfirmarSaida(false);
    }
  }, [temAlteracao, confirmarSaida]);

  if (!isOpen) return null;

  const dispararShake = (campos: CampoErro[]) => {
    setShakeCampos((prev) => {
      const proximo = { ...prev };
      for (const campo of campos) {
        proximo[campo] = (proximo[campo] ?? 0) + 1;
      }
      return proximo;
    });
  };

  const limparErroCampo = (campo: CampoErro) => {
    setErrosCampos((prev) => {
      if (!prev[campo]) return prev;
      const proximo = { ...prev };
      delete proximo[campo];
      return proximo;
    });
  };

  const tentarFechar = () => {
    if (salvando || confirmarSaida) return;
    if (temAlteracao) {
      setConfirmarSaida(true);
      return;
    }
    onFechar();
  };

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      tentarFechar();
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (salvando) return;

    const erros: string[] = [];
    const marcados: Partial<Record<CampoErro, string>> = {};

    const carEstadualLimpo = form.car_estadual.trim().toUpperCase();
    const carFederalLimpo = form.car_federal.trim().toUpperCase();
    const proprietarioLimpo = form.nome_proprietario.trim();
    const emailDestinoLimpo = form.email_destino.trim();

    if (!carEstadualLimpo) {
      const msg = "CAR Estadual é obrigatório.";
      erros.push(msg);
      marcados.car_estadual = msg;
    }

    const erroEmail = validarListaEmails(emailDestinoLimpo);
    if (erroEmail) {
      erros.push(erroEmail);
      marcados.email_destino = erroEmail;
    }

    setErrosCampos(marcados);
    if (erros.length > 0) {
      dispararShake(Object.keys(marcados) as CampoErro[]);
      toastError(erros.join(" • "));
      return;
    }

    const payload: CarFormPayload = {
      car_estadual: carEstadualLimpo,
      car_federal: carFederalLimpo || undefined,
      nome_proprietario: proprietarioLimpo || undefined,
      email_destino: emailDestinoLimpo,
      consultar_tela_3: form.consultar_tela_3,
      consultar_primi: form.consultar_primi,
      consultar_monitoramento: form.consultar_monitoramento,
      ativo: form.ativo,
    };

    setConfirmarSaida(false);

    try {
      if (editandoCar) {
        const ok = await onEditar(editandoCar.id, payload);
        if (ok) onFechar();
      } else {
        const ok = await onCriar(payload);
        if (ok) onFechar();
      }
    } catch {
      // Erro já tratado pelo hook/toast
    }
  };

  return (
    <>
      <div
        className={styles.modalBackdrop}
        role="dialog"
        aria-modal="true"
        aria-labelledby="car-form-modal-titulo"
        onClick={handleBackdropClick}
      >
        <div className={styles.modalCard}>
          <div className={styles.modalHeader}>
            <div>
              <h3 id="car-form-modal-titulo">
                {editandoCar
                  ? `Editar CAR (${editandoCar.car_estadual})`
                  : "Cadastrar Novo CAR"}
              </h3>
              <p className={styles.modalSubtitulo}>
                {editandoCar
                  ? "Atualize os dados, consultas habilitadas e status do CAR."
                  : "Informe o CAR estadual, destinatários e programas para envio automático."}
              </p>
            </div>
            <button
              type="button"
              className={styles.closeModalBtn}
              onClick={tentarFechar}
              disabled={salvando}
              aria-label="Fechar modal"
              title="Fechar"
            >
              <X size={18} strokeWidth={1.75} />
            </button>
          </div>

          <form onSubmit={handleSubmit} className={styles.formGrid} noValidate>
            <Input
              id="car-estadual"
              label="CAR Estadual *"
              type="text"
              size="sm"
              value={form.car_estadual}
              disabled={salvando}
              required
              placeholder="Ex.: MT90392/2017"
              error={errosCampos.car_estadual}
              shakeSignal={shakeCampos.car_estadual}
              onChange={(e) => {
                limparErroCampo("car_estadual");
                setForm((prev) => ({ ...prev, car_estadual: e.target.value }));
              }}
            />

            <Input
              id="car-federal"
              label="CAR Federal (opcional)"
              type="text"
              size="sm"
              value={form.car_federal}
              disabled={salvando}
              placeholder="Ex.: MT-5102702-B875..."
              onChange={(e) =>
                setForm((prev) => ({ ...prev, car_federal: e.target.value }))
              }
            />

            <Input
              id="car-proprietario"
              label="Proprietário / Fazenda"
              type="text"
              size="sm"
              groupClassName={styles.colSpan2}
              value={form.nome_proprietario}
              disabled={salvando}
              placeholder="Nome do proprietário ou fazenda"
              onChange={(e) =>
                setForm((prev) => ({
                  ...prev,
                  nome_proprietario: e.target.value,
                }))
              }
            />

            <Input
              id="car-email-destino"
              label="E-mail de envio (destino) *"
              type="text"
              size="sm"
              groupClassName={styles.colSpan2}
              value={form.email_destino}
              disabled={salvando}
              required
              placeholder="safa@planatecflorestal.com.br, contato@..."
              error={errosCampos.email_destino}
              shakeSignal={shakeCampos.email_destino}
              onChange={(e) => {
                limparErroCampo("email_destino");
                setForm((prev) => ({ ...prev, email_destino: e.target.value }));
              }}
            />

            <p className={`${styles.dicaCampo} ${styles.colSpan2}`}>
              Separe múltiplos e-mails por vírgula (,) ou ponto e vírgula (;).
            </p>

            <fieldset className={`${styles.fieldsetConsultas} ${styles.colSpan2}`}>
              <legend>Consultas para este CAR</legend>
              <div className={styles.checkboxGrid}>
                <label className={styles.checkboxRowCompact}>
                  <input
                    type="checkbox"
                    checked={form.consultar_tela_3}
                    disabled={salvando}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        consultar_tela_3: e.target.checked,
                      }))
                    }
                  />
                  <span>Programa Boi na Linha</span>
                </label>

                <label className={styles.checkboxRowCompact}>
                  <input
                    type="checkbox"
                    checked={form.consultar_primi}
                    disabled={salvando}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        consultar_primi: e.target.checked,
                      }))
                    }
                  />
                  <span>Protocolo PRIMI</span>
                </label>

                <label className={styles.checkboxRowCompact}>
                  <input
                    type="checkbox"
                    checked={form.consultar_monitoramento}
                    disabled={salvando}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        consultar_monitoramento: e.target.checked,
                      }))
                    }
                  />
                  <span>Monitoramento Básico</span>
                </label>
              </div>
            </fieldset>

            <div className={`${styles.checkboxRow} ${styles.colSpan2}`}>
              <input
                id="car-ativo"
                type="checkbox"
                checked={form.ativo}
                disabled={salvando}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, ativo: e.target.checked }))
                }
              />
              <label htmlFor="car-ativo">
                Ativo (habilitado para envio automático)
              </label>
            </div>

            <div className={`${styles.modalFooter} ${styles.colSpan2}`}>
              <Button
                type="submit"
                variant="primary"
                size="sm"
                isLoading={salvando}
                loadingText="Salvando..."
              >
                {editandoCar ? "Atualizar" : "Cadastrar"}
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={tentarFechar}
                disabled={salvando}
              >
                Cancelar
              </Button>
            </div>
          </form>
        </div>
      </div>

      {confirmarSaida && (
        <div
          className={styles.submodalBackdrop}
          role="dialog"
          aria-modal="true"
          aria-labelledby="car-confirmar-saida-titulo"
        >
          <div className={styles.submodalCard}>
            <div className={styles.submodalHeader}>
              <h4 id="car-confirmar-saida-titulo">Descartar alterações?</h4>
            </div>
            <p className={styles.submodalTexto}>
              Você modificou informações neste formulário. Se fechar agora, as
              alterações não salvas serão perdidas.
            </p>
            <div className={styles.submodalFooter}>
              <Button
                type="button"
                variant="danger"
                size="sm"
                onClick={() => {
                  setConfirmarSaida(false);
                  onFechar();
                }}
              >
                Fechar sem salvar
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => setConfirmarSaida(false)}
              >
                Continuar editando
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};