// frontend/src/features/master_mapa/pages/MasterMapaPage.tsx
import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { useToastContext } from "../../../contexts/ToastContext";
import {
  buscarMapaModulos,
  regenerarMapaModulos,
  type ModuleMapItem,
  type ModuleMapResponse,
} from "../api";
import { GuiaModuloModal } from "../components/GuiaModuloModal";
import styles from "./MasterMapaPage.module.css";

const METADADOS_MODULOS: Record<string, { titulo: string; resumo: string }> = {
  inicio_pos_login: {
    titulo: "Início Pós-Login",
    resumo: "Hub inicial, atalhos e roteamento pós-autenticação.",
  },
  boi_na_linha: {
    titulo: "Boi na Linha",
    resumo:
      "Consulta ambiental, produtividade, distâncias, trabalho escravo e PDF.",
  },
  protocolo_primi: {
    titulo: "Protocolo Primi",
    resumo: "Conformidade do rebanho, pendências, histórico e relatório.",
  },
  analise_imovel_rural: {
    titulo: "Análise de Imóvel Rural",
    resumo: "Diagnóstico fundiário e camadas do imóvel.",
  },
  car_automatico: {
    titulo: "CAR Automático",
    resumo: "Cruzamento e validação automatizada de registros CAR.",
  },
  trabalho_escravo: {
    titulo: "Trabalho Escravo",
    resumo: "Consulta de CPF/CNPJ e ocorrências.",
  },
  master_mapa: {
    titulo: "Mapa de Módulos",
    resumo: "Inventário técnico de arquitetura (restrito ao perfil master).",
  },
  auditoria: {
    titulo: "Auditoria",
    resumo: "Trilha de eventos e logs do sistema.",
  },
  auth: {
    titulo: "Autenticação",
    resumo: "Sessão, login e controle de acesso.",
  },
  usuarios: {
    titulo: "Usuários",
    resumo: "Gestão de contas e perfis.",
  },
};

function obterMetaModulo(slug: string) {
  return (
    METADADOS_MODULOS[slug] ?? {
      titulo: slug
        .split("_")
        .map((p) => (p ? p[0].toUpperCase() + p.slice(1) : p))
        .join(" "),
      resumo: "Módulo registrado na arquitetura do frontend.",
    }
  );
}

function formatarIdade(segundos?: number): string {
  if (typeof segundos !== "number" || Number.isNaN(segundos) || segundos < 0) {
    return "";
  }
  if (segundos < 60) return `há ${segundos}s`;
  const minutos = Math.floor(segundos / 60);
  if (minutos < 60) return `há ${minutos}min`;
  const horas = Math.floor(minutos / 60);
  if (horas < 24) return `há ${horas}h`;
  return `há ${Math.floor(horas / 24)}d`;
}

function metodoClasse(metodo: string): string {
  switch (metodo.toUpperCase()) {
    case "POST":
      return styles.metodoPost;
    case "PUT":
    case "PATCH":
      return styles.metodoMutacao;
    case "DELETE":
      return styles.metodoDelete;
    default:
      return styles.metodoGet;
  }
}

export const MasterMapaPage: React.FC = () => {
  const { toastSuccess, toastError } = useToastContext();

  const [mapa, setMapa] = useState<ModuleMapResponse | null>(null);
  const [selecionado, setSelecionado] = useState<string>("");
  const [busca, setBusca] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [regenerando, setRegenerando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [guiaAberto, setGuiaAberto] = useState(false);
  const [docExpandido, setDocExpandido] = useState(false);
  const [pacoteCopiado, setPacoteCopiado] = useState(false);

  const carregar = useCallback(
    async (silencioso = false) => {
      setCarregando(true);
      setErro(null);
      try {
        const data = await buscarMapaModulos();
        setMapa(data);
        setSelecionado((atual) => {
          if (atual && data.modules.some((m) => m.slug === atual)) {
            return atual;
          }
          return data.modules[0]?.slug ?? "";
        });
      } catch (e) {
        const msg = e instanceof Error ? e.message : "Erro ao carregar mapa.";
        setErro(msg);
        if (!silencioso) toastError(msg);
      } finally {
        setCarregando(false);
      }
    },
    [toastError]
  );

  const handleRegenerar = async () => {
    if (carregando || regenerando) return;
    setRegenerando(true);
    setErro(null);
    try {
      const resp = await regenerarMapaModulos();
      const mapaAtualizado: ModuleMapResponse = {
        ...resp.mapa,
        ultimaAtualizacao: resp.ultimaAtualizacao,
        meta: resp.meta,
      };
      setMapa(mapaAtualizado);
      setSelecionado((atual) => {
        if (atual && mapaAtualizado.modules.some((m) => m.slug === atual)) {
          return atual;
        }
        return mapaAtualizado.modules[0]?.slug ?? "";
      });
      toastSuccess("Mapa de módulos regenerado com sucesso.");
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Erro ao regenerar mapa.";
      setErro(msg);
      toastError(msg);
    } finally {
      setRegenerando(false);
    }
  };

  useEffect(() => {
    void carregar(true);
  }, [carregar]);

  useEffect(() => {
    if (!pacoteCopiado) return;
    const timer = window.setTimeout(() => setPacoteCopiado(false), 1800);
    return () => window.clearTimeout(timer);
  }, [pacoteCopiado]);

  const modulosFiltrados = useMemo(() => {
    const lista = mapa?.modules ?? [];
    const termo = busca.trim().toLowerCase();
    if (!termo) return lista;
    return lista.filter((m) => {
      const info = obterMetaModulo(m.slug);
      const texto = [
        m.slug,
        info.titulo,
        info.resumo,
        m.path,
        ...m.apiEndpoints,
        ...m.pages,
        ...m.hooks,
        ...m.apis,
        ...m.backendRoutes.map(
          (r) => `${r.methods.join(",")} ${r.route} ${r.file}`
        ),
      ]
        .join(" ")
        .toLowerCase();
      return texto.includes(termo);
    });
  }, [mapa, busca]);

  const moduloAtivo: ModuleMapItem | undefined = useMemo(
    () =>
      modulosFiltrados.find((m) => m.slug === selecionado) ??
      modulosFiltrados[0],
    [modulosFiltrados, selecionado]
  );

  const arquivosBackendUnicos = useMemo(() => {
    if (!moduloAtivo) return [];
    return Array.from(new Set(moduloAtivo.backendRoutes.map((r) => r.file)));
  }, [moduloAtivo]);

  const montarPacoteModulo = useCallback(
    (m: ModuleMapItem, titulo: string, resumo: string) => {
      const front = [...m.pages, ...m.hooks, ...m.apis];
      const rotas =
        m.backendRoutes.length > 0
          ? m.backendRoutes
              .map((r) => `- [${r.methods.join(", ")}] ${r.route} (${r.file})`)
              .join("\n")
          : "- Nenhuma";
      const endpoints =
        m.apiEndpoints.length > 0
          ? m.apiEndpoints.map((e) => `- ${e}`).join("\n")
          : "- Nenhum";
      const docSlug = m.slug.replace(/_/g, "-");

      return [
        `Módulo: ${titulo} (${m.slug})`,
        `Resumo: ${resumo}`,
        `Caminho esperado do doc: docs/privado/modules/${docSlug}/MODULE.md`,
        `Path Front: ${m.path}`,
        `Arquivos Front:\n${
          front.length > 0 ? front.map((f) => `- ${f}`).join("\n") : "- Nenhum"
        }`,
        `Endpoints:\n${endpoints}`,
        `Rotas Backend:\n${rotas}`,
        m.doc.exists && m.doc.content
          ? `MODULE.md atual (${m.doc.path}):\n${m.doc.content}`
          : "MODULE.md atual: ausente",
      ].join("\n\n");
    },
    []
  );

  const copiarPacote = useCallback(async () => {
    if (!moduloAtivo) return;
    const info = obterMetaModulo(moduloAtivo.slug);
    const payload = montarPacoteModulo(moduloAtivo, info.titulo, info.resumo);
    try {
      await navigator.clipboard.writeText(payload);
      setPacoteCopiado(true);
      toastSuccess("Pacote IA do módulo copiado.");
    } catch {
      toastError("Não foi possível copiar o pacote do módulo.");
    }
  }, [moduloAtivo, montarPacoteModulo, toastSuccess, toastError]);

  const meta = mapa?.meta;
  const ultimaAtualizacaoIso =
    meta?.ultimaAtualizacao || mapa?.ultimaAtualizacao || mapa?.generatedAt;
  const ultimaAtualizacaoFmt = ultimaAtualizacaoIso
    ? new Date(ultimaAtualizacaoIso).toLocaleString("pt-BR")
    : "—";
  const idadeFmt = formatarIdade(meta?.idadeSegundos);
  const podeRegenerar = Boolean(meta?.podeRegenerar);
  const desatualizado = Boolean(meta?.desatualizado);
  const ocupado = carregando || regenerando;
  const metaAtivo = moduloAtivo ? obterMetaModulo(moduloAtivo.slug) : null;

  const gruposFront = moduloAtivo
    ? [
        { rotulo: "Páginas", itens: moduloAtivo.pages },
        { rotulo: "Hooks", itens: moduloAtivo.hooks },
        { rotulo: "APIs", itens: moduloAtivo.apis },
      ].filter((g) => g.itens.length > 0)
    : [];

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={ocupado}
        title={
          regenerando
            ? "Regenerando mapa de módulos..."
            : "Atualizando mapa de módulos..."
        }
        subtitle={
          regenerando
            ? "Varrendo features, rotas backend e arquivos MODULE.md para atualizar o manifesto."
            : "Sincronizando inventário e metadados de atualização."
        }
      />

      <GuiaModuloModal
        isOpen={guiaAberto && Boolean(moduloAtivo && metaAtivo)}
        modulo={moduloAtivo ?? null}
        tituloModulo={metaAtivo?.titulo ?? ""}
        resumoModulo={metaAtivo?.resumo ?? ""}
        podeRegenerar={podeRegenerar}
        onClose={() => setGuiaAberto(false)}
      />

      <div className={styles.conteudoPrincipal}>
        <section className={`${styles.blocoBase} ${styles.cabecalhoMapa}`}>
          <div className={styles.cabecalhoTopo}>
            <div className={styles.subtituloMetricas}>
              <span>
                <strong>{mapa?.totalModules ?? 0}</strong> módulos
              </span>
              <span aria-hidden="true">•</span>
              <span>
                <strong>{mapa?.totalBackendRoutes ?? 0}</strong> rotas backend
              </span>
              <span aria-hidden="true">•</span>
              <span>
                Última atualização: <strong>{ultimaAtualizacaoFmt}</strong>
                {idadeFmt ? ` (${idadeFmt})` : ""}
              </span>
            </div>

            {meta && (
              <div className={styles.metaBadges}>
                <span
                  className={
                    desatualizado ? styles.badgeStale : styles.badgeFresh
                  }
                >
                  <span className={styles.dot} aria-hidden="true" />
                  {desatualizado ? "Desatualizado" : "Sincronizado"}
                </span>
                {meta.sha256 && (
                  <span className={styles.badgeHash} title={meta.sha256}>
                    #{meta.sha256.slice(0, 8)}
                  </span>
                )}
              </div>
            )}
          </div>

          <Input
            id="master-mapa-busca"
            name="master_mapa_busca"
            label="Filtrar módulo, endpoint ou arquivo"
            size="sm"
            value={busca}
            placeholder="Ex.: início, protocolo, /api/, useBoiNaLinha..."
            disabled={ocupado}
            onChange={(e) => setBusca(e.target.value)}
            onClear={busca ? () => setBusca("") : undefined}
          />
        </section>

        {erro && !mapa ? (
          <section
            className={`${styles.blocoBase} ${styles.estadoGuia} ${styles.estadoErro}`}
          >
            <strong>Falha ao carregar o mapa</strong>
            <span>{erro}</span>
          </section>
        ) : modulosFiltrados.length === 0 ? (
          <section className={`${styles.blocoBase} ${styles.estadoGuia}`}>
            <strong>Nenhum módulo encontrado</strong>
            <span>
              {busca
                ? `Nenhum resultado para "${busca}".`
                : "Manifesto vazio ou sem módulos indexados."}
            </span>
          </section>
        ) : (
          <div className={styles.gradeMapa}>
            <aside className={styles.listaModulos} aria-label="Lista de módulos">
              {modulosFiltrados.map((m) => {
                const ativo = moduloAtivo?.slug === m.slug;
                const info = obterMetaModulo(m.slug);
                return (
                  <button
                    key={m.slug}
                    type="button"
                    onClick={() => {
                      setSelecionado(m.slug);
                      setDocExpandido(false);
                      setPacoteCopiado(false);
                    }}
                    className={`${styles.itemModulo} ${
                      ativo ? styles.itemModuloAtivo : ""
                    }`}
                  >
                    <div className={styles.itemModuloTopo}>
                      <div className={styles.identidadeModulo}>
                        <span className={styles.tituloModulo}>
                          {info.titulo}
                        </span>
                        <span className={styles.slugModulo}>{m.slug}</span>
                      </div>
                      <span
                        className={
                          m.doc.exists ? styles.tagDocOk : styles.tagDocFaltando
                        }
                      >
                        {m.doc.exists ? "DOC OK" : "SEM DOC"}
                      </span>
                    </div>
                    <span className={styles.itemModuloMeta}>
                      {m.backendRoutes.length} rota(s) • {m.apiEndpoints.length}{" "}
                      endpoint(s)
                    </span>
                  </button>
                );
              })}
            </aside>

            <section
              className={styles.painelDetalhes}
              aria-label="Detalhes do módulo selecionado"
            >
              {!moduloAtivo || !metaAtivo ? (
                <div className={styles.estadoGuia}>
                  <strong>Selecione um módulo</strong>
                  <span>Escolha um item à esquerda para inspecionar.</span>
                </div>
              ) : (
                <>
                  <header className={styles.detalheHeader}>
                    <div className={styles.detalheIdentidade}>
                      <div className={styles.detalheTituloLinha}>
                        <h3 className={styles.detalheTitulo}>
                          {metaAtivo.titulo}
                        </h3>
                        <span
                          className={
                            moduloAtivo.doc.exists
                              ? styles.tagDocOk
                              : styles.tagDocFaltando
                          }
                        >
                          {moduloAtivo.doc.exists ? "DOC OK" : "SEM DOC"}
                        </span>
                        <button
                          type="button"
                          className={styles.botaoGuia}
                          aria-label="Abrir guia deste módulo"
                          title="Guia rápido do módulo"
                          onClick={() => setGuiaAberto(true)}
                        >
                          ?
                        </button>
                      </div>
                      <p className={styles.detalheResumo}>{metaAtivo.resumo}</p>
                    </div>

                    <button
                      type="button"
                      className={styles.botaoCopiarPacote}
                      onClick={() => void copiarPacote()}
                    >
                      {pacoteCopiado ? "Pacote copiado" : "Copiar pacote IA"}
                    </button>
                  </header>

                  <div className={styles.corpoDetalhes}>
                    <div className={styles.faixaResumo}>
                      <div className={styles.metricaItem}>
                        <strong>
                          {moduloAtivo.pages.length +
                            moduloAtivo.hooks.length +
                            moduloAtivo.apis.length}
                        </strong>
                        <span>arquivos front</span>
                      </div>
                      <div className={styles.metricaItem}>
                        <strong>{moduloAtivo.apiEndpoints.length}</strong>
                        <span>endpoints</span>
                      </div>
                      <div className={styles.metricaItem}>
                        <strong>{moduloAtivo.backendRoutes.length}</strong>
                        <span>rotas back</span>
                      </div>
                      <div className={styles.metricaItem}>
                        <strong>{arquivosBackendUnicos.length}</strong>
                        <span>arquivos back</span>
                      </div>
                    </div>

                    <div className={styles.gradeSecoes}>
                      <section className={styles.secaoBloco}>
                        <div className={styles.secaoTopo}>
                          <h4 className={styles.secaoTitulo}>Frontend</h4>
                          <span className={styles.secaoCount}>
                            {moduloAtivo.pages.length +
                              moduloAtivo.hooks.length +
                              moduloAtivo.apis.length}
                          </span>
                        </div>

                        {gruposFront.length === 0 ? (
                          <span className={styles.vazioInline}>
                            Nenhum arquivo detectado.
                          </span>
                        ) : (
                          <div className={styles.gruposArquivos}>
                            {gruposFront.map((grupo) => (
                              <div
                                key={grupo.rotulo}
                                className={styles.grupoArquivo}
                              >
                                <span className={styles.grupoRotulo}>
                                  {grupo.rotulo}
                                </span>
                                <ul className={styles.listaLimpa}>
                                  {grupo.itens.map((f) => (
                                    <li key={f} className={styles.linhaArquivo}>
                                      <code>{f}</code>
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            ))}
                          </div>
                        )}
                      </section>

                      <section className={styles.secaoBloco}>
                        <div className={styles.secaoTopo}>
                          <h4 className={styles.secaoTitulo}>
                            Endpoints &amp; Backend
                          </h4>
                          <span className={styles.secaoCount}>
                            {moduloAtivo.backendRoutes.length}
                          </span>
                        </div>

                        {moduloAtivo.apiEndpoints.length > 0 && (
                          <div className={styles.listaEndpoints}>
                            {moduloAtivo.apiEndpoints.map((ep) => (
                              <code key={ep} className={styles.pillEndpoint}>
                                {ep}
                              </code>
                            ))}
                          </div>
                        )}

                        {moduloAtivo.backendRoutes.length === 0 ? (
                          <span className={styles.vazioInline}>
                            Nenhuma rota backend vinculada.
                          </span>
                        ) : (
                          <div className={styles.listaRotas}>
                            {moduloAtivo.backendRoutes.map((r) => (
                              <div
                                key={`${r.file}:${r.route}`}
                                className={styles.linhaRota}
                              >
                                <div className={styles.rotaEsquerda}>
                                  {r.methods.map((m) => (
                                    <span
                                      key={m}
                                      className={`${styles.badgeMetodo} ${metodoClasse(
                                        m
                                      )}`}
                                    >
                                      {m}
                                    </span>
                                  ))}
                                  <code className={styles.rotaPath}>
                                    {r.route}
                                  </code>
                                </div>
                                <span className={styles.rotaArquivo}>
                                  {r.file}
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </section>
                    </div>

                    {moduloAtivo.doc.exists && (
                      <section className={styles.secaoBloco}>
                        <div className={styles.secaoTopo}>
                          <h4 className={styles.secaoTitulo}>
                            Documentação • <code>{moduloAtivo.doc.path}</code>
                          </h4>
                          <button
                            type="button"
                            className={styles.botaoToggleDoc}
                            onClick={() => setDocExpandido((v) => !v)}
                          >
                            {docExpandido ? "Recolher" : "Ver MODULE.md"}
                          </button>
                        </div>

                        {docExpandido && (
                          <pre className={styles.docPreview}>
                            {moduloAtivo.doc.content}
                          </pre>
                        )}
                      </section>
                    )}
                  </div>
                </>
              )}
            </section>
          </div>
        )}
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            isLoading={carregando}
            loadingText="Atualizando..."
            disabled={ocupado}
            onClick={() => void carregar(false)}
          >
            Atualizar
          </Button>

          {podeRegenerar && (
            <Button
              type="button"
              variant="primary"
              size="sm"
              isLoading={regenerando}
              loadingText="Regenerando..."
              disabled={ocupado}
              onClick={() => void handleRegenerar()}
            >
              Regenerar mapa
            </Button>
          )}
        </div>

        <span className={styles.dicaBarra}>
          <span className={styles.iconeInfo} aria-hidden="true">
            i
          </span>
          {podeRegenerar
            ? "Leitura do manifesto + regeneração habilitada neste ambiente"
            : "Modo leitura: regeneração bloqueada neste ambiente"}
        </span>
      </footer>
    </div>
  );
};