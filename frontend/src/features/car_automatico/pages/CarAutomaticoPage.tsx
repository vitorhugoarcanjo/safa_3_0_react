// frontend/src/features/car_automatico/pages/CarAutomaticoPage.tsx
import React, { useEffect, useMemo, useState } from "react";
import {
  Ban,
  History,
  Pencil,
  RotateCcw,
  Send,
  Settings,
  Trash2,
} from "lucide-react";
import { AcoesLinha } from "../../../components/ui/acoes-linha/AcoesLinha";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Select } from "../../../components/ui/select/Select";
import { useToastContext } from "../../../contexts/ToastContext";
import { AuditoriaCarModal } from "../components/AuditoriaCarModal";
import { CarConfigModal } from "../components/CarConfigModal";
import { CarConsultasBadges } from "../components/CarConsultasBadges";
import { CarFormModal } from "../components/CarFormModal";
import { CarImportarLoteModal } from "../components/CarImportarLoteModal";
import { useCarAutomatico } from "../hooks";
import type { CarAutomaticoItem } from "../types";
import styles from "./CarAutomaticoPage.module.css";

interface CarAutomaticoPageProps {
  usuarioLogadoTipo?: string;
  onIrParaAuditoriaGeral?: () => void;
}

export const CarAutomaticoPage: React.FC<CarAutomaticoPageProps> = ({
  usuarioLogadoTipo,
  onIrParaAuditoriaGeral,
}) => {
  const { toastSuccess, toastError } = useToastContext();

  const {
    cars,
    busca,
    alterarBusca,
    filtroStatus,
    alterarFiltroStatus,
    filtroStatusEnvio,
    alterarFiltroStatusEnvio,
    limparFiltros,
    carregandoInicial,
    atualizandoLista,
    salvando,
    processandoLote,
    erro,
    feedback,
    limparMensagens,
    recarregar,
    salvarNovo,
    salvarEdicao,
    alternarConsulta,
    alternarAtivo,
    alternarLote,
    excluirCar,
    excluirLote,
    importarLote,
    enviarManual,
    enviarLote,
  } = useCarAutomatico();

  const [idsSelecionados, setIdsSelecionados] = useState<number[]>([]);
  const [modalConfigAberta, setModalConfigAberta] = useState<boolean>(false);
  const [modalLoteAberta, setModalLoteAberta] = useState<boolean>(false);
  const [modalFormAberto, setModalFormAberto] = useState<boolean>(false);
  const [editandoCar, setEditandoCar] = useState<CarAutomaticoItem | null>(null);
  const [carParaExcluir, setCarParaExcluir] =
    useState<CarAutomaticoItem | null>(null);
  const [confirmarExcluirLote, setConfirmarExcluirLote] =
    useState<boolean>(false);
  const [auditoriaAberta, setAuditoriaAberta] = useState<boolean>(false);
  const [carAuditoriaAlvo, setCarAuditoriaAlvo] =
    useState<CarAutomaticoItem | null>(null);

  const podeGestao =
    usuarioLogadoTipo === "master" || usuarioLogadoTipo === "gerente";

  const ocupado = carregandoInicial || salvando || processandoLote;

  useEffect(() => {
    if (erro) {
      toastError(erro);
      limparMensagens();
    }
  }, [erro, toastError, limparMensagens]);

  useEffect(() => {
    if (feedback) {
      toastSuccess(feedback);
      limparMensagens();
    }
  }, [feedback, toastSuccess, limparMensagens]);

  useEffect(() => {
    setIdsSelecionados((prev) =>
      prev.filter((id) => cars.some((c) => c.id === id))
    );
  }, [cars]);

  const todosVisiveisSelecionados = useMemo(() => {
    if (cars.length === 0) return false;
    return cars.every((c) => idsSelecionados.includes(c.id));
  }, [cars, idsSelecionados]);

  const toggleSelecionarTodos = () => {
    if (todosVisiveisSelecionados) {
      setIdsSelecionados([]);
    } else {
      setIdsSelecionados(cars.map((c) => c.id));
    }
  };

  const toggleItem = (id: number) => {
    setIdsSelecionados((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const limparSelecao = () => setIdsSelecionados([]);

  const fecharFormModal = () => {
    if (salvando) return;
    setModalFormAberto(false);
    setEditandoCar(null);
  };

  const renderStatusEnvioBadge = (statusEnvio: string) => {
    const norm = (statusEnvio || "pendente").toLowerCase();
    if (norm === "enviado") {
      return (
        <span className={`${styles.badge} ${styles.badgeEnviado}`}>Enviado</span>
      );
    }
    if (norm === "erro") {
      return (
        <span className={`${styles.badge} ${styles.badgeErro}`}>Erro</span>
      );
    }
    return (
      <span className={`${styles.badge} ${styles.badgePendente}`}>Pendente</span>
    );
  };

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregandoInicial || salvando || processandoLote}
        title={
          salvando
            ? "Salvando alterações..."
            : processandoLote
              ? "Processando solicitações..."
              : "Carregando CAR Automático..."
        }
        subtitle={
          salvando || processandoLote
            ? "Atualizando registros e envios no servidor."
            : "Consultando cadastros e configurações."
        }
      />

      <div className={styles.conteudoPrincipal}>
        <section className={styles.blocoBase}>
          <div className={styles.filtersRow}>
            <Select
              id="filtro-status-car"
              label="Situação"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroStatus}
              disabled={ocupado}
              onChange={(e) => alterarFiltroStatus(e.target.value)}
            >
              <option value="ativo">Ativo</option>
              <option value="inativo">Inativo</option>
              <option value="todos">Todos</option>
            </Select>

            <Select
              id="filtro-status-envio-car"
              label="Status do envio"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroStatusEnvio}
              disabled={ocupado}
              onChange={(e) => alterarFiltroStatusEnvio(e.target.value)}
            >
              <option value="">Todos os envios</option>
              <option value="pendente">Pendente</option>
              <option value="enviado">Enviado</option>
              <option value="erro">Erro</option>
            </Select>

            <Input
              id="busca-car"
              label="Buscar"
              type="text"
              size="sm"
              groupClassName={styles.grow}
              placeholder="CAR estadual, federal, proprietário ou e-mail..."
              value={busca}
              disabled={ocupado}
              onChange={(e) => alterarBusca(e.target.value)}
              onClear={busca && !ocupado ? () => alterarBusca("") : undefined}
              clearLabel="Limpar busca"
            />

            <div className={styles.acaoFiltro}>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  limparMensagens();
                  setModalConfigAberta(true);
                }}
                title="Configurações gerais"
                aria-label="Configurações gerais"
              >
                <Settings size={14} strokeWidth={1.75} />
                <span>Configurações</span>
              </Button>
            </div>
          </div>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultadoTabela}`}>
          {!carregandoInicial && cars.length === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum CAR encontrado</strong>
              <span>
                Ajuste os filtros de situação/envio, cadastre um CAR ou importe
                uma planilha.
              </span>
            </div>
          ) : (
            <div
              className={`${styles.tabelaWrap} ${
                atualizandoLista ? styles.tabelaAtualizando : ""
              }`}
            >
              <table className={styles.tabela}>
                <thead>
                  <tr>
                    <th className={styles.colCheck}>
                      <input
                        type="checkbox"
                        checked={todosVisiveisSelecionados}
                        onChange={toggleSelecionarTodos}
                        aria-label="Selecionar todos os CARs"
                      />
                    </th>
                    <th>CAR</th>
                    <th>Proprietário</th>
                    <th>E-mail</th>
                    <th>Consultas</th>
                    <th>Situação</th>
                    <th>Última consulta</th>
                    <th>Status envio</th>
                    <th className={styles.colActions}>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {cars.map((car) => {
                    const isAtivo = Number(car.ativo) === 1;
                    const marcado = idsSelecionados.includes(car.id);

                    return (
                      <tr
                        key={car.id}
                        className={
                          [
                            !isAtivo ? styles.linhaInativa : "",
                            marcado ? styles.linhaSelecionada : "",
                          ]
                            .filter(Boolean)
                            .join(" ") || undefined
                        }
                      >
                        <td className={styles.colCheck}>
                          <input
                            type="checkbox"
                            checked={marcado}
                            onChange={() => toggleItem(car.id)}
                            aria-label={`Selecionar ${car.car_estadual}`}
                          />
                        </td>
                        <td>
                          <span className={styles.mono}>
                            {car.car_estadual}
                          </span>
                          {car.car_federal ? (
                            <span className={styles.subtextoCar}>
                              {car.car_federal}
                            </span>
                          ) : null}
                        </td>
                        <td>
                          <span
                            className={styles.textoTruncado}
                            title={car.nome_proprietario || undefined}
                          >
                            {car.nome_proprietario || "—"}
                          </span>
                        </td>
                        <td>
                          <span
                            className={`${styles.textoTruncado} ${styles.textoTruncadoLargo}`}
                            title={car.email_destino}
                          >
                            {car.email_destino}
                          </span>
                        </td>
                        <td>
                          <CarConsultasBadges
                            car={car}
                            disabled={ocupado || !isAtivo}
                            onAlternarConsulta={alternarConsulta}
                          />
                        </td>
                        <td>
                          <span
                            className={`${styles.badge} ${
                              isAtivo ? styles.badgeAtivo : styles.badgeInativo
                            }`}
                          >
                            {isAtivo ? "Ativo" : "Inativo"}
                          </span>
                        </td>
                        <td className={styles.colUltimaConsulta}>
                          {car.ultima_consulta || "Ainda não consultado"}
                        </td>
                        <td>{renderStatusEnvioBadge(car.status_envio)}</td>
                        <td className={styles.colActions}>
                          <AcoesLinha
                            rotulo={`Ações de ${car.car_estadual}`}
                            acoes={[
                              {
                                chave: "editar",
                                rotulo: "Editar CAR",
                                icone: <Pencil size={14} strokeWidth={1.75} />,
                                disabled: ocupado,
                                title: "Editar CAR",
                                ariaLabel: `Editar ${car.car_estadual}`,
                                onClick: () => {
                                  limparMensagens();
                                  setEditandoCar(car);
                                  setModalFormAberto(true);
                                },
                              },
                              {
                                chave: "auditoria",
                                rotulo: "Ver auditoria",
                                icone: <History size={14} strokeWidth={1.75} />,
                                disabled: ocupado,
                                title: "Ver auditoria deste CAR",
                                ariaLabel: `Ver auditoria de ${car.car_estadual}`,
                                onClick: () => {
                                  limparMensagens();
                                  setCarAuditoriaAlvo(car);
                                  setAuditoriaAberta(true);
                                },
                              },
                              ...(podeGestao
                                ? [
                                    {
                                      chave: "enviar",
                                      rotulo: "Enviar relatório agora",
                                      icone: (
                                        <Send size={14} strokeWidth={1.75} />
                                      ),
                                      disabled: ocupado || !isAtivo,
                                      title: isAtivo
                                        ? "Enviar relatório agora"
                                        : "Reative o CAR para enviar",
                                      ariaLabel: `Enviar relatório de ${car.car_estadual}`,
                                      onClick: () => void enviarManual(car.id),
                                    },
                                  ]
                                : []),
                              {
                                chave: "alternar",
                                rotulo: isAtivo ? "Inativar CAR" : "Reativar CAR",
                                icone: isAtivo ? (
                                  <Ban size={14} strokeWidth={1.75} />
                                ) : (
                                  <RotateCcw size={14} strokeWidth={1.75} />
                                ),
                                disabled: ocupado,
                                title: isAtivo ? "Inativar CAR" : "Reativar CAR",
                                ariaLabel: isAtivo
                                  ? `Inativar ${car.car_estadual}`
                                  : `Reativar ${car.car_estadual}`,
                                onClick: () => void alternarAtivo(car.id),
                              },
                              {
                                chave: "excluir",
                                rotulo: "Excluir CAR",
                                icone: <Trash2 size={14} strokeWidth={1.75} />,
                                perigo: true,
                                disabled: ocupado,
                                title: "Excluir CAR",
                                ariaLabel: `Excluir ${car.car_estadual}`,
                                onClick: () => {
                                  limparMensagens();
                                  setCarParaExcluir(car);
                                },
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
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        {idsSelecionados.length > 0 ? (
          <div className={styles.faixaSelecao}>
            <span className={styles.resumoSelecao}>
              <strong>{idsSelecionados.length}</strong> selecionado(s)
            </span>
            <div className={styles.botoesSelecao}>
              {podeGestao && (
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  disabled={ocupado}
                  onClick={() => {
                    void enviarLote(idsSelecionados).then(() => limparSelecao());
                  }}
                >
                  Enviar selecionados
                </Button>
              )}
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  void alternarLote(idsSelecionados, "ativar").then(() =>
                    limparSelecao()
                  );
                }}
              >
                Ativar
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  void alternarLote(idsSelecionados, "inativar").then(() =>
                    limparSelecao()
                  );
                }}
              >
                Inativar
              </Button>
              <Button
                type="button"
                variant="dangerSoft"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  limparMensagens();
                  setConfirmarExcluirLote(true);
                }}
              >
                Excluir
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={limparSelecao}
              >
                Cancelar seleção
              </Button>
            </div>
          </div>
        ) : (
          <>
            <div className={styles.botoesAcao}>
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  limparMensagens();
                  setEditandoCar(null);
                  setModalFormAberto(true);
                }}
              >
                <span className={styles.rotuloCompleto}>Novo CAR</span>
                <span className={styles.rotuloCurto}>Novo</span>
              </Button>

              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  limparMensagens();
                  setModalLoteAberta(true);
                }}
              >
                <span className={styles.rotuloCompleto}>Importar Excel</span>
                <span className={styles.rotuloCurto}>Importar</span>
              </Button>

              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={() => {
                  limparMensagens();
                  setCarAuditoriaAlvo(null);
                  setAuditoriaAberta(true);
                }}
              >
                <span className={styles.rotuloCompleto}>Últimas auditorias</span>
                <span className={styles.rotuloCurto}>Últimas</span>
              </Button>

              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado || atualizandoLista}
                onClick={() => {
                  limparFiltros();
                  limparSelecao();
                }}
              >
                <span className={styles.rotuloCompleto}>Limpar filtros</span>
                <span className={styles.rotuloCurto}>Limpar</span>
              </Button>

              <div className={styles.acaoBarra}>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  iconOnly
                  disabled={ocupado}
                  onClick={() => {
                    limparMensagens();
                    setModalConfigAberta(true);
                  }}
                  title="Configurações gerais"
                  aria-label="Configurações gerais"
                >
                  <Settings size={14} strokeWidth={1.75} />
                </Button>
              </div>
            </div>

            <span className={styles.dicaBarraPilula}>
              {cars.length}{" "}
              {cars.length === 1 ? "registro exibido" : "registros exibidos"}
            </span>
          </>
        )}
      </footer>

      <CarFormModal
        isOpen={modalFormAberto}
        editandoCar={editandoCar}
        salvando={salvando}
        onFechar={fecharFormModal}
        onCriar={salvarNovo}
        onEditar={salvarEdicao}
      />

      <CarImportarLoteModal
        isOpen={modalLoteAberta}
        salvando={salvando}
        onFechar={() => {
          if (!salvando) setModalLoteAberta(false);
        }}
        onImportar={importarLote}
      />

      <CarConfigModal
        isOpen={modalConfigAberta}
        usuarioLogadoTipo={usuarioLogadoTipo}
        onFechar={() => {
          if (!salvando) setModalConfigAberta(false);
        }}
        onSalvo={() => {
          void recarregar({ inicial: false });
        }}
      />

      <AuditoriaCarModal
        isOpen={auditoriaAberta}
        carAlvo={carAuditoriaAlvo}
        podeAuditoriaGeral={podeGestao && Boolean(onIrParaAuditoriaGeral)}
        onAbrirAuditoriaGeral={onIrParaAuditoriaGeral}
        onFechar={() => {
          setAuditoriaAberta(false);
          setCarAuditoriaAlvo(null);
        }}
      />

      {carParaExcluir && (
        <div
          className={styles.submodalBackdrop}
          role="dialog"
          aria-modal="true"
        >
          <div className={styles.submodalCard}>
            <div className={styles.submodalHeader}>
              <h4>Confirmar exclusão</h4>
            </div>
            <p className={styles.submodalTexto}>
              Deseja excluir o CAR{" "}
              <strong>{carParaExcluir.car_estadual}</strong>? Esta ação não
              pode ser desfeita.
            </p>
            <div className={styles.submodalFooter}>
              <Button
                type="button"
                variant="danger"
                size="sm"
                disabled={salvando}
                onClick={() => {
                  const alvoId = carParaExcluir.id;
                  void excluirCar(alvoId).then((ok) => {
                    if (ok) {
                      setIdsSelecionados((prev) =>
                        prev.filter((id) => id !== alvoId)
                      );
                      setCarParaExcluir(null);
                    }
                  });
                }}
              >
                Excluir
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={salvando}
                onClick={() => setCarParaExcluir(null)}
              >
                Cancelar
              </Button>
            </div>
          </div>
        </div>
      )}

      {confirmarExcluirLote && (
        <div
          className={styles.submodalBackdrop}
          role="dialog"
          aria-modal="true"
        >
          <div className={styles.submodalCard}>
            <div className={styles.submodalHeader}>
              <h4>Confirmar exclusão em lote</h4>
            </div>
            <p className={styles.submodalTexto}>
              Deseja excluir <strong>{idsSelecionados.length}</strong> CAR(s)
              selecionado(s)? Esta ação não pode ser desfeita.
            </p>
            <div className={styles.submodalFooter}>
              <Button
                type="button"
                variant="danger"
                size="sm"
                disabled={salvando}
                onClick={() => {
                  void excluirLote(idsSelecionados).then((ok) => {
                    if (ok) {
                      limparSelecao();
                      setConfirmarExcluirLote(false);
                    }
                  });
                }}
              >
                Excluir selecionados
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={salvando}
                onClick={() => setConfirmarExcluirLote(false)}
              >
                Cancelar
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};