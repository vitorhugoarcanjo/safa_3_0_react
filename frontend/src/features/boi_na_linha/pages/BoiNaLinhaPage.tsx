// frontend/src/features/boi_na_linha/pages/BoiNaLinhaPage.tsx
import React, { useEffect, useRef, useState } from "react";
import { Button } from "../../../components/ui/button/Button";
import { ConjuntosAccordion } from "../../../components/ui/conjuntos/ConjuntosAccordion";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Modal } from "../../../components/ui/modal/Modal";
import { PendenciasConsultaModal } from "../../../components/ui/pendencias/PendenciasConsultaModal";
import { useToastContext } from "../../../contexts/ToastContext";
import type { ConsultaPageReconsultaProps } from "../../auditoria/reconsulta";
import { temContextoPendenteBoiNaLinha } from "../api";
import { HistoricoConsultasModal } from "../components/HistoricoConsultasModal";
import {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  MAX_CNPJCPF_DIGITOS,
  useBoiNaLinha,
} from "../hooks";
import { formatarCpfCnpj } from "../utils/formatarCpfCnpj";
import { montarConjuntosBoiNaLinha } from "../utils/montarConjuntosBoiNaLinha";
import styles from "./BoiNaLinhaPage.module.css";

function textoIndicaProblemaCar(texto: string): boolean {
  const normalizado = texto.toLowerCase();
  return (
    normalizado.includes("não bate") ||
    normalizado.includes("nao bate") ||
    normalizado.includes("não confere") ||
    normalizado.includes("nao confere") ||
    normalizado.includes("diverg") ||
    normalizado.includes("não corresponde") ||
    normalizado.includes("nao corresponde") ||
    normalizado.includes("não encontrado") ||
    normalizado.includes("nao encontrado") ||
    normalizado.includes("inválido") ||
    normalizado.includes("invalido")
  );
}

export const BoiNaLinhaPage: React.FC<ConsultaPageReconsultaProps> = ({
  reconsultaInicial = null,
  onReconsultaConsumida,
}) => {
  const { toastWarning } = useToastContext();

  const {
    carEstadual,
    setCarEstadual,
    carFederal,
    setCarFederal,
    cnpjcpf,
    setCnpjcpf,
    fazendasDestino,
    atualizarDestino,
    documentosTrabalhoEscravo,
    ultimaConsulta,
    pendenciasSalvas,
    pendenciasModalAberto,
    resultado,
    carregando,
    gerandoRelatorio,
    excluindoId,
    erro,
    buscou,
    possuiDestinoInformado,
    possuiCnpjCpfInformado,
    consultar,
    gerarRelatorio,
    retomarPendencias,
    limpar,
    excluirCalculoDistancia,
    excluirRegistroTrabalhoEscravo,
    conjuntoInfoSelecionado,
    abrirDescricaoConjunto,
    fecharDescricaoConjunto,
    historicoAberto,
    historicoItens,
    carregandoHistorico,
    abrirHistorico,
    fecharHistorico,
    reconsultarItem,
  } = useBoiNaLinha();

  const [carEstadualTravado, setCarEstadualTravado] = useState(false);
  const [carFederalTravado, setCarFederalTravado] = useState(false);
  const [ocultarPendencias, setOcultarPendencias] = useState(false);
  const reconsultandoRef = useRef(false);
  const reconsultaAuditoriaRef = useRef<string | null>(null);
  const consultarRef = useRef(consultar);
  consultarRef.current = consultar;

  useEffect(() => {
    const avisos = resultado?.avisos_toast;
    if (!avisos || avisos.length === 0) return;
    for (const aviso of avisos) {
      if (aviso?.trim()) {
        toastWarning(aviso.trim());
      }
    }
  }, [resultado, toastWarning]);

  useEffect(() => {
    if (!resultado && !reconsultandoRef.current && !carregando) {
      setCarEstadualTravado(false);
      setCarFederalTravado(false);
    }
  }, [resultado, carregando]);

  useEffect(() => {
    if (!reconsultaInicial || reconsultaInicial.modulo !== "boi_na_linha") {
      return;
    }
    const chave = [
      reconsultaInicial.carEstadual,
      reconsultaInicial.carFederal,
      reconsultaInicial.cnpjcpf,
      reconsultaInicial.fazendasDestino.join(","),
    ].join("|");
    if (reconsultaAuditoriaRef.current === chave) return;

    setOcultarPendencias(true);
    const temEst = Boolean(reconsultaInicial.carEstadual.trim());
    const temFed = Boolean(reconsultaInicial.carFederal.trim());
    reconsultandoRef.current = true;
    setCarEstadualTravado(temEst);
    setCarFederalTravado(temFed);

    const timer = window.setTimeout(() => {
      if (reconsultaAuditoriaRef.current === chave) return;
      reconsultaAuditoriaRef.current = chave;
      void consultarRef.current({
        carEstadual: reconsultaInicial.carEstadual,
        carFederal: reconsultaInicial.carFederal,
        cnpjcpf: reconsultaInicial.cnpjcpf,
        fazendasDestino: reconsultaInicial.fazendasDestino,
      }).finally(() => {
        reconsultandoRef.current = false;
        setCarEstadualTravado(temEst);
        setCarFederalTravado(temFed);
        onReconsultaConsumida?.();
      });
    }, 0);

    return () => {
      window.clearTimeout(timer);
    };
  }, [reconsultaInicial, onReconsultaConsumida]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (carregando || gerandoRelatorio) return;

    await consultar();

    if (pendenciasModalAberto) {
      return;
    }

    const temEst = Boolean(carEstadual.trim());
    const temFed = Boolean(carFederal.trim());
    const avisosTexto = (resultado?.avisos_toast ?? []).join(" ");
    const mensagemExtra = String(
      (resultado as { mensagem?: string; detalhe?: string } | null)?.mensagem ||
        (resultado as { mensagem?: string; detalhe?: string } | null)?.detalhe ||
        ""
    );
    const combinado = `${erro || ""} ${avisosTexto} ${mensagemExtra}`.trim();
    const problemaCar = Boolean(combinado) && textoIndicaProblemaCar(combinado);

    if (erro || problemaCar) {
      const lower = combinado.toLowerCase();
      const citouEstadual =
        lower.includes("estadual") || lower.includes("car_estadual");
      const citouFederal =
        lower.includes("federal") || lower.includes("car_federal");

      if (citouFederal && !citouEstadual) {
        setCarEstadualTravado(temEst);
        setCarFederalTravado(false);
      } else if (citouEstadual && !citouFederal) {
        setCarEstadualTravado(false);
        setCarFederalTravado(temFed);
      } else {
        setCarEstadualTravado(false);
        setCarFederalTravado(false);
      }

      if (problemaCar && !avisosTexto.trim()) {
        toastWarning(
          combinado ||
            "Divergência no CAR informado — campo mantido livre para ajuste."
        );
      }
      return;
    }

    setCarEstadualTravado(temEst);
    setCarFederalTravado(temFed);
  };

  const handleLimpar = async () => {
    reconsultandoRef.current = false;
    setCarEstadualTravado(false);
    setCarFederalTravado(false);
    await limpar();
  };

  const docsResumo =
    documentosTrabalhoEscravo.length > 0
      ? documentosTrabalhoEscravo
      : ultimaConsulta.cnpjcpf
        ? [ultimaConsulta.cnpjcpf]
        : [];

  const resumoTermos = [
    ultimaConsulta.carEstadual
      ? `CAR Estadual: ${ultimaConsulta.carEstadual}`
      : null,
    ultimaConsulta.carFederal
      ? `CAR Federal: ${ultimaConsulta.carFederal}`
      : null,
    docsResumo.length > 0
      ? `CPF/CNPJ: ${docsResumo.map((d) => formatarCpfCnpj(d)).join(", ")}`
      : null,
  ]
    .filter(Boolean)
    .join(" • ");

  const origensPendencias = Array.from(
    new Set(
      (pendenciasSalvas?.calculos_distancia ?? [])
        .map((item) => (item.origem || "").trim())
        .filter(Boolean)
    )
  );

  const cpfsPendencias = (pendenciasSalvas?.cnpjcpfs_salvos ?? [])
    .map((doc) => formatarCpfCnpj(String(doc)))
    .filter(Boolean);

  const calculosPendencias = (pendenciasSalvas?.calculos_distancia ?? []).map(
    (item) => ({
      id: item.id,
      origem: item.origem,
      destino: item.destino,
      distanciaKm: Number(item.distancia_km ?? 0),
      status: item.status,
    })
  );

  const conjuntosCompletos = resultado
    ? montarConjuntosBoiNaLinha({
        resultado,
        possuiDestinoInformado,
        possuiCnpjCpfInformado,
        documentosTrabalhoEscravo,
        carregando: carregando || gerandoRelatorio,
        excluindoId,
        onExcluirDistancia: excluirCalculoDistancia,
        onExcluirTrabalhoEscravo: excluirRegistroTrabalhoEscravo,
      })
    : [];

  const ocupado = carregando || gerandoRelatorio;
  const algumCarTravado = carEstadualTravado || carFederalTravado;

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={ocupado}
        title={
          gerandoRelatorio
            ? "Gerando relatório PDF..."
            : "Consultando Programa Boi na Linha..."
        }
        subtitle={
          gerandoRelatorio
            ? "Consolidando validações, produtividade, distâncias e trabalho escravo no PDF."
            : "Verificando camadas ambientais, produtividade e validações na base."
        }
      />

      <PendenciasConsultaModal
        isOpen={
          !ocultarPendencias &&
          pendenciasModalAberto &&
          temContextoPendenteBoiNaLinha(pendenciasSalvas)
        }
        carEstadual={pendenciasSalvas?.car_estadual}
        carFederal={pendenciasSalvas?.car_federal}
        totalTrabalhoEscravo={pendenciasSalvas?.total_trabalho_escravo ?? 0}
        cpfsTrabalhoEscravo={cpfsPendencias}
        totalDistancia={pendenciasSalvas?.total_calculos_distancia ?? 0}
        calculosDistancia={calculosPendencias}
        origensDistancia={origensPendencias}
        carregando={ocupado || excluindoId !== null}
        onRetomar={() => void retomarPendencias()}
        onLimpar={() => void handleLimpar()}
      />

      <HistoricoConsultasModal
        isOpen={historicoAberto}
        itens={historicoItens}
        carregando={carregandoHistorico}
        onClose={fecharHistorico}
        onReconsultar={async (item) => {
          const temEst = Boolean((item.car_estadual || "").trim());
          const temFed = Boolean((item.car_federal || "").trim());
          reconsultandoRef.current = true;
          setCarEstadualTravado(temEst);
          setCarFederalTravado(temFed);
          try {
            await reconsultarItem(item);
          } finally {
            reconsultandoRef.current = false;
            setCarEstadualTravado(temEst);
            setCarFederalTravado(temFed);
          }
        }}
      />

      <Modal
        isOpen={Boolean(conjuntoInfoSelecionado)}
        title={conjuntoInfoSelecionado?.nome || "Sobre os resultados"}
        subtitle="Informações do conjunto consultado"
        size="md"
        onClose={fecharDescricaoConjunto}
        footer={
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={fecharDescricaoConjunto}
          >
            Fechar
          </Button>
        }
      >
        <p className={styles.textoDescricaoModal}>
          {conjuntoInfoSelecionado?.descricao || ""}
        </p>
      </Modal>

      <div className={styles.conteudoPrincipal}>
        <section className={styles.blocoBase}>
          <form
            id="form-boi-na-linha"
            onSubmit={handleSubmit}
            className={styles.gradeConsulta}
          >
            <Input
              id="bnl-car-estadual-input"
              name="bnl_car_estadual"
              label="CAR Estadual (imóvel do rebanho)"
              type="text"
              autoComplete="on"
              size="sm"
              maxLength={MAX_CAR_ESTADUAL}
              placeholder="CAR estadual da propriedade onde está o rebanho"
              value={carEstadual}
              disabled={ocupado}
              locked={carEstadualTravado}
              onChange={(e) => {
                setCarEstadualTravado(false);
                setCarEstadual(e.target.value);
              }}
              onClear={
                carEstadual.length > 0 && !ocupado
                  ? () => void handleLimpar()
                  : undefined
              }
              allowClearWhenDisabled={carEstadualTravado && !ocupado}
              clearLabel="Limpar e desbloquear CAR Estadual"
            />

            <Input
              id="bnl-car-federal-input"
              name="bnl_car_federal"
              label="CAR Federal (opcional se houver Estadual)"
              type="text"
              autoComplete="on"
              size="sm"
              maxLength={MAX_CAR_FEDERAL}
              placeholder="CAR federal do mesmo imóvel"
              value={carFederal}
              disabled={ocupado}
              locked={carFederalTravado}
              onChange={(e) => {
                setCarFederalTravado(false);
                setCarFederal(e.target.value);
              }}
              onClear={
                carFederal.length > 0 && !ocupado
                  ? () => void handleLimpar()
                  : undefined
              }
              allowClearWhenDisabled={carFederalTravado && !ocupado}
              clearLabel="Limpar e desbloquear CAR Federal"
            />

            <Input
              id="bnl-cnpjcpf-input"
              name="bnl_cnpjcpf"
              label="CPF ou CNPJ — Trabalho Escravo (opcional)"
              type="text"
              autoComplete="on"
              size="sm"
              maxLength={MAX_CNPJCPF_DIGITOS}
              placeholder="Digite CPF ou CNPJ"
              value={cnpjcpf}
              disabled={ocupado}
              onChange={(e) => setCnpjcpf(e.target.value)}
              onClear={
                cnpjcpf.length > 0 && !ocupado ? () => setCnpjcpf("") : undefined
              }
              clearLabel="Limpar CPF ou CNPJ"
            />

            {fazendasDestino.map((auxiliar, idx) => (
              <Input
                key={`auxiliar-${idx}`}
                id={`bnl-auxiliar-${idx + 1}-input`}
                name={`bnl_auxiliar_${idx + 1}`}
                label={`Propriedade Auxiliar ${idx + 1} (opcional)`}
                type="text"
                autoComplete="on"
                size="sm"
                maxLength={MAX_CAR_FEDERAL}
                placeholder="Digite o CAR da propriedade auxiliar"
                value={auxiliar}
                disabled={ocupado}
                onChange={(e) => atualizarDestino(idx, e.target.value)}
                onClear={
                  auxiliar.length > 0 && !ocupado
                    ? () => atualizarDestino(idx, "")
                    : undefined
                }
                clearLabel={`Limpar Propriedade Auxiliar ${idx + 1}`}
              />
            ))}
          </form>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultado}`}>
          {!buscou ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhuma consulta realizada ainda</strong>
              <span>
                Informe o CAR Estadual ou Federal do imóvel e clique em{" "}
                <strong>Consultar</strong> na barra inferior. Auxiliares e
                CPF/CNPJ são opcionais.
              </span>
            </div>
          ) : erro ? (
            <div className={styles.estadoGuia}>
              <strong>Falha na consulta</strong>
              <span>{erro}</span>
            </div>
          ) : !resultado ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum registro encontrado</strong>
              <span>
                Não foram encontrados registros para{" "}
                <strong>{resumoTermos || "os parâmetros informados"}</strong>.
              </span>
            </div>
          ) : (
            <>
              <div className={styles.resultadoTopo}>
                <span>
                  Resultados para <strong>{resumoTermos}</strong>
                </span>
                <div>
                  <strong>{resultado.total_registros} registro(s)</strong>
                  <span>
                    {resultado.aprovado_geral
                      ? " • APROVADO GERAL"
                      : " • RESTRIÇÃO DETECTADA"}
                  </span>
                </div>
              </div>

              {conjuntosCompletos.length === 0 ? (
                <div className={styles.estadoGuia}>
                  <strong>Nenhum registro encontrado</strong>
                  <span>
                    Não foram encontrados registros para{" "}
                    <strong>{resumoTermos || "os parâmetros informados"}</strong>.
                  </span>
                </div>
              ) : (
                <ConjuntosAccordion
                  conjuntos={conjuntosCompletos}
                  onAbrirDescricao={abrirDescricaoConjunto}
                />
              )}
            </>
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          <Button
            type="submit"
            form="form-boi-na-linha"
            variant="primary"
            size="sm"
            isLoading={carregando}
            loadingText="Consultando..."
            disabled={ocupado}
          >
            Consultar
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => void handleLimpar()}
            disabled={ocupado}
          >
            Limpar
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={abrirHistorico}
            isLoading={carregandoHistorico}
            loadingText="Abrindo..."
            disabled={ocupado}
          >
            <span className={styles.rotuloCompleto}>Últimas consultas</span>
            <span className={styles.rotuloCurto}>Últimas</span>
          </Button>
          {Boolean(resultado) && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => void gerarRelatorio()}
              isLoading={gerandoRelatorio}
              loadingText="Gerando PDF..."
              disabled={ocupado}
            >
              <span className={styles.rotuloCompleto}>Gerar relatório</span>
              <span className={styles.rotuloCurto}>Relatório</span>
            </Button>
          )}
        </div>
        <span className={styles.dicaBarra}>
          <span className={styles.iconeInfo} aria-hidden="true">
            i
          </span>
          {algumCarTravado
            ? "CAR consultado bloqueado • Clique no × do campo ou em Limpar para alterar"
            : "Origem = CAR informado • Após consultar, o CAR fica bloqueado até clicar em Limpar"}
        </span>
      </footer>
    </div>
  );
};