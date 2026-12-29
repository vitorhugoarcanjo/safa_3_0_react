// frontend/src/contexts/AuthContext.tsx
////////////////////////////////////////////
// --- Contexto de autenticação e sessão ---
////////////////////////////////////////////

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";

import { LoadingModal } from "../components/ui/loading/LoadingModal";
import {
  consultarSessao,
  solicitarHeartbeat,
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

const HEARTBEAT_INTERVALO_MS = 60_000;
const HEARTBEAT_COOLDOWN_MS = 20_000;

function statusHttpDoErro(err: unknown): number | undefined {
  return (err as { response?: { status?: number } }).response?.status;
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [user, setUser] = useState<UsuarioSessao | null>(null);
  const [isCheckingSession, setIsCheckingSession] = useState(true);
  const [bootstrapped, setBootstrapped] = useState(false);
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [isPreloading, setIsPreloading] = useState(false);
  const [loadingText, setLoadingText] = useState({
    title: "Carregando SAFA...",
    subtitle: "Preparando páginas do sistema.",
  });
  const ultimoHeartbeatRef = useRef<number>(0);
  const heartbeatEmCursoRef = useRef<boolean>(false);
  const logoutEmCursoRef = useRef<boolean>(false);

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
    if (logoutEmCursoRef.current) return;

    logoutEmCursoRef.current = true;
    setLoadingText({
      title: "Saindo...",
      subtitle: "Encerrando a sessão no servidor.",
    });
    setIsLoggingOut(true);

    const inicio = Date.now();
    try {
      await solicitarLogout();
    } finally {
      // O LoadingModal só aparece depois de ~150ms. Sem um mínimo, o logout
      // rápido demais some sem o aviso visual.
      const restante = 500 - (Date.now() - inicio);
      if (restante > 0) {
        await new Promise((resolve) => {
          window.setTimeout(resolve, restante);
        });
      }
      setUser(null);
      setIsLoggingOut(false);
      logoutEmCursoRef.current = false;
    }
  }, []);

  const isAuthenticated = Boolean(user);

  useEffect(() => {
    if (!isAuthenticated) {
      ultimoHeartbeatRef.current = 0;
      heartbeatEmCursoRef.current = false;
      return;
    }

    let cancelado = false;

    const enviarHeartbeat = async (respeitarCooldown: boolean) => {
      if (cancelado) return;
      if (document.visibilityState !== "visible") return;
      if (heartbeatEmCursoRef.current) return;

      const agora = Date.now();
      if (
        respeitarCooldown &&
        agora - ultimoHeartbeatRef.current < HEARTBEAT_COOLDOWN_MS
      ) {
        return;
      }

      heartbeatEmCursoRef.current = true;
      ultimoHeartbeatRef.current = agora;
      try {
        await solicitarHeartbeat();
      } catch (err: unknown) {
        const status = statusHttpDoErro(err);
        if (!cancelado && (status === 401 || status === 403)) {
          setUser(null);
        }
      } finally {
        heartbeatEmCursoRef.current = false;
      }
    };

    const onVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        void enviarHeartbeat(true);
      }
    };

    void enviarHeartbeat(false);
    const timer = window.setInterval(() => {
      void enviarHeartbeat(false);
    }, HEARTBEAT_INTERVALO_MS);
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      cancelado = true;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [isAuthenticated]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated,
        isCheckingSession,
        bootstrapped,
        login,
        logout,
        refreshSession,
      }}
    >
      {children}
      <LoadingModal
        isOpen={isLoggingIn || isPreloading || isLoggingOut}
        title={loadingText.title}
        subtitle={loadingText.subtitle}
        chave={
          isLoggingOut
            ? "auth:logout"
            : isPreloading
              ? "auth:preload"
              : "auth:login"
        }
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
