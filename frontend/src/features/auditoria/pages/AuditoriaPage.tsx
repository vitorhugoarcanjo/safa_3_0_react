// frontend/src/features/auditoria/pages/AuditoriaPage.tsx
import React, { useEffect, useRef, useState } from "react";
import { Eye, RotateCcw } from "lucide-react";
import { AcoesLinha } from "../../../components/ui/acoes-linha/AcoesLinha";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Select } from "../../../components/ui/select/Select";
import { AuditoriaDetalheModal } from "../components/AuditoriaDetalheModal";
import { CelulaListaAuditoria } from "../components/CelulaListaAuditoria";
import {
  ehStatusAlerta,
  extrairDetalhesRegistro,
  formatarAlvo,
  formatarResumoLimpo,
  formatarStatusOuEvento,
  listarAlvosRegistro,
  montarPartesResumo,
  tituloAlvo,
} from "../exibicao";
import { useAuditoria } from "../hooks";
import {
  montarPedidoReconsulta,
  montarUrlReconsulta,
} from "../reconsulta";
import type { RegistroAuditoria } from "../types";
import styles from "./AuditoriaPage.module.css";

export const AuditoriaPage: React.FC = () => {
  const {
    filtros,
    registros,
    registrosPagina,
    usuarios,
    paginaAtual,
    totalPaginas,
    itensPorPagina,
    carregando,
    atualizandoLista,
    erro,
    atualizarModulo,
    atualizarUsuario,
    atualizarBusca,
    aplicarFiltros,
    limparFiltros,
    irPaginaAnterior,
    irProximaPagina,
  } = useAuditoria();

  const [registroSelecionado, setRegistroSelecionado] =
    useState<RegistroAuditoria | null>(null);

  const tabelaWrapRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (tabelaWrapRef.current) {
      tabelaWrapRef.current.scrollTop = 0;
    }
  }, [paginaAtual, registros.length]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await aplicarFiltros();
  };

  const mostrarPaginacao = registros.length > itensPorPagina;
  const inicioExibicao =
    registros.length === 0 ? 0 : (paginaAtual - 1) * itensPorPagina + 1;
  const fimExibicao = Math.min(paginaAtual * itensPorPagina, registros.length);
  const ocupado = carregando || atualizandoLista;

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregando}
        title="Carregando auditoria..."
        subtitle="Consultando histórico de pesquisas."
      />

      <div className={styles.conteudoPrincipal}>
        <section className={styles.blocoBase}>
          <form
            id="form-auditoria"
            className={styles.gradeConsulta}
            onSubmit={handleSubmit}
          >
            <Select
              id="filtro-modulo"
              label="Módulo"
              size="sm"
              value={filtros.modulo}
              disabled={carregando}
              onChange={(e) => atualizarModulo(e.target.value)}
            >
              <option value="">Todos os módulos</option>
              <option value="trabalho_escravo">Trabalho Escravo</option>
              <option value="protocolo_primi">Protocolo PRIMI</option>
              <option value="boi_na_linha">Programa Boi na Linha</option>
              <option value="analise_imovel_rural">
                Análise Ambiental de Imóvel Rural
              </option>
            </Select>

            <Select
              id="filtro-usuario"
              label="Usuário"
              size="sm"
              value={filtros.userId}
              disabled={carregando}
              onChange={(e) => atualizarUsuario(e.target.value)}
            >
              <option value="todos">Todos permitidos</option>
              {usuarios.map((u) => (
                <option key={u.id} value={String(u.id)}>
                  {u.name} ({u.tipo})
                </option>
              ))}
            </Select>

            <Input
              id="auditoria-busca-input"
              name="auditoria_busca"
              label="Buscar"
              type="text"
              autoComplete="on"
              size="sm"
              placeholder="Digite CPF/CNPJ, nome ou status..."
              value={filtros.busca}
              onChange={(e) => atualizarBusca(e.target.value)}
              onClear={
                filtros.busca.length > 0 ? () => atualizarBusca("") : undefined
              }
              clearLabel="Limpar busca"
            />
          </form>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultadoTabela}`}>
          {erro ? (
            <div className={styles.estadoGuia}>
              <strong>Falha ao carregar registros</strong>
              <span>{erro}</span>
            </div>
          ) : registros.length === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum registro encontrado</strong>
              <span>Ajuste os filtros e tente novamente.</span>
            </div>
          ) : (
            <>
              <div className={styles.topoTabela}>
                <span>
                  Exibindo {inicioExibicao}–{fimExibicao} de{" "}
                  <strong>{registros.length}</strong> registro(s)
                  {atualizandoLista ? " · Atualizando..." : ""}
                </span>
                {mostrarPaginacao && (
                  <div className={styles.paginacaoTopo}>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={irPaginaAnterior}
                      disabled={ocupado || paginaAtual <= 1}
                    >
                      Anterior
                    </Button>
                    <span className={styles.infoPagina}>
                      Página {paginaAtual} de {totalPaginas}
                    </span>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={irProximaPagina}
                      disabled={ocupado || paginaAtual >= totalPaginas}
                    >
                      Próximo
                    </Button>
                  </div>
                )}
              </div>

              <div
                ref={tabelaWrapRef}
                className={`${styles.tabelaWrap} ${
                  atualizandoLista ? styles.tabelaAtualizando : ""
                }`}
              >
                <table className={styles.tabela}>
                  <thead>
                    <tr>
                      <th className={styles.colData}>Data / Hora</th>
                      <th className={styles.colUsuario}>Usuário</th>
                      <th className={styles.colModulo}>Módulo</th>
                      <th className={styles.colAlvo}>Alvo / Ref.</th>
                      <th className={styles.colResumo}>Resumo</th>
                      <th className={styles.colStatus}>Status</th>
                      <th className={styles.colAcao}>Ações</th>
                    </tr>
                  </thead>
                  <tbody>
                    {registrosPagina.map((reg) => {
                      const detalhes = extrairDetalhesRegistro(reg);
                      const statusTexto = formatarStatusOuEvento(reg);
                      const reprovado = ehStatusAlerta(reg, statusTexto);
                      const alvoTexto = formatarAlvo(reg);
                      const alvoTitulo = tituloAlvo(reg);
                      const alvos = listarAlvosRegistro(reg);
                      const partesResumo = montarPartesResumo(reg, detalhes);
                      const resumoTexto = formatarResumoLimpo(reg, detalhes);
                      const pedidoReconsulta = montarPedidoReconsulta(reg);

                      return (
                        <tr key={reg.id}>
                          <td className={styles.colData} data-label="Data / Hora">
                            <span
                              className={styles.textoTruncado}
                              title={reg.timestamp || "-"}
                            >
                              {reg.timestamp || "-"}
                            </span>
                          </td>
                          <td className={styles.colUsuario} data-label="Usuário">
                            <span
                              className={`${styles.textoTruncado} ${styles.textoTruncadoLargo}`}
                              title={reg.usuario_nome}
                            >
                              {reg.usuario_nome}
                            </span>
                          </td>
                          <td className={styles.colModulo} data-label="Módulo">
                            <span
                              className={styles.textoTruncado}
                              title={reg.modulo_formatado || reg.modulo || "-"}
                            >
                              {reg.modulo_formatado || reg.modulo || "-"}
                            </span>
                          </td>
                          <td className={styles.colAlvo} data-label="Alvo / Ref." title={alvoTitulo}>
                            {alvos.length > 1 ? (
                              <CelulaListaAuditoria itens={alvos} />
                            ) : (
                              <span
                                className={styles.textoTruncado}
                                title={alvoTitulo}
                              >
                                {alvoTexto}
                              </span>
                            )}
                          </td>
                          <td className={styles.colResumo} data-label="Resumo" title={resumoTexto}>
                            <span className={styles.resumoCelula}>
                              {partesResumo.map((parte) => (
                                <span
                                  key={`${reg.id}-${parte}`}
                                  className={styles.chipResumo}
                                  title={parte}
                                >
                                  {parte}
                                </span>
                              ))}
                            </span>
                          </td>
                          <td className={styles.colStatus} data-label="Status">
                            <span
                              className={`${styles.statusBadge} ${
                                reprovado ? styles.statusAlerta : styles.statusOk
                              }`}
                              title={statusTexto}
                            >
                              {statusTexto}
                            </span>
                          </td>
                          <td className={styles.colAcao} data-label="Ações">
                            <AcoesLinha
                              rotulo="Ações do registro"
                              acoes={[
                                {
                                  chave: "detalhes",
                                  rotulo: "Ver detalhes completos",
                                  icone: <Eye size={14} strokeWidth={1.75} />,
                                  title: "Ver detalhes completos",
                                  ariaLabel: "Ver detalhes completos",
                                  onClick: () => setRegistroSelecionado(reg),
                                },
                                {
                                  chave: "reconsultar",
                                  rotulo: "Reconsultar em outra guia",
                                  icone: (
                                    <RotateCcw size={14} strokeWidth={1.75} />
                                  ),
                                  href: pedidoReconsulta
                                    ? montarUrlReconsulta(pedidoReconsulta)
                                    : undefined,
                                  target: "_blank",
                                  rel: "noopener noreferrer",
                                  disabled: !pedidoReconsulta,
                                  title: pedidoReconsulta
                                    ? "Reconsultar em outra guia"
                                    : "Este registro não tem parâmetros suficientes para reconsultar",
                                  ariaLabel: "Reconsultar em outra guia",
                                },
                              ]}
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          <Button
            type="submit"
            form="form-auditoria"
            variant="primary"
            size="sm"
            isLoading={carregando}
            loadingText="Filtrando..."
            disabled={ocupado}
          >
            Filtrar
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={limparFiltros}
            disabled={ocupado}
          >
            <span className={styles.rotuloCompleto}>Limpar filtros</span>
            <span className={styles.rotuloCurto}>Limpar</span>
          </Button>
        </div>
        <span className={styles.dicaBarraPilula}>
          50 registros por página · ordenação por data/hora gerada
        </span>
      </footer>

      <AuditoriaDetalheModal
        registro={registroSelecionado}
        onFechar={() => setRegistroSelecionado(null)}
      />
    </div>
  );
};
