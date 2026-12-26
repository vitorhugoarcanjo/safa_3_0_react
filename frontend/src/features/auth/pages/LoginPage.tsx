import React, { useState } from "react";
import { Lock, User } from "lucide-react";

import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { useAuth } from "../../../contexts/AuthContext";
import { useToast } from "../../../hooks/useToast";
import styles from "./LoginPage.module.css";

export interface LoginPageProps {
  tituloAcesso?: string;
}

export const LoginPage: React.FC<LoginPageProps> = ({
  tituloAcesso = "Acesso ao sistema",
}) => {
  const { login } = useAuth();
  const { toastSuccess, toastError, toastWarning } = useToast();

  const [loginId, setLoginId] = useState("");
  const [passwordHash, setPasswordHash] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!loginId.trim() || !passwordHash) {
      toastWarning("Preencha o Login ID e a senha.");
      return;
    }

    if (submitting) return;

    setSubmitting(true);
    try {
      const resultado = await login({
        login_id: loginId.trim(),
        password_hash: passwordHash,
      });

      if (resultado.ok) {
        toastSuccess(resultado.message);
      } else {
        toastError(resultado.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className={styles.loginPage}>
      <section className={styles.card} aria-label={tituloAcesso}>
        <header className={styles.header}>
          <div className={styles.lockBadge} aria-hidden="true">
            <Lock size={19} strokeWidth={2} />
          </div>
          <div>
            <h1 className={styles.title}>{tituloAcesso}</h1>
            <p className={styles.hint}>Informe suas credenciais corporativas</p>
          </div>
        </header>

        <form onSubmit={handleSubmit} className={styles.form} noValidate>
          <Input
            id="login_id"
            name="login_id"
            type="text"
            label="Login ID"
            placeholder="Digite seu Login ID"
            icon={<User size={16} strokeWidth={2} />}
            value={loginId}
            onChange={(e) => setLoginId(e.target.value)}
            onClear={
              loginId.length > 0 && !submitting
                ? () => setLoginId("")
                : undefined
            }
            clearLabel="Limpar Login ID"
            autoComplete="username"
            disabled={submitting}
          />

          <Input
            id="password_hash"
            name="password_hash"
            type="password"
            label="Senha"
            placeholder="Digite sua senha"
            icon={<Lock size={16} strokeWidth={2} />}
            allowPasswordToggle
            value={passwordHash}
            onChange={(e) => setPasswordHash(e.target.value)}
            autoComplete="current-password"
            disabled={submitting}
          />

          <Button type="submit" isLoading={submitting} loadingText="Entrando...">
            Entrar
          </Button>
        </form>
      </section>
    </main>
  );
};

export default LoginPage;