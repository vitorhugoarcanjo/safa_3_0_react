import { useEffect, useRef } from "react";

/**
 * Executa a ação de fechar o menu lateral ao montar a tela
 * ou quando uma chave de tela/rota mudar.
 */
export function useFecharMenuAoEntrar(
  fecharMenu?: (() => void) | null,
  gatilho?: unknown
) {
  const fecharRef = useRef(fecharMenu);
  fecharRef.current = fecharMenu;

  const montouRef = useRef(false);

  useEffect(() => {
    if (!montouRef.current) {
      montouRef.current = true;
      fecharRef.current?.();
      return;
    }
    fecharRef.current?.();
  }, [gatilho]);
}