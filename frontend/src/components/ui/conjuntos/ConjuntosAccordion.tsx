import React, { useEffect, useRef, useState } from "react";
import type {
  ConjuntoAccordionItem,
  ConjuntosAccordionProps,
  ValorCelulaPreview,
} from "./ConjuntosAccordion.types";
import styles from "./ConjuntosAccordion.module.css";

export type {
  ConjuntoAccordionItem,
  ConjuntosAccordionProps,
  TabelaPreviewItem,
  ValorCelulaPreview,
} from "./ConjuntosAccordion.types";

const MARGEM_ROLAGEM_PX = 4;
const DURACAO_ANIMACAO_MS = 280; // mantenha igual ao transition de .colapsavel no CSS
// Rola só depois da animação, quando a altura final do bloco já é conhecida.
const ATRASO_ROLAGEM_MS = DURACAO_ANIMACAO_MS + 50;

function renderCelula(valor: ValorCelulaPreview) {
  if (valor === null || valor === undefined || valor === "") {
    return "-";
  }

  if (React.isValidElement(valor)) {
    return valor;
  }

  const texto = String(valor);
  if (texto.trim() === "") {
    return "-";
  }

  if (texto.startsWith("http://") || texto.startsWith("https://")) {
    return (
      <a
        href={texto}
        target="_blank"
        rel="noopener noreferrer"
        className={styles.linkCelula}
      >
        {texto}
      </a>
    );
  }

  return texto;
}

/**
 * Sobe a árvore até achar quem de fato rola: tem overflow auto/scroll E conteúdo
 * maior que a área visível (assim funciona mesmo se houver um wrapper rolável por fora).
 */
function acharContainerRolavel(inicio: HTMLElement | null): HTMLElement | null {
  let atual: HTMLElement | null = inicio;
  while (atual) {
    const overflowY = window.getComputedStyle(atual).overflowY;
    const podeRolar = overflowY === "auto" || overflowY === "scroll";
    if (podeRolar && atual.scrollHeight > atual.clientHeight + 1) return atual;
    atual = atual.parentElement;
  }
  return null;
}

function tabelaTemConteudo(tabela: ConjuntoAccordionItem["tabelas"][number]) {
  return (
    tabela.total > 0 ||
    (Array.isArray(tabela.preview) && tabela.preview.length > 0) ||
    (Array.isArray(tabela.itens_erro) && tabela.itens_erro.length > 0)
  );
}

function montarChaveTabela(
  chaveConjunto: string,
  tabela: ConjuntoAccordionItem["tabelas"][number],
  idxTabela: number
) {
  return `${chaveConjunto}-${tabela.codigo ?? tabela.tabela}-${idxTabela}`;
}

/**
 * Abre/fecha com animação suave de altura (grid 0fr -> 1fr).
 * O conteúdo só existe no DOM enquanto aberto (ou fechando), então a tela
 * continua leve mesmo com muitos registros.
 */
const Colapsavel: React.FC<{
  aberto: boolean;
  id?: string;
  children: React.ReactNode;
}> = ({ aberto, id, children }) => {
  const [montado, setMontado] = useState(aberto);
  const [expandido, setExpandido] = useState(false);

  useEffect(() => {
    if (aberto) {
      setMontado(true);
      let r2 = 0;
      // Dois frames: garante que o estado "fechado" foi pintado antes de expandir.
      const r1 = requestAnimationFrame(() => {
        r2 = requestAnimationFrame(() => setExpandido(true));
      });
      return () => {
        cancelAnimationFrame(r1);
        cancelAnimationFrame(r2);
      };
    }

    setExpandido(false);
    const timer = window.setTimeout(
      () => setMontado(false),
      DURACAO_ANIMACAO_MS + 80
    );
    return () => window.clearTimeout(timer);
  }, [aberto]);

  if (!montado) return null;

  return (
    <div
      id={id}
      className={`${styles.colapsavel} ${
        expandido ? styles.colapsavelAberto : ""
      }`}
    >
      <div className={styles.colapsavelInterno}>{children}</div>
    </div>
  );
};

export const ConjuntosAccordion: React.FC<ConjuntosAccordionProps> = ({
  conjuntos,
  onAbrirDescricao,
  textoSemDadosTabela = "Nenhum registro para mostrar.",
  tituloPrevia = "Prévia dos Dados",
  className = "",
}) => {
  const [conjuntosAbertos, setConjuntosAbertos] = useState<
    Record<string, boolean>
  >({});
  const [tabelasAbertas, setTabelasAbertas] = useState<
    Record<string, boolean>
  >({});

  const raizRef = useRef<HTMLDivElement | null>(null);
  const refsConjuntos = useRef<Record<string, HTMLDivElement | null>>({});
  const refsTabelas = useRef<Record<string, HTMLDivElement | null>>({});
  const timerRolagemRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRolagemRef.current !== null) {
        window.clearTimeout(timerRolagemRef.current);
      }
    };
  }, []);

  /**
   * Ao abrir um bloco, ele "sobe" até o topo da área visível, para os registros
   * aparecerem na tela. Se o bloco já está todo visível, não mexe em nada.
   * (Se o fim da lista impedir de subir mais, o navegador limita sozinho.)
   */
  const rolarAteElemento = (el: HTMLElement | null) => {
    const container = acharContainerRolavel(raizRef.current);
    if (!el || !container) return;

    const areaContainer = container.getBoundingClientRect();
    const areaEl = el.getBoundingClientRect();

    const cortadoEmBaixo = areaEl.bottom > areaContainer.bottom - 2;
    const cortadoEmCima = areaEl.top < areaContainer.top;
    if (!cortadoEmBaixo && !cortadoEmCima) return;

    const deslocamento = areaEl.top - areaContainer.top - MARGEM_ROLAGEM_PX;
    if (Math.abs(deslocamento) > 1) {
      container.scrollBy({ top: deslocamento, behavior: "smooth" });
    }
  };

  const agendarRolagem = (getEl: () => HTMLElement | null) => {
    if (timerRolagemRef.current !== null) {
      window.clearTimeout(timerRolagemRef.current);
    }
    // Espera o React pintar o conteúdo recém-aberto antes de medir.
    timerRolagemRef.current = window.setTimeout(() => {
      requestAnimationFrame(() => rolarAteElemento(getEl()));
    }, ATRASO_ROLAGEM_MS);
  };

  const alternarConjunto = (
    conjunto: ConjuntoAccordionItem,
    chave: string,
    habilitado: boolean
  ) => {
    if (!habilitado) return;
    const vaiAbrir = !conjuntosAbertos[chave];

    setConjuntosAbertos((prev) => ({ ...prev, [chave]: vaiAbrir }));

    if (!vaiAbrir) return;

    // Só uma tabela com dados? Já abre ela, para o usuário ver os registros de cara.
    const comDados = conjunto.tabelas
      .map((t, idx) => ({ t, idx }))
      .filter(({ t }) => tabelaTemConteudo(t));

    if (comDados.length === 1) {
      const { t, idx } = comDados[0];
      const chaveTabela = montarChaveTabela(chave, t, idx);
      setTabelasAbertas((prev) =>
        prev[chaveTabela] === undefined
          ? { ...prev, [chaveTabela]: true }
          : prev
      );
    }

    agendarRolagem(() => refsConjuntos.current[chave] ?? null);
  };

  const alternarTabela = (chave: string, habilitado: boolean) => {
    if (!habilitado) return;
    const vaiAbrir = !tabelasAbertas[chave];
    setTabelasAbertas((prev) => ({ ...prev, [chave]: vaiAbrir }));

    if (vaiAbrir) {
      agendarRolagem(() => refsTabelas.current[chave] ?? null);
    }
  };

  return (
    <div
      ref={raizRef}
      className={`${styles.areaConjuntosScroll} ${className}`.trim()}
    >
      <div className={styles.listaConjuntos}>
        {conjuntos.map((conjunto, idxConjunto) => {
          const chaveConjunto = `${conjunto.nome}-${idxConjunto}`;
          const possuiDados =
            typeof conjunto.possui_dados === "boolean"
              ? conjunto.possui_dados
              : conjunto.total_registros > 0 ||
                conjunto.tabelas.some((t) => t.total > 0);
          const estaAberto =
            Boolean(conjuntosAbertos[chaveConjunto]) && possuiDados;
          const temDescricao = Boolean(
            conjunto.descricao && conjunto.descricao.trim()
          );
          const idConteudo = `conjunto-conteudo-${idxConjunto}`;

          return (
            <div
              key={chaveConjunto}
              ref={(el) => {
                refsConjuntos.current[chaveConjunto] = el;
              }}
              className={`${styles.itemConjunto} ${
                possuiDados
                  ? styles.itemConjuntoComDados
                  : styles.itemConjuntoVazio
              } ${estaAberto ? styles.itemConjuntoAberto : ""}`}
            >
              <div
                className={`${styles.linhaConjunto} ${
                  possuiDados
                    ? styles.linhaConjuntoAtiva
                    : styles.linhaConjuntoVazia
                }`}
                onClick={() =>
                  alternarConjunto(conjunto, chaveConjunto, possuiDados)
                }
              >
                <div className={styles.colunaEsquerda}>
                  {possuiDados && temDescricao && onAbrirDescricao && (
                    <button
                      type="button"
                      className={styles.botaoInfo}
                      title={`Sobre ${conjunto.nome}`}
                      aria-label={`Informações sobre ${conjunto.nome}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        onAbrirDescricao(conjunto);
                      }}
                    >
                      i
                    </button>
                  )}
                </div>

                <button
                  type="button"
                  className={styles.gatilhoLinhaInteira}
                  disabled={!possuiDados}
                  aria-expanded={estaAberto}
                  aria-controls={estaAberto ? idConteudo : undefined}
                  onClick={(e) => {
                    e.stopPropagation();
                    alternarConjunto(conjunto, chaveConjunto, possuiDados);
                  }}
                >
                  <span className={styles.centroTitulo}>
                    <span className={styles.tituloConjunto}>
                      {conjunto.nome}
                    </span>
                    <span
                      className={`${styles.badgeContagem} ${
                        possuiDados ? styles.badgeComDados : styles.badgeZero
                      }`}
                    >
                      {conjunto.total_registros} registro(s)
                    </span>
                  </span>
                </button>

                <div className={styles.metaConjunto}>
                  {possuiDados && (
                    <span
                      aria-hidden="true"
                      className={`${styles.seta} ${
                        estaAberto ? styles.setaAberta : ""
                      }`}
                    >
                      ▼
                    </span>
                  )}
                </div>
              </div>

              <Colapsavel aberto={estaAberto} id={idConteudo}>
                <div className={styles.conteudoConjunto}>
                  <div className={styles.listaTabelas}>
                    {conjunto.tabelas.map((tabelaItem, idxTabela) => {
                      const chaveTabela = montarChaveTabela(
                        chaveConjunto,
                        tabelaItem,
                        idxTabela
                      );
                      const itensErro = (tabelaItem.itens_erro ?? [])
                        .map((item) => item.trim())
                        .filter(Boolean);
                      const tabelaTemDados = tabelaTemConteudo(tabelaItem);
                      const tabelaClicavel =
                        tabelaTemDados || Boolean(tabelaItem.erro_tabela);
                      const tabelaAberta =
                        Boolean(tabelasAbertas[chaveTabela]) && tabelaClicavel;

                      return (
                        <div
                          key={chaveTabela}
                          ref={(el) => {
                            refsTabelas.current[chaveTabela] = el;
                          }}
                          className={`${styles.itemTabela} ${
                            tabelaTemDados
                              ? styles.itemTabelaComDados
                              : styles.itemTabelaVazia
                          } ${tabelaAberta ? styles.itemTabelaAberta : ""}`}
                        >
                          <button
                            type="button"
                            className={styles.gatilhoTabela}
                            disabled={!tabelaClicavel}
                            aria-expanded={tabelaAberta}
                            onClick={() =>
                              alternarTabela(chaveTabela, tabelaClicavel)
                            }
                          >
                            <span className={styles.infoTabela}>
                              <span className={styles.nomeTabela}>
                                {tabelaItem.tabela}
                              </span>
                              <span
                                className={`${styles.badgeContagem} ${
                                  tabelaTemDados
                                    ? styles.badgeComDados
                                    : styles.badgeZero
                                }`}
                              >
                                {tabelaItem.total} registro(s)
                              </span>
                            </span>

                            {tabelaClicavel && (
                              <span
                                aria-hidden="true"
                                className={`${styles.seta} ${
                                  tabelaAberta ? styles.setaAberta : ""
                                }`}
                              >
                                ▼
                              </span>
                            )}
                          </button>

                          <Colapsavel aberto={tabelaAberta}>
                            <div className={styles.conteudoTabela}>
                              {itensErro.length > 0 ? (
                                <ul className={styles.listaErrosTabela}>
                                  {itensErro.map((itemTexto, idxErro) => (
                                    <li
                                      key={`${chaveTabela}-erro-${idxErro}`}
                                      className={styles.itemErroTabela}
                                    >
                                      {itemTexto}
                                    </li>
                                  ))}
                                </ul>
                              ) : tabelaItem.erro_tabela ? (
                                <div className={styles.semDados}>
                                  {tabelaItem.erro_tabela}
                                </div>
                              ) : tabelaTemDados ? (
                                <div>
                                  <h5 className={styles.tituloPrevia}>
                                    {tituloPrevia}
                                  </h5>
                                  <div className={styles.tabelaWrapper}>
                                    <table className={styles.tabelaPrevia}>
                                      <thead>
                                        <tr>
                                          {tabelaItem.colunas.map(
                                            (coluna, idxCol) => (
                                              <th key={`${coluna}-${idxCol}`}>
                                                {coluna}
                                              </th>
                                            )
                                          )}
                                        </tr>
                                      </thead>
                                      <tbody>
                                        {tabelaItem.preview.map(
                                          (linha, idxLinha) => (
                                            <tr key={idxLinha}>
                                              {linha.map((valor, idxVal) => (
                                                <td key={idxVal}>
                                                  {renderCelula(valor)}
                                                </td>
                                              ))}
                                            </tr>
                                          )
                                        )}
                                      </tbody>
                                    </table>
                                  </div>
                                </div>
                              ) : (
                                <div className={styles.semDados}>
                                  {textoSemDadosTabela}
                                </div>
                              )}
                            </div>
                          </Colapsavel>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </Colapsavel>
            </div>
          );
        })}
      </div>
    </div>
  );
};