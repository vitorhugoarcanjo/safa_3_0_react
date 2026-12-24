// frontend/src/features/usuarios/components/UsuarioFormModal.tsx
import React, { useEffect, useMemo, useRef, useState } from "react";
import { X } from "lucide-react";

import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { Select } from "../../../components/ui/select/Select";
import { useToastContext } from "../../../contexts/ToastContext";
import type {
  CriarUsuarioPayload,
  EditarUsuarioPayload,
  TipoUsuario,
  Usuario,
} from "../types";
import styles from "./UsuarioFormModal.module.css";

interface FormState {
  login_id: string;
  name: string;
  password: string;
  tipo: TipoUsuario;
  email: string;
  telefone: string;
  endereco: string;
  acesso_car_automatico: boolean;
}

type CampoErro = "login_id" | "name" | "password" | "email" | "telefone";

const FORM_VAZIO: FormState = {
  login_id: "",
  name: "",
  password: "",
  tipo: "usuario",
  email: "",
  telefone: "",
  endereco: "",
  acesso_car_automatico: false,
};

function apenasDigitos(valor: string): string {
  return valor.replace(/\D/g, "");
}

function formatarTelefoneBR(valorBruto: string): string {
  const digitos = apenasDigitos(valorBruto).slice(0, 11);
  if (digitos.length === 0) return "";
  if (digitos.length <= 2) return `(${digitos}`;

  const ddd = digitos.slice(0, 2);
  const resto = digitos.slice(2);

  if (digitos.length <= 6) {
    return `(${ddd}) ${resto}`;
  }

  if (digitos.length <= 10) {
    return `(${ddd}) ${resto.slice(0, 4)}-${resto.slice(4)}`;
  }

  return `(${ddd}) ${resto.slice(0, 5)}-${resto.slice(5)}`;
}

function validarTelefoneBR(telefoneFormatado: string): string | null {
  const digitos = apenasDigitos(telefoneFormatado);
  if (!digitos) {
    return "Telefone é obrigatório.";
  }

  if (digitos.length < 10 || digitos.length > 11) {
    return "Telefone incompleto: informe DDD + número com 10 ou 11 dígitos.";
  }

  const ddd = Number(digitos.slice(0, 2));
  if (ddd < 11 || ddd > 99) {
    return `DDD (${digitos.slice(0, 2)}) inválido: use um DDD entre 11 e 99.`;
  }

  const numeroLocal = digitos.slice(2);
  if (/^(\d)\1+$/.test(numeroLocal)) {
    return "Número de telefone inválido: dígitos repetidos.";
  }

  if (digitos.length === 11 && numeroLocal[0] !== "9") {
    return "Celular com 11 dígitos deve começar com 9 após o DDD.";
  }

  return null;
}

function criarEstadoInicial(usuario: Usuario | null): FormState {
  if (!usuario) {
    return { ...FORM_VAZIO, tipo: "usuario" };
  }
  return {
    login_id: usuario.login_id ?? "",
    name: usuario.name ?? "",
    password: "",
    tipo: usuario.tipo ?? "usuario",
    email: usuario.email ?? "",
    telefone: formatarTelefoneBR(usuario.telefone ?? ""),
    endereco: usuario.endereco ?? "",
    acesso_car_automatico: Boolean(usuario.acesso_car_automatico),
  };
}

interface UsuarioFormModalProps {
  isOpen: boolean;
  editandoUsuario: Usuario | null;
  isMasterUi: boolean;
  salvando: boolean;
  onFechar: () => void;
  onCriar: (payload: CriarUsuarioPayload) => Promise<boolean>;
  onEditar: (id: number, payload: EditarUsuarioPayload) => Promise<boolean>;
}

export const UsuarioFormModal: React.FC<UsuarioFormModalProps> = ({
  isOpen,
  editandoUsuario,
  isMasterUi,
  salvando,
  onFechar,
  onCriar,
  onEditar,
}) => {
  const { toastError } = useToastContext();

  const [form, setForm] = useState<FormState>(() =>
    criarEstadoInicial(editandoUsuario)
  );
  const [confirmarSaida, setConfirmarSaida] = useState<boolean>(false);
  const [errosCampos, setErrosCampos] = useState<
    Partial<Record<CampoErro, string>>
  >({});
  const [shakeCampos, setShakeCampos] = useState<
    Partial<Record<CampoErro, number>>
  >({});

  const snapshotInicialRef = useRef<string>(
    JSON.stringify(criarEstadoInicial(editandoUsuario))
  );
  const formRef = useRef<HTMLFormElement | null>(null);
  const ultimoAvisoLetraRef = useRef<number>(0);

  useEffect(() => {
    if (isOpen) {
      const inicial = criarEstadoInicial(editandoUsuario);
      setForm(inicial);
      snapshotInicialRef.current = JSON.stringify(inicial);
      setConfirmarSaida(false);
      setErrosCampos({});
      setShakeCampos({});
      ultimoAvisoLetraRef.current = 0;
    }
  }, [isOpen, editandoUsuario]);

  useEffect(() => {
    if (!isOpen) return;

    const handleEsc = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || salvando) return;
      e.preventDefault();
      if (confirmarSaida) {
        setConfirmarSaida(false);
        return;
      }
      if (JSON.stringify(form) !== snapshotInicialRef.current) {
        setConfirmarSaida(true);
      } else {
        onFechar();
      }
    };

    window.addEventListener("keydown", handleEsc);
    return () => window.removeEventListener("keydown", handleEsc);
  }, [isOpen, confirmarSaida, form, salvando, onFechar]);

  const temAlteracao = useMemo(() => {
    return JSON.stringify(form) !== snapshotInicialRef.current;
  }, [form]);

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

  const avisarLetraTelefone = () => {
    const msg = "Telefone inválido: digite apenas números (DDD + número).";
    setErrosCampos((prev) => ({ ...prev, telefone: msg }));
    dispararShake(["telefone"]);
    const agora = Date.now();
    if (agora - ultimoAvisoLetraRef.current > 1800) {
      ultimoAvisoLetraRef.current = agora;
      toastError(msg);
    }
  };

  const tentarFechar = (origemBackdrop = false) => {
    if (salvando || confirmarSaida) return;
    if (temAlteracao) {
      setConfirmarSaida(true);
      return;
    }
    if (origemBackdrop || !temAlteracao) {
      onFechar();
    }
  };

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      tentarFechar(true);
    }
  };

  const handleKeyDownForm = (e: React.KeyboardEvent<HTMLFormElement>) => {
    if (e.key === "Enter") {
      const alvo = e.target as HTMLElement;
      const tag = alvo.tagName.toLowerCase();
      const tipoBotao = (alvo as HTMLButtonElement).type;

      if (tag === "button" && tipoBotao === "submit") {
        return;
      }

      if (
        (tag === "input" && (alvo as HTMLInputElement).type !== "checkbox") ||
        tag === "select"
      ) {
        e.preventDefault();
        const formEl = formRef.current;
        if (!formEl) return;

        const focaveis = Array.from(
          formEl.querySelectorAll<HTMLElement>(
            'input:not([disabled]):not([type="checkbox"]), select:not([disabled]), button[type="submit"]:not([disabled])'
          )
        );
        const idx = focaveis.indexOf(alvo);
        if (idx >= 0 && idx < focaveis.length - 1) {
          focaveis[idx + 1].focus();
        }
      }
    }
  };

  const validarFormulario = (): {
    erros: string[];
    marcados: Partial<Record<CampoErro, string>>;
  } => {
    const erros: string[] = [];
    const marcados: Partial<Record<CampoErro, string>> = {};

    const loginLimpo = form.login_id.trim();
    const nomeLimpo = form.name.trim();
    const emailLimpo = form.email.trim();

    if (!editandoUsuario && !loginLimpo) {
      const msg = "Login ID é obrigatório.";
      erros.push(msg);
      marcados.login_id = msg;
    }

    if (!nomeLimpo) {
      const msg = "Nome completo é obrigatório.";
      erros.push(msg);
      marcados.name = msg;
    }

    if (!editandoUsuario && !form.password.trim()) {
      const msg = "Senha é obrigatória para novo usuário.";
      erros.push(msg);
      marcados.password = msg;
    }

    if (!emailLimpo) {
      const msg = "E-mail é obrigatório.";
      erros.push(msg);
      marcados.email = msg;
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailLimpo)) {
      const msg = "E-mail inválido.";
      erros.push(msg);
      marcados.email = msg;
    }

    const erroTelefone = validarTelefoneBR(form.telefone);
    if (erroTelefone) {
      erros.push(erroTelefone);
      marcados.telefone = erroTelefone;
    }

    return { erros, marcados };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (salvando) return;

    const { erros, marcados } = validarFormulario();
    setErrosCampos(marcados);

    const camposComFalha = Object.keys(marcados) as CampoErro[];
    if (erros.length > 0) {
      dispararShake(camposComFalha);
      toastError(erros.join(" • "));
      return;
    }

    const loginLimpo = form.login_id.trim();
    const nomeLimpo = form.name.trim();
    const emailLimpo = form.email.trim();
    const enderecoLimpo = form.endereco.trim();
    const telefoneLimpo = form.telefone.trim();

    setConfirmarSaida(false);

    try {
      if (editandoUsuario) {
        const ok = await onEditar(editandoUsuario.id, {
          name: nomeLimpo,
          email: emailLimpo,
          telefone: telefoneLimpo,
          endereco: enderecoLimpo,
          acesso_car_automatico: form.acesso_car_automatico,
          ...(form.password.trim() ? { password: form.password.trim() } : {}),
          ...(isMasterUi ? { tipo: form.tipo } : {}),
        });
        if (ok) {
          onFechar();
        }
      } else {
        const ok = await onCriar({
          login_id: loginLimpo,
          name: nomeLimpo,
          password: form.password,
          tipo: isMasterUi ? form.tipo : "usuario",
          email: emailLimpo,
          telefone: telefoneLimpo,
          endereco: enderecoLimpo,
          acesso_car_automatico: form.acesso_car_automatico,
        });
        if (ok) {
          onFechar();
        }
      }
    } catch {
      // Erro já tratado pelo hook/toast; mantém o modal aberto
    }
  };

  return (
    <>
      <div
        className={styles.modalBackdrop}
        role="dialog"
        aria-modal="true"
        aria-labelledby="usuario-form-modal-titulo"
        onClick={handleBackdropClick}
      >
        <div className={styles.modalCard}>
          <div className={styles.modalHeader}>
            <div>
              <h3 id="usuario-form-modal-titulo">
                {editandoUsuario
                  ? `Editar Usuário (${editandoUsuario.login_id})`
                  : "Cadastrar Novo Usuário"}
              </h3>
              <p className={styles.modalSubtitulo}>
                {editandoUsuario
                  ? "Atualize os dados e permissões de acesso do usuário."
                  : "Preencha os campos obrigatórios para criar um novo acesso."}
              </p>
            </div>
            <button
              type="button"
              className={styles.closeModalBtn}
              onClick={() => tentarFechar(false)}
              disabled={salvando}
              aria-label="Fechar modal"
              title="Fechar"
            >
              <X size={18} strokeWidth={1.75} />
            </button>
          </div>

          <form
            ref={formRef}
            onSubmit={handleSubmit}
            onKeyDown={handleKeyDownForm}
            className={styles.formGrid}
            noValidate
          >
            <Input
              id="form-login"
              label="Login ID *"
              type="text"
              size="sm"
              value={form.login_id}
              disabled={Boolean(editandoUsuario) || salvando}
              required={!editandoUsuario}
              placeholder="Ex.: joao.silva ou 1045"
              error={errosCampos.login_id}
              shakeSignal={shakeCampos.login_id}
              onChange={(e) => {
                limparErroCampo("login_id");
                setForm((prev) => ({ ...prev, login_id: e.target.value }));
              }}
            />

            <Input
              id="form-name"
              label="Nome completo *"
              type="text"
              size="sm"
              value={form.name}
              disabled={salvando}
              required
              placeholder="Nome do usuário"
              error={errosCampos.name}
              shakeSignal={shakeCampos.name}
              onChange={(e) => {
                limparErroCampo("name");
                setForm((prev) => ({ ...prev, name: e.target.value }));
              }}
            />

            <Input
              id="form-password"
              label={editandoUsuario ? "Nova senha (opcional)" : "Senha *"}
              type="password"
              size="sm"
              allowPasswordToggle
              value={form.password}
              disabled={salvando}
              required={!editandoUsuario}
              placeholder={
                editandoUsuario
                  ? "Deixe vazio para manter atual"
                  : "Digite a senha"
              }
              error={errosCampos.password}
              shakeSignal={shakeCampos.password}
              onChange={(e) => {
                limparErroCampo("password");
                setForm((prev) => ({ ...prev, password: e.target.value }));
              }}
            />

            <Select
              id="form-tipo"
              label="Perfil"
              size="sm"
              value={isMasterUi ? form.tipo : "usuario"}
              disabled={!isMasterUi || salvando}
              onChange={(e) =>
                setForm((prev) => ({
                  ...prev,
                  tipo: e.target.value as TipoUsuario,
                }))
              }
            >
              {isMasterUi && <option value="master">Master</option>}
              {isMasterUi && <option value="gerente">Gerente</option>}
              <option value="usuario">Usuário</option>
            </Select>

            <Input
              id="form-email"
              label="E-mail *"
              type="email"
              size="sm"
              value={form.email}
              disabled={salvando}
              required
              placeholder="usuario@empresa.com.br"
              error={errosCampos.email}
              shakeSignal={shakeCampos.email}
              onChange={(e) => {
                limparErroCampo("email");
                setForm((prev) => ({ ...prev, email: e.target.value }));
              }}
            />

            <Input
              id="form-telefone"
              label="Telefone (DDD + número) *"
              type="tel"
              inputMode="numeric"
              size="sm"
              value={form.telefone}
              disabled={salvando}
              required
              placeholder="(65) 99999-9999"
              error={errosCampos.telefone}
              shakeSignal={shakeCampos.telefone}
              onKeyDown={(e) => {
                if (
                  e.key.length === 1 &&
                  !e.ctrlKey &&
                  !e.metaKey &&
                  !e.altKey &&
                  !/\d/.test(e.key)
                ) {
                  avisarLetraTelefone();
                }
              }}
              onPaste={(e) => {
                const colado = e.clipboardData.getData("text");
                if (/\D/.test(colado)) {
                  avisarLetraTelefone();
                }
              }}
              onChange={(e) => {
                const raw = e.target.value;
                if (/\D/.test(raw.replace(/[()\s-]/g, ""))) {
                  avisarLetraTelefone();
                } else {
                  limparErroCampo("telefone");
                }
                const formatado = formatarTelefoneBR(raw);
                setForm((prev) => ({ ...prev, telefone: formatado }));
              }}
            />

            <Input
              id="form-endereco"
              label="Endereço"
              type="text"
              size="sm"
              groupClassName={styles.colSpan2}
              value={form.endereco}
              disabled={salvando}
              placeholder="Rua, número, bairro, cidade - UF"
              onChange={(e) =>
                setForm((prev) => ({ ...prev, endereco: e.target.value }))
              }
            />

            <div className={`${styles.checkboxRow} ${styles.colSpan2}`}>
              <input
                id="form-car"
                type="checkbox"
                checked={form.acesso_car_automatico}
                disabled={salvando}
                onChange={(e) =>
                  setForm((prev) => ({
                    ...prev,
                    acesso_car_automatico: e.target.checked,
                  }))
                }
              />
              <label htmlFor="form-car">Acesso CAR Automático</label>
            </div>

            <div className={`${styles.modalFooter} ${styles.colSpan2}`}>
              <Button
                type="submit"
                variant="primary"
                size="sm"
                isLoading={salvando}
                loadingText="Salvando..."
              >
                Salvar
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => tentarFechar(false)}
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
          aria-labelledby="confirmar-saida-titulo"
        >
          <div className={styles.submodalCard}>
            <div className={styles.submodalHeader}>
              <h4 id="confirmar-saida-titulo">Descartar alterações?</h4>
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