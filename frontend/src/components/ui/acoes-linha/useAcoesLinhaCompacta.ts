// Compacta as ações da linha quando a tabela passa a rolar na horizontal
// ou quando a tela deixa de ser um PC largo.

import { useLayoutEffect, useState, type RefObject } from "react";

const FOLGA_VOLTA = 8;

type Ouvinte = () => void;

interface EstadoTabela {
  compacto: boolean;
  larguraTabelaIcones: number;
  ouvintes: Set<Ouvinte>;
  observer: ResizeObserver;
}

const estados = new WeakMap<HTMLElement, EstadoTabela>();

function acharAreaRolavel(origem: HTMLElement | null): HTMLElement | null {
  let atual = origem?.parentElement ?? null;
  while (atual) {
    const estilo = getComputedStyle(atual);
    const overflowX = estilo.overflowX;
    if (overflowX === "auto" || overflowX === "scroll" || overflowX === "hidden") {
      return atual;
    }
    atual = atual.parentElement;
  }
  return null;
}

function telaEstreita(): boolean {
  return window.innerWidth <= 768;
}

function avisar(estado: EstadoTabela) {
  estado.ouvintes.forEach((ouvinte) => ouvinte());
}

function medir(area: HTMLElement, estado: EstadoTabela) {
  if (telaEstreita()) {
    if (!estado.compacto) {
      estado.compacto = true;
      avisar(estado);
    }
    return;
  }

  if (estado.compacto && estado.larguraTabelaIcones === 0) {
    estado.compacto = false;
    avisar(estado);
    requestAnimationFrame(() => medir(area, estado));
    return;
  }

  const overflow = area.scrollWidth > area.clientWidth + 1;

  if (!estado.compacto && overflow) {
    estado.larguraTabelaIcones = area.scrollWidth;
    estado.compacto = true;
    avisar(estado);
    return;
  }

  if (
    estado.compacto &&
    estado.larguraTabelaIcones > 0 &&
    area.clientWidth + 1 >= estado.larguraTabelaIcones + FOLGA_VOLTA
  ) {
    estado.compacto = false;
    avisar(estado);
    requestAnimationFrame(() => medir(area, estado));
  }
}

function obterEstado(area: HTMLElement): EstadoTabela {
  const existente = estados.get(area);
  if (existente) return existente;

  const overflow = area.scrollWidth > area.clientWidth + 1;
  const estado: EstadoTabela = {
    compacto: telaEstreita() || overflow,
    larguraTabelaIcones: !telaEstreita() && overflow ? area.scrollWidth : 0,
    ouvintes: new Set(),
    observer: new ResizeObserver(() => {
      medir(area, estado);
    }),
  };

  estado.observer.observe(area);
  const tabela = area.querySelector("table");
  if (tabela) estado.observer.observe(tabela);

  estados.set(area, estado);
  return estado;
}

export function useAcoesLinhaCompacta(
  raizRef: RefObject<HTMLElement | null>
): boolean {
  const [compacto, setCompacto] = useState(
    () => typeof window !== "undefined" && window.innerWidth <= 768
  );

  useLayoutEffect(() => {
    const area = acharAreaRolavel(raizRef.current);
    if (!area) {
      const atualizarJanela = () => setCompacto(telaEstreita());
      atualizarJanela();
      window.addEventListener("resize", atualizarJanela);
      return () => window.removeEventListener("resize", atualizarJanela);
    }

    const estado = obterEstado(area);

    const sincronizar = () => setCompacto(estado.compacto);
    estado.ouvintes.add(sincronizar);

    medir(area, estado);
    sincronizar();

    const onResize = () => medir(area, estado);
    window.addEventListener("resize", onResize);

    return () => {
      estado.ouvintes.delete(sincronizar);
      window.removeEventListener("resize", onResize);
      if (estado.ouvintes.size === 0) {
        estado.observer.disconnect();
        estados.delete(area);
      }
    };
  }, [raizRef]);

  return compacto;
}
