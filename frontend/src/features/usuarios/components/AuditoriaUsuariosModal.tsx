// frontend/src/features/usuarios/components/AuditoriaUsuariosModal.tsx
import React, { useCallback, useEffect, useState } from "react";
import { ArrowRight, ChevronDown, ChevronUp, RefreshCw, X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import { useToastContext } from "../../../contexts/ToastContext";
import { buscarAuditoriaGeral } from "../../auditoria/api";
import type { RegistroAuditoria } from "../../auditoria/types";
import type { Usuario } from "../types";
import styles from "./AuditoriaUsuariosModal.module.css";

interface AuditoriaUsuariosModalProps {
  isOpen: boolean;
  usuarioAlvo?: Usuario | null;
  onFechar: () => void;
}

type AlteracaoCampo = {
  antes?: unknown;
  depois?: unknown;
};

type DetalhesUsuarioAudit = Record<string, unknown> & {
  alvo_id?: number | string;
  alvo_login?: string;
  alvo_nome?: string;
  antes?: Record<string, unknown>;
  depois?: Record<string, unknown>;
  alteracoes?: Record<string, AlteracaoCampo>;
};

const ROTULOS_CAMPOS: Record<string, string> = {
  name: "Nome",
  email: "E-mail",
  telefone: "Telefone",
  endereco: "Endereço",
  tipo: "Perfil",
  acesso_car_automatico: "CAR Auto",
  ativo: "Situação",
  password: "Senha",
};

const ROTULOS_EVENTO: Record<string, string> = {
  USUARIO_CRIADO: "Usuário criado",
  USUARIO_EDITADO: "Usuário editado",
  USUARIO_INATIVADO: "Usuário inativado",
  USUARIO_REATIVADO: "Usuário reativado",
};

const CLASSE_TOM: Record<string, string> = {
  USUARIO_CRIADO: "tomCriado",
  USUARIO_REATIVADO: "tomReativado",
  USUARIO_INATIVADO: "tomInativado",
};

const CAMPOS_RESUMO_CRIACAO = ["tipo", "email", "telefone", "acesso_car_automatico"];

function extrairDetalhes(reg: RegistroAuditoria): DetalhesUsuarioAudit {
  const direto = (reg as unknown as { detalhes?: unknown }).detalhes;
  if (direto && typeof direto === "object" && !Array.isArray(direto)) {
    return direto as DetalhesUsuarioAudit;
  }

  const rawJson = (reg as unknown as { detalhes_json?: unknown }).detalhes_json;
  if (typeof rawJson === "string" && rawJson.trim()) {
    try {
      const parsed = JSON.parse(rawJson);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as DetalhesUsuarioAudit;
      }
    } catch {
      return {};
    }
  }

  return {};
}

function formatarValorCampo(campo: string, valor: unknown): string {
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

function formatarUsuarioAlvo(
  reg: RegistroAuditoria,
  detalhes: DetalhesUsuarioAudit
): string {
  const login = String(detalhes.alvo_login || "").trim();
  const nome = String(detalhes.alvo_nome || "").trim();
  if (login && nome) return `${nome} (${login})`;
  if (login || nome) return login || nome;

  const legado = (reg as unknown as { fazenda_destino?: string }).fazenda_destino;
  return legado && legado.trim() ? legado.trim() : "-";
}

function obterResumoCriacao(
  detalhes: DetalhesUsuarioAudit
): Array<{ campo: string; rotulo: string; valor: string }> {
  const d = detalhes.depois;
  if (!d || typeof d !== "object") return [];

  return CAMPOS_RESUMO_CRIACAO.map((campo) => ({
    campo,
    rotulo: ROTULOS_CAMPOS[campo] || campo,
    valor: formatarValorCampo(campo, d[campo]),
  }));
}

function obterAlteracoesLista(
  evento: string,
  detalhes: DetalhesUsuarioAudit
): Array<{ campo: string; rotulo: string; antes: string; depois: string }> {
  if (evento === "USUARIO_CRIADO") return [];

  const alteracoes = detalhes.alteracoes;
  if (!alteracoes || typeof alteracoes !== "object") return [];

  return Object.entries(alteracoes)
    .filter(([campo]) => {
      if (
        (evento === "USUARIO_INATIVADO" || evento === "USUARIO_REATIVADO") &&
        campo === "ativo"
      ) {
        return false;
      }
      return true;
    })
    .map(([campo, diff]) => ({
      campo,
      rotulo: ROTULOS_CAMPOS[campo] || campo,
      antes: formatarValorCampo(campo, diff?.antes),
      depois: formatarValorCampo(campo, diff?.depois),
    }));
}

function correspondeAoUsuarioAlvo(reg: RegistroAuditoria, alvo: Usuario): boolean {
  const detalhes = extrairDetalhes(reg);
  const alvoIdDetalhes = detalhes.alvo_id;
  if (
    alvoIdDetalhes !== undefined &&
    alvoIdDetalhes !== null &&
    String(alvoIdDetalhes) === String(alvo.id)
  ) {
    return true;
  }

  const loginDetalhes = String(detalhes.alvo_login || "").trim().toLowerCase();
  if (loginDetalhes && loginDetalhes === alvo.login_id.trim().toLowerCase()) {
    return true;
  }

  const nomeDetalhes = String(detalhes.alvo_nome || "").trim().toLowerCase();
  if (nomeDetalhes && nomeDetalhes === alvo.name.trim().toLowerCase()) {
    return true;
  }

  const legado = String(
    (reg as unknown as { fazenda_destino?: string }).fazenda_destino || ""
  ).toLowerCase();
  if (
    legado &&
    (legado.includes(alvo.login_id.toLowerCase()) ||
      legado.includes(alvo.name.toLowerCase()))
  ) {
    return true;
  }

  return false;
}

export const AuditoriaUsuariosModal: React.FC<AuditoriaUsuariosModalProps> = ({
  isOpen,
  usuarioAlvo = null,
  onFechar,
}) => {
  const { toastError } = useToastContext();
  const [registros, setRegistros] = useState<RegistroAuditoria[]>([]);
  const [expandidos, setExpandidos] = useState<Record<string, boolean>>({});
  const [carregando, setCarregando] = useState<boolean>(false);
  const [erro, setErro] = useState<string | null>(null);

  const carregarAuditorias = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const dados = await buscarAuditoriaGeral(
        {
          modulo: "config_usuarios",
          userId: "todos",
          busca: usuarioAlvo ? usuarioAlvo.login_id : "",
        },
        usuarioAlvo ? 100 : 25
      );
      const lista = Array.isArray(dados.registros) ? dados.registros : [];
      const filtrados = usuarioAlvo
        ? lista.filter((r) => correspondeAoUsuarioAlvo(r, usuarioAlvo))
        : lista;
      setRegistros(filtrados);
      setExpandidos({});
    } catch {
      const msg = "Não foi possível carregar as auditorias de usuários.";
      setErro(msg);
      setRegistros([]);
      toastError(msg);
    } finally {
      setCarregando(false);
    }
  }, [toastError, usuarioAlvo]);

  useEffect(() => {
    if (!isOpen) return;
    void carregarAuditorias();
  }, [isOpen, carregarAuditorias]);

  const alternarRegistro = (chave: string) => {
    setExpandidos((prev) => ({ ...prev, [chave]: !prev[chave] }));
  };

  const tituloModal = usuarioAlvo
    ? `Auditoria · ${usuarioAlvo.name} (${usuarioAlvo.login_id})`
    : "Últimas auditorias · Gestão de usuários";

  return (
    <Modal
      isOpen={isOpen}
      onClose={onFechar}
      size="xl"
      title={tituloModal}
      subtitle={
        usuarioAlvo
          ? "Histórico de alterações deste usuário."
          : "Eventos mais recentes de criação, edição, inativação e reativação."
      }
      footer={
        <>
          <Button
            type="button"
            variant="primary"
            size="sm"
            onClick={onFechar}
            disabled={carregando}
          >
            <X size={14} strokeWidth={1.75} />
            Fechar
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => void carregarAuditorias()}
            disabled={carregando}
          >
            <RefreshCw size={14} strokeWidth={1.75} />
            Atualizar
          </Button>
        </>
      }
    >
      <div className={styles.conteudoModal}>
        {carregando ? (
          <div
            className={styles.listaEventos}
            aria-busy="true"
            aria-label="Carregando auditorias"
          >
            <div className={styles.skeleton} />
            <div className={styles.skeleton} />
            <div className={styles.skeleton} />
            <div className={styles.skeleton} />
          </div>
        ) : erro ? (
          <div className={styles.estadoVazio}>
            <strong className={styles.tituloEstado}>Falha ao consultar</strong>
            <p className={styles.textoEstado}>{erro}</p>
          </div>
        ) : registros.length === 0 ? (
          <div className={styles.estadoVazio}>
            <strong className={styles.tituloEstado}>
              Nenhum registro de auditoria encontrado
            </strong>
            <p className={styles.textoEstado}>
              {usuarioAlvo
                ? "Este usuário ainda não possui eventos registrados neste módulo."
                : "Ainda não há eventos registrados na gestão de usuários."}
            </p>
          </div>
        ) : (
          <div className={styles.listaEventos}>
            {registros.map((reg, index) => {
              const detalhes = extrairDetalhes(reg);
              const eventoRaw =
                (reg as unknown as { acao?: string }).acao ||
                reg.status_geral ||
                "EVENTO";
              const eventoLabel = ROTULOS_EVENTO[eventoRaw] || eventoRaw;
              const alvoTexto = formatarUsuarioAlvo(reg, detalhes);
              const resumoCriacao =
                eventoRaw === "USUARIO_CRIADO" ? obterResumoCriacao(detalhes) : [];
              const alteracoes = obterAlteracoesLista(eventoRaw, detalhes);
              const temDetalheExpansivel =
                resumoCriacao.length > 0 || alteracoes.length > 0;

              const chave = String(reg.id ?? `${eventoRaw}-${reg.timestamp}-${index}`);
              const aberto = temDetalheExpansivel && Boolean(expandidos[chave]);
              const classeTom = styles[CLASSE_TOM[eventoRaw] ?? "tomEditado"];

              return (
                <article key={chave} className={`${styles.cardEvento} ${classeTom}`}>
                  <button
                    type="button"
                    className={styles.cardResumoBtn}
                    onClick={() => {
                      if (temDetalheExpansivel) alternarRegistro(chave);
                    }}
                    disabled={!temDetalheExpansivel}
                    aria-expanded={temDetalheExpansivel ? aberto : undefined}
                  >
                    <div className={styles.cardPrincipal}>
                      <div className={styles.linhaTitulo}>
                        <span className={styles.badgeEvento}>{eventoLabel}</span>
                        {!usuarioAlvo && <strong>{alvoTexto}</strong>}
                      </div>
                      <div className={styles.linhaMeta}>
                        <span>
                          Por <strong>{reg.usuario_nome || "-"}</strong>
                        </span>
                        {alteracoes.length > 0 && (
                          <>
                            <span className={styles.separador} aria-hidden="true" />
                            <span>
                              {alteracoes.length}{" "}
                              {alteracoes.length === 1
                                ? "campo alterado"
                                : "campos alterados"}
                            </span>
                          </>
                        )}
                      </div>
                    </div>

                    <div className={styles.cardDireita}>
                      <span className={styles.dataHora}>{reg.timestamp || "-"}</span>
                      {temDetalheExpansivel && (
                        <span className={styles.dicaToggle} aria-hidden="true">
                          <span>{aberto ? "Ocultar" : "Ver detalhes"}</span>
                          {aberto ? (
                            <ChevronUp size={16} strokeWidth={1.75} />
                          ) : (
                            <ChevronDown size={16} strokeWidth={1.75} />
                          )}
                        </span>
                      )}
                    </div>
                  </button>

                  {aberto && resumoCriacao.length > 0 && (
                    <div className={styles.resumoGrid}>
                      {resumoCriacao.map((item) => (
                        <div key={item.campo} className={styles.resumoItem}>
                          <span className={styles.resumoRotulo}>{item.rotulo}:</span>
                          <span className={styles.resumoValor}>{item.valor}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {aberto && alteracoes.length > 0 && (
                    <div className={styles.diffContainer}>
                      {alteracoes.map((item) => (
                        <div key={item.campo} className={styles.diffLinha}>
                          <span className={styles.diffCampo}>{item.rotulo}</span>
                          <div className={styles.diffColunas}>
                            <div className={styles.boxAntes}>
                              <span className={styles.tagMini}>Antes</span>
                              <span className={styles.valorTexto}>{item.antes}</span>
                            </div>
                            <ArrowRight
                              size={14}
                              strokeWidth={1.75}
                              className={styles.setaDiff}
                            />
                            <div className={styles.boxDepois}>
                              <span className={styles.tagMini}>Depois</span>
                              <span className={styles.valorTexto}>{item.depois}</span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </div>
    </Modal>
  );
};