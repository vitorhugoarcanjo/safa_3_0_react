// frontend/src/features/importar_banco/components/ProgressoImportacaoModal.tsx
import React, { useEffect, useMemo, useState } from "react";
import { Check, LoaderCircle } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type {
  ContextoProgresso,
  EtapaProgresso,
  ItemProgressoAoVivo,
  ProgressoImportacao,
} from "../types";
import styles from "./ProgressoImportacaoModal.module.css";

interface ProgressoImportacaoModalProps {
  isOpen: boolean;
  modo: "inspecao" | "ativa" | "ativacao";
  progresso: ProgressoImportacao | null;
  cancelando: boolean;
  onCancelar: () => void;
}

const ETAPAS_INSPECAO: EtapaProgresso[] = [
  { id: "envio", rotulo: "Envio do arquivo", status: "pendente" },
  { id: "gravacao", rotulo: "Gravação no servidor", status: "pendente" },
  { id: "preparacao", rotulo: "Preparação do GeoPackage", status: "pendente" },
  { id: "schema", rotulo: "Conferência do schema", status: "pendente" },
];

const ETAPAS_ATIVA: EtapaProgresso[] = [
  { id: "schema", rotulo: "Conferência do schema", status: "pendente" },
];

const ETAPAS_ATIVACAO: EtapaProgresso[] = [
  { id: "indices", rotulo: "Índices de consulta", status: "pendente" },
  { id: "municipios", rotulo: "Municípios", status: "pendente" },
  { id: "encoding", rotulo: "Acentuação", status: "pendente" },
  { id: "backup", rotulo: "Backup da base atual", status: "pendente" },
  { id: "ativacao", rotulo: "Troca do arquivo", status: "pendente" },
  { id: "controle", rotulo: "Data da base", status: "pendente" },
];

function formatarDuracao(segundos: number): string {
  const total = Math.max(0, Math.floor(segundos));
  const min = Math.floor(total / 60);
  const seg = total % 60;
  if (min <= 0) return `${seg}s`;
  return `${min} min ${String(seg).padStart(2, "0")}s`;
}

function formatarContagem(valor: number): string {
  return valor.toLocaleString("pt-BR");
}

function montarEtapas(
  modo: ProgressoImportacaoModalProps["modo"],
  etapaAtual: string,
  etapasServidor?: EtapaProgresso[]
): EtapaProgresso[] {
  if (etapasServidor && etapasServidor.length > 0) return etapasServidor;

  const catalogo =
    modo === "ativacao"
      ? ETAPAS_ATIVACAO
      : modo === "ativa"
      ? ETAPAS_ATIVA
      : ETAPAS_INSPECAO;
  const indiceAtual = catalogo.findIndex((item) => item.id === etapaAtual);

  return catalogo.map((item, indice) => {
    if (etapaAtual === "concluido" || (indiceAtual >= 0 && indice < indiceAtual)) {
      return { ...item, status: "feito" };
    }
    if (indice === indiceAtual) return { ...item, status: "atual" };
    return { ...item, status: "pendente" };
  });
}

function contextoDoDetalhe(detalhe: string): ContextoProgresso | null {
  const partes = detalhe.split("·").map((parte) => parte.trim());
  if (partes.length < 2) return null;
  const tabela = partes[0];
  if (!/^\d{8}$/.test(tabela)) return null;
  return {
    tabela,
    coluna: partes[1]?.replace(/\s*\(.*\)$/, ""),
    nome: partes[1],
  };
}

export const ProgressoImportacaoModal: React.FC<ProgressoImportacaoModalProps> = ({
  isOpen,
  modo,
  progresso,
  cancelando,
  onCancelar,
}) => {
  const [agora, setAgora] = useState(() => Date.now());
  const [abertoEm, setAbertoEm] = useState(() => Date.now());
  const [vistoEm, setVistoEm] = useState(() => Date.now());
  const [confirmarCancelamento, setConfirmarCancelamento] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setAbertoEm(Date.now());
    setConfirmarCancelamento(false);
    const timer = window.setInterval(() => setAgora(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [isOpen]);

  useEffect(() => {
    if (!progresso) return;
    setVistoEm(Date.now());
  }, [progresso?.detalhe, progresso?.percentual, progresso?.atual, progresso?.eventos]);

  const percentual = Math.max(0, Math.min(100, progresso?.percentual ?? 0));
  const etapas = useMemo(
    () => montarEtapas(modo, progresso?.etapa || "", progresso?.etapas),
    [modo, progresso?.etapa, progresso?.etapas]
  );

  if (!isOpen) return null;

  const decorrido =
    progresso?.decorrido_seg ?? Math.floor((agora - abertoEm) / 1000);
  const titulo =
    progresso?.titulo ||
    (modo === "ativacao"
      ? "Ativando a nova base"
      : modo === "ativa"
      ? "Validando a base ativa"
      : "Analisando o arquivo enviado");
  const detalhe =
    progresso?.detalhe ||
    "Acompanhe a etapa atual. Bases grandes levam vários minutos.";
  const subtitulo =
    modo === "ativacao"
      ? "A base em produção continua no ar até a troca final."
      : "O banco em produção ainda não foi alterado.";

  const contexto = progresso?.contexto || contextoDoDetalhe(detalhe);
  const itens = progresso?.itens || [];
  const eventos = progresso?.eventos || [];
  const percentualItem = Math.max(
    0,
    Math.min(100, contexto?.percentual_item ?? 0)
  );
  const temContagem =
    typeof progresso?.atual === "number" && typeof progresso?.total === "number";
  const haSegundos = Math.max(
    0,
    progresso?.atualizado_ha_seg ?? Math.floor((agora - vistoEm) / 1000)
  );
  const aoVivo = haSegundos <= 3;

  return (
    <Modal
      isOpen={isOpen}
      title={titulo}
      subtitle={subtitulo}
      size="xl"
      closeDisabled
      closeOnOverlayClick={false}
      onClose={() => undefined}
      footer={
        <>
          {confirmarCancelamento ? (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={cancelando}
              onClick={() => setConfirmarCancelamento(false)}
            >
              Continuar processo
            </Button>
          ) : null}
          <Button
            type="button"
            variant="dangerSoft"
            size="sm"
            isLoading={cancelando}
            loadingText="Cancelando..."
            onClick={() => {
              if (!confirmarCancelamento) {
                setConfirmarCancelamento(true);
                return;
              }
              onCancelar();
            }}
          >
            {confirmarCancelamento
              ? "Confirmar cancelamento"
              : "Cancelar processo"}
          </Button>
        </>
      }
    >
      <div className={styles.conteudo}>
        <div className={styles.resumoLinha}>
          <div className={styles.blocoPercentual}>
            <span className={styles.percentual}>{Math.round(percentual)}%</span>
            <span className={aoVivo ? styles.seloAoVivo : styles.seloParado}>
              {aoVivo ? "Ao vivo" : `Sem leitura nova há ${formatarDuracao(haSegundos)}`}
            </span>
          </div>
          <span className={styles.tempo}>
            Tempo total {formatarDuracao(decorrido)}
            {typeof progresso?.etapa_seg === "number"
              ? ` · nesta etapa ${formatarDuracao(progresso.etapa_seg)}`
              : ""}
          </span>
        </div>

        <div
          className={styles.trilha}
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(percentual)}
          aria-label="Progresso geral da importação"
        >
          <div
            className={styles.barra}
            style={{ transform: `scaleX(${percentual / 100})` }}
          />
        </div>

        <section className={styles.painelAoVivo} aria-live="polite">
          <div className={styles.cabecalhoAoVivo}>
            <span className={styles.rotuloAoVivo}>Agora</span>
            {contexto?.indice && contexto.total_itens ? (
              <span className={styles.indiceAoVivo}>
                {contexto.indice} de {contexto.total_itens}
              </span>
            ) : null}
          </div>

          <div className={styles.gradeContexto}>
            <div className={styles.campoContexto}>
              <span className={styles.rotuloCampo}>Tabela</span>
              <span className={styles.valorCampo} title={contexto?.tabela || ""}>
                {contexto?.tabela || "—"}
              </span>
            </div>
            <div className={styles.campoContexto}>
              <span className={styles.rotuloCampo}>Camada</span>
              <span
                className={styles.valorCampo}
                title={contexto?.nome || contexto?.tabela || ""}
              >
                {contexto?.nome || "—"}
              </span>
            </div>
            <div className={styles.campoContexto}>
              <span className={styles.rotuloCampo}>Coluna</span>
              <span className={styles.valorCampo} title={contexto?.coluna || ""}>
                {contexto?.coluna || "—"}
              </span>
            </div>
            <div className={styles.campoContexto}>
              <span className={styles.rotuloCampo}>Corrigidos</span>
              <span className={styles.valorCampo}>
                {typeof contexto?.corrigidos === "number"
                  ? formatarContagem(contexto.corrigidos)
                  : "—"}
              </span>
            </div>
          </div>
          {contexto?.tabela ? null : <p className={styles.detalhe}>{detalhe}</p>}

          {typeof contexto?.percentual_item === "number" ? (
            <div className={styles.blocoItem}>
              <div className={styles.linhaItem}>
                <span>Andamento desta tabela</span>
                <strong>{percentualItem.toLocaleString("pt-BR")}%</strong>
              </div>
              <div
                className={styles.trilhaItem}
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Math.round(percentualItem)}
                aria-label="Progresso da tabela atual"
              >
                <div
                  className={styles.barraItem}
                  style={{ transform: `scaleX(${percentualItem / 100})` }}
                />
              </div>
            </div>
          ) : null}

          {temContagem ? (
            <p className={styles.contagem}>
              {formatarContagem(progresso.atual as number)} de{" "}
              {formatarContagem(progresso.total as number)}
              {progresso.unidade ? ` ${progresso.unidade}` : ""} lidos
            </p>
          ) : (
            <p className={styles.contagem}>{detalhe}</p>
          )}
        </section>

        <div className={styles.gradeInferior}>
          <ol className={`${styles.listaEtapas} ${styles.rolagemEtapas}`}>
            {etapas.map((etapa) => {
              const classeEstado =
                etapa.status === "feito"
                  ? styles.etapaFeita
                  : etapa.status === "atual"
                  ? styles.etapaAtual
                  : styles.etapaPendente;
              return (
                <li key={etapa.id} className={`${styles.etapa} ${classeEstado}`}>
                  <span className={styles.marcaEtapa} aria-hidden="true">
                    {etapa.status === "feito" ? (
                      <Check size={14} strokeWidth={2.25} />
                    ) : etapa.status === "atual" ? (
                      <LoaderCircle size={14} strokeWidth={2.25} />
                    ) : (
                      <span className={styles.pontoPendente} />
                    )}
                  </span>
                  <span className={styles.rotuloEtapa} title={etapa.rotulo}>
                    {etapa.rotulo}
                  </span>
                  <span className={styles.estadoEtapa}>
                    {etapa.status === "feito"
                      ? "Concluída"
                      : etapa.status === "atual"
                      ? "Em andamento"
                      : "Na fila"}
                  </span>
                </li>
              );
            })}
          </ol>

          <ol className={`${styles.listaEventos} ${styles.rolagemEtapas}`}>
            {eventos.length === 0 ? (
              <li className={styles.eventoVazio}>O histórico ao vivo aparece aqui.</li>
            ) : (
              eventos
                .slice()
                .reverse()
                .map((evento, indice) => (
                  <li
                    key={`${evento.hora}-${indice}-${evento.texto}`}
                    className={styles.evento}
                  >
                    <span className={styles.horaEvento}>{evento.hora}</span>
                    <span className={styles.textoEvento} title={evento.texto}>
                      {evento.texto}
                    </span>
                  </li>
                ))
            )}
          </ol>
        </div>

        {itens.length > 0 ? (
          <ul className={`${styles.listaItens} ${styles.rolagemEtapas}`}>
            {itens.map((item: ItemProgressoAoVivo) => {
              const classeEstado =
                item.status === "feito"
                  ? styles.itemFeito
                  : item.status === "atual"
                  ? styles.itemAtual
                  : styles.itemPendente;
              return (
                <li key={item.id} className={`${styles.itemTabela} ${classeEstado}`}>
                  <div className={styles.itemTopo}>
                    <span className={styles.itemNome} title={`${item.tabela} · ${item.nome}`}>
                      {item.tabela} · {item.nome}
                    </span>
                    <span className={styles.itemPercentual}>
                      {item.percentual.toLocaleString("pt-BR")}%
                    </span>
                  </div>
                  <span className={styles.itemColuna}>Coluna {item.coluna}</span>
                  <div className={styles.trilhaItem}>
                    <div
                      className={styles.barraItem}
                      style={{
                        transform: `scaleX(${Math.max(0, Math.min(100, item.percentual)) / 100})`,
                      }}
                    />
                  </div>
                  <span className={styles.itemMeta}>
                    {item.total > 0
                      ? `${formatarContagem(item.lidos)} de ${formatarContagem(item.total)} · ${formatarContagem(item.corrigidos)} corrigidos`
                      : item.status === "pendente"
                      ? "Na fila"
                      : "Preparando a leitura"}
                  </span>
                </li>
              );
            })}
          </ul>
        ) : null}
      </div>
    </Modal>
  );
};
