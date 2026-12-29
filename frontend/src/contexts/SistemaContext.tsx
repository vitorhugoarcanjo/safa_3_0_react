////////////////////////////////////////////
// --- Identidade do sistema lida do backend ---
////////////////////////////////////////////

import React, {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  carregarIdentidadeSistema,
  obterIdentidadeSistema,
  type IdentidadeSistema,
} from "../config/settings";

interface SistemaContextValue extends IdentidadeSistema {
  carregando: boolean;
}

const SistemaContext = createContext<SistemaContextValue | undefined>(undefined);

export const SistemaProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [identidade, setIdentidade] = useState<IdentidadeSistema>(
    obterIdentidadeSistema
  );
  const [carregando, setCarregando] = useState(true);

  useEffect(() => {
    let ativo = true;

    carregarIdentidadeSistema()
      .then((proxima) => {
        if (ativo) setIdentidade(proxima);
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });

    return () => {
      ativo = false;
    };
  }, []);

  return (
    <SistemaContext.Provider value={{ ...identidade, carregando }}>
      {children}
    </SistemaContext.Provider>
  );
};

export function useSistema(): SistemaContextValue {
  const ctx = useContext(SistemaContext);
  if (!ctx) {
    throw new Error("useSistema deve ser usado dentro de SistemaProvider.");
  }
  return ctx;
}
