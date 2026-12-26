// frontend/src/features/analise_imovel_rural/pages/AnaliseImovelRuralPage.tsx
import React, { useEffect, useRef, useState } from "react";
import { Button } from "../../../components/ui/button/Button";
import { ConjuntosAccordion } from "../../../components/ui/conjuntos/ConjuntosAccordion";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Modal } from "../../../components/ui/modal/Modal";
import { useToastContext } from "../../../contexts/ToastContext";
import { HistoricoConsultasModal } from "../components/HistoricoConsultasModal";
import type { ConsultaPageReconsultaProps } from "../../auditoria/reconsulta";
import {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  useAnaliseImovelRural,
} from "../hooks";
import styles from "./AnaliseImovelRuralPage.module.css";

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

export const AnaliseImovelRuralPage: React.FC<ConsultaPageReconsultaProps> = ({
  reconsultaInicial = null,
  onReconsultaConsumida,
}) => {
  const { toastWarning } = useToastContext();

  const {
    carEstadual,
    setCarEstadual,
    carFederal,
    setCarFederal,
    ultimaConsulta,
    resultado,
    carregando,
    erro,
    buscou,
    consultar,
    limpar,
    conjuntoInfoSelecionado,
    abrirDescricaoConjunto,
    fecharDescricaoConjunto,
    historicoAberto,
    historicoItens,
    carregandoHistorico,
    abrirHistorico,
    fecharHistorico,
    reconsultarItem,
  } = useAnaliseImovelRural();

  const [carEstadualTravado, setCarEstadualTravado] = useState(false);
  const [carFederalTravado, setCarFederalTravado] = useState(false);
  const reconsultandoRef = useRef(false);
  const reconsultaAuditoriaRef = useRef<string | null>(null);
  const consultarRef = useRef(consultar);
  consultarRef.current = consultar;

  useEffect(() => {
    if (!resultado && !reconsultandoRef.current && !carregando) {
      setCarEstadualTravado(false);
      setCarFederalTravado(false);
    }
  }, [resultado, carregando]);

  useEffect(() => {
    if (!reconsultaInicial || reconsultaInicial.modulo !== "analise_imovel_rural") {
      return;
    }
    const chave = `${reconsultaInicial.carEstadual}|${reconsultaInicial.carFederal}`;
    if (reconsultaAuditoriaRef.current === chave) return;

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
    if (carregando) return;

    await consultar();

    const temEst = Boolean(carEstadual.trim());
    const temFed = Boolean(carFederal.trim());
    const combinado = (erro || "").trim();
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

      if (problemaCar) {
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

  const resumoTermos = [
    ultimaConsulta.carEstadual
      ? `CAR Estadual: ${ultimaConsulta.carEstadual}`
      : null,
    ultimaConsulta.carFederal
      ? `CAR Federal: ${ultimaConsulta.carFederal}`
      : null,
  ]
    .filter(Boolean)
    .join(" • ");

  const algumCarTravado = carEstadualTravado || carFederalTravado;

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregando}
        title="Consultando base ambiental..."
        subtitle="Verificando os conjuntos e tabelas do imóvel rural na base .gpkg."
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
            id="form-analise-imovel-rural"
            onSubmit={handleSubmit}
            className={styles.gradeConsulta}
          >
            <Input
              id="analise-car-estadual-input"
              name="analise_car_estadual"
              label="CAR Estadual"
              type="text"
              autoComplete="on"
              size="sm"
              maxLength={MAX_CAR_ESTADUAL}
              placeholder="Digite o CAR Estadual"
              value={carEstadual}
              disabled={carregando}
              locked={carEstadualTravado}
              onChange={(e) => {
                setCarEstadualTravado(false);
                setCarEstadual(e.target.value);
              }}
              onClear={
                carEstadual.length > 0 && !carregando
                  ? () => void handleLimpar()
                  : undefined
              }
              allowClearWhenDisabled={carEstadualTravado && !carregando}
              clearLabel="Limpar e desbloquear CAR Estadual"
            />

            <Input
              id="analise-car-federal-input"
              name="analise_car_federal"
              label="CAR Federal"
              type="text"
              autoComplete="on"
              size="sm"
              maxLength={MAX_CAR_FEDERAL}
              placeholder="Digite o CAR Federal"
              value={carFederal}
              disabled={carregando}
              locked={carFederalTravado}
              onChange={(e) => {
                setCarFederalTravado(false);
                setCarFederal(e.target.value);
              }}
              onClear={
                carFederal.length > 0 && !carregando
                  ? () => void handleLimpar()
                  : undefined
              }
              allowClearWhenDisabled={carFederalTravado && !carregando}
              clearLabel="Limpar e desbloquear CAR Federal"
            />
          </form>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultado}`}>
          {!buscou ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhuma consulta realizada ainda</strong>
              <span>
                Preencha o CAR Estadual ou o CAR Federal acima e clique em{" "}
                <strong>Consultar</strong> na barra inferior.
              </span>
            </div>
          ) : erro ? (
            <div className={styles.estadoGuia}>
              <strong>Falha na consulta</strong>
              <span>{erro}</span>
            </div>
          ) : !resultado || resultado.total_registros === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum registro encontrado</strong>
              <span>
                Não foram encontrados registros ambientais para{" "}
                <strong>{resumoTermos || "os códigos informados"}</strong>.
              </span>
            </div>
          ) : (
            <>
              <div className={styles.resultadoTopo}>
                <span>
                  Resultados para <strong>{resumoTermos}</strong>
                </span>
                <strong>{resultado.total_registros} registro(s)</strong>
              </div>

              <ConjuntosAccordion
                conjuntos={resultado.conjuntos}
                onAbrirDescricao={abrirDescricaoConjunto}
              />
            </>
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          <Button
            type="submit"
            form="form-analise-imovel-rural"
            variant="primary"
            size="sm"
            isLoading={carregando}
            loadingText="Consultando..."
            disabled={carregando}
          >
            Consultar
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => void handleLimpar()}
            disabled={carregando}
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
            disabled={carregando}
          >
            <span className={styles.rotuloCompleto}>Últimas consultas</span>
            <span className={styles.rotuloCurto}>Últimas</span>
          </Button>
        </div>
        <span className={styles.dicaBarra}>
          <span className={styles.iconeInfo} aria-hidden="true">
            i
          </span>
          {algumCarTravado
            ? "CAR bloqueado • Clique no × do campo ou em Limpar para alterar"
            : "Ambos os CARs devem ser do mesmo imóvel • Após consultar, o CAR fica bloqueado até Limpar"}
        </span>
      </footer>
    </div>
  );
};