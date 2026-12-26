// frontend/src/contexts/AuthContext.tsx
////////////////////////////////////////////
// --- Contexto de autenticação e sessão ---
////////////////////////////////////////////

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import { LoadingModal } from "../components/ui/loading/LoadingModal";
import {
  consultarSessao,
  solicitarLogin,
  solicitarLogout,
} from "../features/auth/api";
import type {
  LoginPayload,
  ResultadoLogin,
  UsuarioSessao,
} from "../features/auth/types";
import { preloadAllPages } from "../utils/preloadPages";

interface AuthContextValue {
  user: UsuarioSessao | null;
  isAuthenticated: boolean;
  isCheckingSession: boolean;
  bootstrapped: boolean;
  login: (payload: LoginPayload) => Promise<ResultadoLogin>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [user, setUser] = useState<UsuarioSessao | null>(null);
  const [isCheckingSession, setIsCheckingSession] = useState(true);
  const [bootstrapped, setBootstrapped] = useState(false);
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [isPreloading, setIsPreloading] = useState(false);
  const [loadingText, setLoadingText] = useState({
    title: "Carregando SAFA...",
    subtitle: "Preparando páginas do sistema.",
  });

  const runPostLoginPreload = useCallback(async () => {
    setLoadingText({
      title: "Autenticado com sucesso",
      subtitle: "Pré-carregando páginas para evitar espera na navegação...",
    });
    setIsPreloading(true);
    try {
      await preloadAllPages();
    } finally {
      setIsPreloading(false);
    }
  }, []);

  const refreshSession = useCallback(async () => {
    // Só bloqueia a tela na primeira verificação. Depois disso, uma nova
    // checagem de sessão não pode desmontar a página atual.
    if (!bootstrapped) {
      setIsCheckingSession(true);
    }
    try {
      const data = await consultarSessao();
      const usuarioSessao =
        data.success && data.data?.authenticated && data.data.user
          ? data.data.user
          : null;

      if (!bootstrapped) {
        setUser(usuarioSessao);
        setBootstrapped(true);
      } else if (usuarioSessao) {
        // Sincroniza dados atualizados sem sobrescrever à toa se a resposta vier vazia
        setUser(usuarioSessao);
      }
    } catch {
      if (!bootstrapped) {
        setUser(null);
        setBootstrapped(true);
      }
    } finally {
      setIsCheckingSession(false);
    }
  }, [bootstrapped]);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  const login = useCallback(
    async (payload: LoginPayload): Promise<ResultadoLogin> => {
      setLoadingText({
        title: "Entrando...",
        subtitle: "Validando Login ID e senha no servidor.",
      });
      setIsLoggingIn(true);

      try {
        const data = await solicitarLogin(payload);

        if (!data.success || !data.data?.user) {
          return {
            ok: false,
            message: data.error || "Não foi possível realizar o login.",
          };
        }

        await runPostLoginPreload();
        setUser(data.data.user);
        setBootstrapped(true);

        return {
          ok: true,
          message: data.message || "Login realizado com sucesso!",
        };
      } catch (err: unknown) {
        const axiosErr = err as { response?: { data?: { error?: string } } };
        return {
          ok: false,
          message:
            axiosErr.response?.data?.error ||
            "Falha ao conectar com o servidor.",
        };
      } finally {
        setIsLoggingIn(false);
      }
    },
    [runPostLoginPreload]
  );

  const logout = useCallback(async () => {
    try {
      await solicitarLogout();
    } finally {
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isCheckingSession,
        bootstrapped,
        login,
        logout,
        refreshSession,
      }}
    >
      {children}
      <LoadingModal
        isOpen={isLoggingIn || isPreloading}
        title={loadingText.title}
        subtitle={loadingText.subtitle}
        chave={isPreloading ? "auth:preload" : "auth:login"}
      />
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth deve ser usado dentro de AuthProvider.");
  }
  return ctx;
}