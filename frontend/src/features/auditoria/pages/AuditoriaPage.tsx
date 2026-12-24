// frontend/src/features/auditoria/pages/AuditoriaPage.tsx
import React, { useEffect, useRef, useState } from "react";
import { Eye } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Select } from "../../../components/ui/select/Select";
import { AuditoriaDetalheModal } from "../components/AuditoriaDetalheModal";
import { useAuditoria } from "../hooks";
import type { DetalhesAuditoria, RegistroAuditoria } from "../types";
import styles from "./AuditoriaPage.module.css";

const ROTULOS_CAMPOS_USUARIO: Record<string, string> = {
  name: "Nome",
  email: "E-mail",
  telefone: "Telefone",
  endereco: "Endereço",
  tipo: "Perfil",
  acesso_car_automatico: "CAR Auto",
  ativo: "Situação",
  password: "Senha",
};

const ROTULOS_EVENTO_USUARIO: Record<string, string> = {
  USUARIO_CRIADO: "Usuário criado",
  USUARIO_EDITADO: "Usuário editado",
  USUARIO_INATIVADO: "Usuário inativado",
  USUARIO_REATIVADO: "Usuário reativado",
};

function parseObjetoJsonSeguro(valor: unknown): Record<string, unknown> {
  if (!valor) return {};
  if (typeof valor === "object" && !Array.isArray(valor)) {
    return valor as Record<string, unknown>;
  }
  if (typeof valor === "string" && valor.trim()) {
    try {
      const parsed = JSON.parse(valor);
      if (typeof parsed === "string") {
        const parsedTwice = JSON.parse(parsed);
        if (
          parsedTwice &&
          typeof parsedTwice === "object" &&
          !Array.isArray(parsedTwice)
        ) {
          return parsedTwice as Record<string, unknown>;
        }
      }
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>;
      }
    } catch {
      return {};
    }
  }
  return {};
}

function extrairDetalhesRegistro(reg: RegistroAuditoria): DetalhesAuditoria {
  const direto = parseObjetoJsonSeguro(reg.detalhes);
  if (Object.keys(direto).length > 0) {
    return direto as DetalhesAuditoria;
  }
  return parseObjetoJsonSeguro(reg.detalhes_json) as DetalhesAuditoria;
}

function formatarValorCampoUsuario(campo: string, valor: unknown): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (campo === "ativo") {
    return valor === true || valor === 1 || valor === "1" ? "Ativo" : "Inativo";
  }
  if (campo === "acesso_car_automatico") {
    return valor === true || valor === 1 || valor === "1" ? "Sim" : "Não";
  }
  if (typeof valor === "boolean") {
    return valor ? "Sim" : "Não";
  }
  return String(valor);
}

function formatarStatusOuEvento(reg: RegistroAuditoria): string {
  if (reg.modulo === "config_usuarios") {
    const acao = String(reg.acao || reg.status_geral || "").trim();
    if (!acao) return "Registro de usuário";
    return ROTULOS_EVENTO_USUARIO[acao] || acao;
  }

  const status = String(reg.status_geral || "").trim();
  if (!status) return "-";
  if (/^sem[_\s-]?restric/i.test(status)) return "Sem restrição";
  if (/^com[_\s-]?restric/i.test(status)) return "Com restrição";
  return status;
}

function ehStatusAlerta(reg: RegistroAuditoria, statusTexto: string): boolean {
  if (reg.modulo === "config_usuarios") {
    const acao = String(reg.acao || reg.status_geral || "");
    return /inativad|erro|falha|bloquead/i.test(acao);
  }
  return /^(com[_\s-]?restric|reprovad|erro|falha|alerta)/i.test(statusTexto);
}

function formatarAlvo(reg: RegistroAuditoria, detalhes: DetalhesAuditoria): string {
  if (reg.modulo === "config_usuarios") {
    const login = String(detalhes.alvo_login || "").trim();
    const nome = String(detalhes.alvo_nome || "").trim();
    if (nome && login) return `${nome} (${login})`;
    if (nome || login) return nome || login;
  }

  if (reg.fazenda_destino_itens && reg.fazenda_destino_itens.length > 0) {
    return reg.fazenda_destino_itens[0];
  }
  if (reg.fazenda_destino && reg.fazenda_destino.trim()) {
    return reg.fazenda_destino.trim();
  }
  if (reg.cnpjcpf_itens && reg.cnpjcpf_itens.length > 0) {
    return reg.cnpjcpf_itens[0];
  }
  if (reg.cnpjcpf && reg.cnpjcpf.trim()) {
    return reg.cnpjcpf.trim();
  }
  return "-";
}

function formatarResumoLimpo(
  reg: RegistroAuditoria,
  detalhes: DetalhesAuditoria
): string {
  if (reg.modulo === "config_usuarios") {
    const acao = String(reg.acao || reg.status_geral || "").trim();

    if (acao === "USUARIO_CRIADO") {
      const depois = parseObjetoJsonSeguro(detalhes.depois);
      const partes: string[] = [];
      if (depois.tipo) {
        partes.push(`Perfil: ${formatarValorCampoUsuario("tipo", depois.tipo)}`);
      }
      if (depois.ativo !== undefined && depois.ativo !== null) {
        partes.push(formatarValorCampoUsuario("ativo", depois.ativo));
      }
      return partes.length > 0 ? partes.join(" · ") : "Novo usuário";
    }

    if (acao === "USUARIO_INATIVADO") {
      return "Situação: Inativo";
    }

    if (acao === "USUARIO_REATIVADO") {
      return "Situação: Ativo";
    }

    const alteracoesObj = parseObjetoJsonSeguro(detalhes.alteracoes);
    const campos = Object.keys(alteracoesObj).filter((campo) => campo !== "ativo");

    if (campos.length === 0) {
      return "Sem alterações em campos";
    }

    const rotulos = campos.map((c) => ROTULOS_CAMPOS_USUARIO[c] || c);
    return `${campos.length} ${campos.length === 1 ? "campo" : "campos"}: ${rotulos.join(", ")}`;
  }

  const docs =
    reg.cnpjcpf_itens && reg.cnpjcpf_itens.length > 0
      ? reg.cnpjcpf_itens
      : reg.cnpjcpf && reg.cnpjcpf.trim()
      ? [reg.cnpjcpf.trim()]
      : [];
  if (docs.length > 0) {
    return docs.length > 1 ? `${docs.length} documentos consultados` : docs[0];
  }

  const carEst =
    reg.car_estadual_itens && reg.car_estadual_itens.length > 0
      ? reg.car_estadual_itens
      : reg.car_estadual && reg.car_estadual.trim()
      ? [reg.car_estadual.trim()]
      : [];
  if (carEst.length > 0) {
    return carEst.length > 1
      ? `${carEst.length} CARs estaduais`
      : `CAR Estadual ${carEst[0]}`;
  }

  const carFed =
    reg.car_federal_itens && reg.car_federal_itens.length > 0
      ? reg.car_federal_itens
      : reg.car_federal && reg.car_federal.trim()
      ? [reg.car_federal.trim()]
      : [];
  if (carFed.length > 0) {
    return carFed.length > 1
      ? `${carFed.length} CARs federais`
      : `CAR Federal ${carFed[0]}`;
  }

  return "Consulta registrada";
}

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
        subtitle="Consultando histórico de pesquisas e ações."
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
              <option value="config_usuarios">Gestão de Usuários</option>
              <option value="trabalho_escravo">Trabalho Escravo</option>
              <option value="protocolo_primi">Protocolo PRIMI</option>
              <option value="boi_na_linha">Programa Boi na Linha</option>
              <option value="analise_imovel_rural">
                Análise Ambiental de Imóvel Rural
              </option>
              <option value="gestao_car_automatico">
                Gestão CAR Automático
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

        <section className={`${styles.blocoBase} ${styles.blocoResultado}`}>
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
              <div className={styles.resultadoTopo}>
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

              <div ref={tabelaWrapRef} className={styles.tabelaWrap}>
                <table className={styles.tabela}>
                  <thead>
                    <tr>
                      <th className={styles.colData}>Data / Hora</th>
                      <th className={styles.colUsuario}>Usuário</th>
                      <th className={styles.colModulo}>Módulo</th>
                      <th className={styles.colAlvo}>Alvo / Ref.</th>
                      <th className={styles.colDetalhes}>Resumo</th>
                      <th className={styles.colStatus}>Status</th>
                      <th className={styles.colAcao}>Ver</th>
                    </tr>
                  </thead>
                  <tbody>
                    {registrosPagina.map((reg) => {
                      const detalhes = extrairDetalhesRegistro(reg);
                      const statusTexto = formatarStatusOuEvento(reg);
                      const reprovado = ehStatusAlerta(reg, statusTexto);
                      const alvoTexto = formatarAlvo(reg, detalhes);
                      const resumoTexto = formatarResumoLimpo(reg, detalhes);

                      return (
                        <tr key={reg.id}>
                          <td className={styles.colData}>
                            <span
                              className={styles.textoTruncado}
                              title={reg.timestamp || "-"}
                            >
                              {reg.timestamp || "-"}
                            </span>
                          </td>
                          <td className={styles.colUsuario}>
                            <span
                              className={styles.textoTruncado}
                              title={reg.usuario_nome}
                            >
                              {reg.usuario_nome}
                            </span>
                          </td>
                          <td className={styles.colModulo}>
                            <span
                              className={styles.textoTruncado}
                              title={reg.modulo_formatado || reg.modulo || "-"}
                            >
                              {reg.modulo_formatado || reg.modulo || "-"}
                            </span>
                          </td>
                          <td className={styles.colAlvo}>
                            <span
                              className={styles.textoTruncado}
                              title={alvoTexto}
                            >
                              {alvoTexto}
                            </span>
                          </td>
                          <td className={styles.colDetalhes}>
                            <span
                              className={styles.textoTruncado}
                              title={resumoTexto}
                            >
                              {resumoTexto}
                            </span>
                          </td>
                          <td className={styles.colStatus}>
                            <span
                              className={`${styles.statusBadge} ${
                                reprovado ? styles.statusAlerta : styles.statusOk
                              }`}
                              title={statusTexto}
                            >
                              {statusTexto}
                            </span>
                          </td>
                          <td className={styles.colAcao}>
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              iconOnly
                              onClick={() => setRegistroSelecionado(reg)}
                              title="Ver detalhes completos"
                              aria-label="Ver detalhes completos"
                            >
                              <Eye size={14} strokeWidth={1.75} />
                            </Button>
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
            Limpar filtros
          </Button>
        </div>
        <span className={styles.dicaBarra}>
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