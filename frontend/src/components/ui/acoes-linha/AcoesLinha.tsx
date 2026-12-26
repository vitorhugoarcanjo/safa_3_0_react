// frontend/src/components/ui/acoes-linha/AcoesLinha.tsx
// Ações da linha: ícones só no PC largo; 3 pontinhos quando a tabela rola ou a tela aperta.

import React, { useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { MoreVertical } from "lucide-react";

import { Button } from "../button/Button";
import { useAcoesLinhaCompacta } from "./useAcoesLinhaCompacta";
import styles from "./AcoesLinha.module.css";

export interface AcaoLinhaItem {
  chave: string;
  rotulo: string;
  icone: React.ReactNode;
  ariaLabel: string;
  title?: string;
  onClick?: () => void;
  href?: string;
  target?: string;
  rel?: string;
  disabled?: boolean;
  perigo?: boolean;
  /** Continua clicável para mostrar aviso, sem parecer ação disponível. */
  bloqueado?: boolean;
}

export interface AcoesLinhaProps {
  rotulo: string;
  acoes: AcaoLinhaItem[];
}

const LARGURA_MENU = 220;
const MARGEM_VIEWPORT = 8;

export const AcoesLinha: React.FC<AcoesLinhaProps> = ({ rotulo, acoes }) => {
  const menuId = useId();
  const raizRef = useRef<HTMLDivElement | null>(null);
  const botaoRef = useRef<HTMLDivElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const [aberto, setAberto] = useState(false);
  const [posicao, setPosicao] = useState({ top: 0, left: 0 });
  const compacto = useAcoesLinhaCompacta(raizRef);
  const menuAberto = aberto && compacto;

  useEffect(() => {
    if (!menuAberto) return;

    const atualizarPosicao = () => {
      const botao = botaoRef.current;
      if (!botao) return;
      const caixa = botao.getBoundingClientRect();
      const left = Math.min(
        Math.max(MARGEM_VIEWPORT, caixa.right - LARGURA_MENU),
        window.innerWidth - LARGURA_MENU - MARGEM_VIEWPORT
      );
      const alturaEstimada = acoes.length * 40 + 12;
      const cabeAbaixo = caixa.bottom + 4 + alturaEstimada < window.innerHeight;
      const top = cabeAbaixo
        ? caixa.bottom + 4
        : Math.max(MARGEM_VIEWPORT, caixa.top - alturaEstimada - 4);
      setPosicao({ top, left });
    };

    atualizarPosicao();

    const fechar = () => setAberto(false);
    const onPointerDown = (e: MouseEvent) => {
      const alvo = e.target as Node;
      if (menuRef.current?.contains(alvo) || botaoRef.current?.contains(alvo)) {
        return;
      }
      fechar();
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        fechar();
        botaoRef.current?.querySelector("button")?.focus();
      }
    };

    window.addEventListener("resize", atualizarPosicao);
    window.addEventListener("scroll", fechar, true);
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);

    return () => {
      window.removeEventListener("resize", atualizarPosicao);
      window.removeEventListener("scroll", fechar, true);
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [menuAberto, acoes.length]);

  const executar = (acao: AcaoLinhaItem) => {
    if (acao.disabled && !acao.bloqueado) return;
    setAberto(false);
    acao.onClick?.();
  };

  return (
    <div
      ref={raizRef}
      className={`${styles.raiz} ${compacto ? styles.compacto : ""}`}
    >
      <div className={styles.desktop}>
        {acoes.map((acao) =>
          acao.bloqueado ? (
            <span
              key={acao.chave}
              className={styles.btnBloqueado}
              role="button"
              tabIndex={0}
              aria-disabled="true"
              title={acao.title}
              aria-label={acao.ariaLabel}
              onClick={acao.onClick}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  acao.onClick?.();
                }
              }}
            >
              {acao.icone}
            </span>
          ) : (
            <Button
              key={acao.chave}
              type="button"
              variant={acao.perigo ? "ghostDanger" : "ghost"}
              size="sm"
              iconOnly
              disabled={acao.disabled}
              href={acao.href}
              target={acao.target}
              rel={acao.rel}
              title={acao.title}
              aria-label={acao.ariaLabel}
              onClick={acao.onClick}
            >
              {acao.icone}
            </Button>
          )
        )}
      </div>

      <div className={styles.mobile} ref={botaoRef}>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          iconOnly
          title={rotulo}
          aria-label={rotulo}
          aria-haspopup="menu"
          aria-expanded={menuAberto}
          aria-controls={menuAberto ? menuId : undefined}
          onClick={() => setAberto((prev) => !prev)}
        >
          <MoreVertical size={16} strokeWidth={1.75} />
        </Button>
      </div>

      {menuAberto &&
        createPortal(
          <div
            ref={menuRef}
            id={menuId}
            className={styles.menu}
            role="menu"
            aria-label={rotulo}
            style={{ top: posicao.top, left: posicao.left }}
          >
            {acoes.map((acao) => {
              const classeItem = [
                styles.item,
                acao.perigo ? styles.itemPerigo : "",
                acao.bloqueado ? styles.itemBloqueado : "",
              ]
                .filter(Boolean)
                .join(" ");

              return (
                <Button
                  key={acao.chave}
                  type="button"
                  variant={acao.perigo ? "ghostDanger" : "ghost"}
                  size="sm"
                  className={classeItem}
                  disabled={acao.disabled && !acao.bloqueado}
                  href={acao.href}
                  target={acao.target}
                  rel={acao.rel}
                  title={acao.title}
                  aria-label={acao.ariaLabel}
                  role="menuitem"
                  onClick={() => {
                    if (acao.href && !acao.disabled) {
                      setAberto(false);
                      return;
                    }
                    executar(acao);
                  }}
                >
                  <span className={styles.itemIcone} aria-hidden="true">
                    {acao.icone}
                  </span>
                  {acao.rotulo}
                </Button>
              );
            })}
          </div>,
          document.body
        )}
    </div>
  );
};
