////////////////////////////////////////////
// --- Título e ícone da aba do navegador ---
////////////////////////////////////////////

import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

import type { IconeMenu } from "../components/layout/Sidebar";
import { SISTEMA_CONFIG } from "../config/settings";

const COR_FUNDO_FAVICON = "#1f6f43";
const COR_ICONE_FAVICON = "#f2f7f4";

const montarTituloAba = (tituloTela: string): string => {
  const tela = tituloTela.trim();
  if (!tela || tela === SISTEMA_CONFIG.titulo) {
    return SISTEMA_CONFIG.titulo;
  }
  return `${tela} · ${SISTEMA_CONFIG.titulo}`;
};

const montarSvgFavicon = (Icone: IconeMenu): string => {
  const iconeMarkup = renderToStaticMarkup(
    createElement(Icone, {
      size: 24,
      strokeWidth: 2,
      color: COR_ICONE_FAVICON,
      absoluteStrokeWidth: true,
    })
  )
    .replace(/\swidth="[^"]*"/, "")
    .replace(/\sheight="[^"]*"/, "")
    .replace("<svg", '<svg x="4" y="4" width="24" height="24"');

  return [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">`,
    `<rect width="32" height="32" rx="7" fill="${COR_FUNDO_FAVICON}"/>`,
    iconeMarkup,
    `</svg>`,
  ].join("");
};

const obterLinkIcone = (): HTMLLinkElement => {
  const existente = document.querySelector<HTMLLinkElement>("link[rel='icon']");
  if (existente) return existente;

  const link = document.createElement("link");
  link.rel = "icon";
  document.head.appendChild(link);
  return link;
};

export const aplicarAbaNavegador = (
  tituloTela: string,
  Icone: IconeMenu
): void => {
  document.title = montarTituloAba(tituloTela);

  const link = obterLinkIcone();
  link.type = "image/svg+xml";
  link.href = `data:image/svg+xml,${encodeURIComponent(montarSvgFavicon(Icone))}`;
};
