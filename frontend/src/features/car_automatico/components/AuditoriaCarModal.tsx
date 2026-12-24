// frontend/src/features/car_automatico/components/AuditoriaCarModal.tsx
import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  RefreshCw,
  X,
} from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import { useToastContext } from "../../../contexts/ToastContext";
import { buscarAuditoriaGeral } from "../../auditoria/api";
import type { RegistroAuditoria } from "../../auditoria/types";
import type { CarAutomaticoItem } from "../types";
import styles from "./AuditoriaCarModal.module.css";

interface AuditoriaCarModalProps {
  isOpen: boolean;
  carAlvo?: CarAutomaticoItem | null;
  podeAuditoriaGeral?: boolean;
  onAbrirAuditoriaGeral?: () => void;
  onFechar: () => void;
}

type AlteracaoCampo = {
  antes?: unknown;
  depois?: unknown;
};

type DetalhesCarAudit = Record<string, unknown> & {
  car_id?: number | string;
  car_estadual?: string;
  car_federal?: string;
  nome_proprietario?: string;
  email_destino?: string;
  quantidade?: number | string;
  importados?: number | string;
  ignorados_duplicados?: number | string;
  ignorados_invalidos?: number | string;
  depois?: Record<string, unknown>;
  alteracoes?: Record<string, AlteracaoCampo>;
};

const ROTULOS_CAMPOS: Record<string, string> = {
  car_estadual: "CAR Estadual",
  car_federal: "CAR Federal",
  nome_proprietario: "Proprietário",
  email_destino: "E-mail destino",
  consultar_tela_3: "Boi na Linha",
  consultar_primi: "Protocolo PRIMI",
  consultar_monitoramento: "Monitoramento",
  ativo: "Situação",
  email_padrao: "E-mail padrão",
  frequencia_envio: "Frequência",
  enviar_auto: "Envio automático",
  quantidade: "Quantidade",
  importados: "Importados",
  ignorados_duplicados: "Duplicados",
  ignorados_invalidos: "Inválidos",
};

const ROTULOS_EVENTO: Record<string, string> = {
  CAR_CRIADO: "CAR cadastrado",
  CAR_EDITADO: "CAR editado",
  CAR_EXCLUIDO: "CAR excluído",
  CAR_ATIVADO: "CAR ativado",
  CAR_INATIVADO: "CAR inativado",
  CAR_LOTE_ATIVADO: "Lote ativado",
  CAR_LOTE_INATIVADO: "Lote inativado",
  CAR_LOTE_EXCLUIDO: "Lote excluído",
  CAR_IMPORTADO_LOTE: "Planilha importada",
  CAR_CONFIG_SALVA: "Configurações salvas",
  CAR_ENVIO_MANUAL: "Envio manual",
  CAR_ENVIO_LOTE: "Envio em lote",
};

const CAMPOS_RESUMO_EVENTO = [
  "email_destino",
  "nome_proprietario",
  "quantidade",
  "importados",
  "ignorados_duplicados",
  "ignorados_invalidos",
];

function extrairDetalhes(reg: RegistroAuditoria): DetalhesCarAudit {
  const direto = (reg as unknown as { detalhes?: unknown }).detalhes;
  if (direto && typeof direto === "object" && !Array.isArray(direto)) {
    return direto as DetalhesCarAudit;
  }

  const rawJson = (reg as unknown as { detalhes_json?: unknown }).detalhes_json;
  if (typeof rawJson === "string" && rawJson.trim()) {
    try {
      const parsed = JSON.parse(rawJson);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as DetalhesCarAudit;
      }
    } catch {
      return {};
    }
  }

  return {};
}

function formatarValorCampo(campo: string, valor: unknown): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (
    campo === "ativo" ||
    campo === "enviar_auto" ||
    campo === "consultar_tela_3" ||
    campo === "consultar_primi" ||
    campo === "consultar_monitoramento"
  ) {
    return valor === true || valor === 1 || valor === "1" ? "Sim / Ativo" : "Não / Inativo";
  }
  if (typeof valor === "boolean") {
    return valor ? "Sim" : "Não";
  }
  return String(valor);
}

function formatarCarAlvo(
  reg: RegistroAuditoria,
  detalhes: DetalhesCarAudit
): string {
  const regEst = String(
    (reg as unknown as { car_estadual?: string }).car_estadual || ""
  ).trim();
  const detEst = String(detalhes.car_estadual || "").trim();
  const est = regEst || detEst;

  const regFed = String(
    (reg as unknown as { car_federal?: string }).car_federal || ""
  ).trim();
  const detFed = String(detalhes.car_federal || "").trim();
  const fed = regFed || detFed;

  if (est && fed) return `${est} · ${fed}`;
  if (est || fed) return est || fed;

  const qtd = detalhes.quantidade;
  if (qtd !== undefined && qtd !== null && String(qtd).trim() !== "") {
    return `${qtd} registro(s)`;
  }
  return "Módulo / Configurações";
}

function obterResumoDetalhes(
  detalhes: DetalhesCarAudit
): Array<{ campo: string; rotulo: string; valor: string }> {
  const fonte: Record<string, unknown> =
    detalhes.depois && typeof detalhes.depois === "object"
      ? detalhes.depois
      : detalhes;

  const itens: Array<{ campo: string; rotulo: string; valor: string }> = [];
  for (const campo of CAMPOS_RESUMO_EVENTO) {
    const val = fonte[campo] ?? detalhes[campo];
    if (val !== undefined && val !== null && String(val).trim() !== "") {
      itens.push({
        campo,
        rotulo: ROTULOS_CAMPOS[campo] || campo,
        valor: formatarValorCampo(campo, val),
      });
    }
  }
  return itens;
}

function obterAlteracoesLista(
  detalhes: DetalhesCarAudit
): Array<{ campo: string; rotulo: string; antes: string; depois: string }> {
  const alteracoes = detalhes.alteracoes;
  if (!alteracoes || typeof alteracoes !== "object") return [];

  return Object.entries(alteracoes).map(([campo, diff]) => ({
    campo,
    rotulo: ROTULOS_CAMPOS[campo] || campo,
    antes: formatarValorCampo(campo, diff?.antes),
    depois: formatarValorCampo(campo, diff?.depois),
  }));
}

function correspondeAoCarAlvo(
  reg: RegistroAuditoria,
  alvo: CarAutomaticoItem
): boolean {
  const detalhes = extrairDetalhes(reg);
  const idDet = detalhes.car_id;
  if (idDet !== undefined && idDet !== null && String(idDet) === String(alvo.id)) {
    return true;
  }

  const alvoEst = alvo.car_estadual.trim().toLowerCase();
  const alvoFed = (alvo.car_federal || "").trim().toLowerCase();

  const regEst = String(
    (reg as unknown as { car_estadual?: string }).car_estadual ||
      detalhes.car_estadual ||
      ""
  )
    .trim()
    .toLowerCase();
  const regFed = String(
    (reg as unknown as { car_federal?: string }).car_federal ||
      detalhes.car_federal ||
      ""
  )
    .trim()
    .toLowerCase();

  if (alvoEst && regEst && regEst === alvoEst) return true;
  if (alvoFed && regFed && regFed === alvoFed) return true;

  return false;
}

export const AuditoriaCarModal: React.FC<AuditoriaCarModalProps> = ({
  isOpen,
  carAlvo = null,
  podeAuditoriaGeral = false,
  onAbrirAuditoriaGeral,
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
          modulo: "car_automatico",
          userId: "todos",
          busca: carAlvo ? carAlvo.car_estadual : "",
        },
        carAlvo ? 50 : 5
      );
      const lista = Array.isArray(dados.registros) ? dados.registros : [];
      const filtrados = carAlvo
        ? lista.filter((r) => correspondeAoCarAlvo(r, carAlvo))
        : lista.slice(0, 5);
      setRegistros(filtrados);
      setExpandidos({});
    } catch {
      const msg = "Não foi possível carregar as auditorias do CAR Automático.";
      setErro(msg);
      setRegistros([]);
      toastError(msg);
    } finally {
      setCarregando(false);
    }
  }, [toastError, carAlvo]);

  useEffect(() => {
    if (!isOpen) return;
    void carregarAuditorias();
  }, [isOpen, carregarAuditorias]);

  const alternarRegistro = (chave: string) => {
    setExpandidos((prev) => ({
      ...prev,
      [chave]: !prev[chave],
    }));
  };

  const tituloModal = carAlvo
    ? `Auditoria · ${carAlvo.car_estadual}`
    : "Últimas 5 auditorias · CAR Automático";

  return (
    <Modal
      isOpen={isOpen}
      onClose={onFechar}
      size="xl"
      title={tituloModal}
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
          {podeAuditoriaGeral && onAbrirAuditoriaGeral && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => {
                onFechar();
                onAbrirAuditoriaGeral();
              }}
              disabled={carregando}
            >
              <ExternalLink size={14} strokeWidth={1.75} />
              Auditoria geral
            </Button>
          )}
        </>
      }
    >
      <div className={styles.conteudoModal}>
        {carregando ? (
          <div className={styles.estadoVazio}>
            Carregando registros de auditoria...
          </div>
        ) : erro ? (
          <div className={styles.estadoVazio}>
            <strong>Falha ao consultar</strong>
            <span>{erro}</span>
          </div>
        ) : registros.length === 0 ? (
          <div className={styles.estadoVazio}>
            <strong>Nenhum registro de auditoria encontrado</strong>
            <span>
              {carAlvo
                ? "Este CAR ainda não possui eventos registrados."
                : "Ainda não há eventos registrados no CAR Automático."}
            </span>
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
              const alvoTexto = formatarCarAlvo(reg, detalhes);
              const resumoItens = obterResumoDetalhes(detalhes);
              const alteracoes = obterAlteracoesLista(detalhes);
              const temDetalheExpansivel =
                resumoItens.length > 0 || alteracoes.length > 0;

              const chave = String(
                reg.id ?? `${eventoRaw}-${reg.timestamp}-${index}`
              );
              const aberto =
                temDetalheExpansivel && Boolean(expandidos[chave]);

              const badgeVariantClass =
                eventoRaw.includes("EXCLUIDO") || eventoRaw.includes("INATIVADO")
                  ? styles.badgeInativado
                  : eventoRaw.includes("CRIADO") ||
                      eventoRaw.includes("IMPORTADO") ||
                      eventoRaw.includes("ENVIO")
                    ? styles.badgeCriado
                    : eventoRaw.includes("ATIVADO")
                      ? styles.badgeReativado
                      : styles.badgeEditado;

              return (
                <article key={chave} className={styles.cardEvento}>
                  <button
                    type="button"
                    className={styles.cardResumoBtn}
                    onClick={() => {
                      if (temDetalheExpansivel) alternarRegistro(chave);
                    }}
                    disabled={!temDetalheExpansivel}
                    aria-expanded={temDetalheExpansivel ? aberto : undefined}
                  >
                    <div className={styles.cardMetaPrincipal}>
                      <span
                        className={`${styles.badgeEvento} ${badgeVariantClass}`}
                      >
                        {eventoLabel}
                      </span>
                      <span className={styles.alvoDestaque}>
                        Alvo: <strong>{alvoTexto}</strong>
                      </span>
                      <span className={styles.executorInline}>
                        · Por: <strong>{reg.usuario_nome || "-"}</strong>
                      </span>
                      {alteracoes.length > 0 && (
                        <span className={styles.contadorDiff}>
                          {alteracoes.length}{" "}
                          {alteracoes.length === 1 ? "campo" : "campos"}
                        </span>
                      )}
                    </div>

                    <div className={styles.cardDireita}>
                      <span className={styles.dataHora}>
                        {reg.timestamp || "-"}
                      </span>
                      {temDetalheExpansivel && (
                        <span className={styles.iconeToggle} aria-hidden="true">
                          {aberto ? (
                            <ChevronUp size={16} strokeWidth={1.75} />
                          ) : (
                            <ChevronDown size={16} strokeWidth={1.75} />
                          )}
                        </span>
                      )}
                    </div>
                  </button>

                  {aberto && resumoItens.length > 0 && (
                    <div className={styles.resumoGrid}>
                      {resumoItens.map((item) => (
                        <div key={item.campo} className={styles.resumoItem}>
                          <span className={styles.resumoRotulo}>
                            {item.rotulo}:
                          </span>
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
                              <span className={styles.valorTexto}>
                                {item.antes}
                              </span>
                            </div>
                            <ArrowRight
                              size={14}
                              strokeWidth={1.75}
                              className={styles.setaDiff}
                            />
                            <div className={styles.boxDepois}>
                              <span className={styles.tagMini}>Depois</span>
                              <span className={styles.valorTexto}>
                                {item.depois}
                              </span>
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