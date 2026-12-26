// frontend/src/features/trabalho_escravo/pages/TrabalhoEscravoPage.tsx
import React, { useEffect, useRef } from "react";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { HistoricoConsultasModal } from "../components/HistoricoConsultasModal";
import type { ItemHistoricoTrabalhoEscravo } from "../types";
import type { ConsultaPageReconsultaProps } from "../../auditoria/reconsulta";
import { MAX_CPF_CNPJ_LENGTH, useTrabalhoEscravo } from "../hooks";
import styles from "./TrabalhoEscravoPage.module.css";

export const TrabalhoEscravoPage: React.FC<ConsultaPageReconsultaProps> = ({
  reconsultaInicial = null,
  onReconsultaConsumida,
}) => {
  const {
    termo,
    setTermo,
    ultimoTermo,
    resultados,
    carregando,
    erro,
    buscou,
    consultar,
    limpar,
    avisarLimiteMaximo,
    historicoAberto,
    historicoItens,
    carregandoHistorico,
    abrirHistorico,
    fecharHistorico,
    reconsultarItem,
  } = useTrabalhoEscravo();
  const reconsultaAuditoriaRef = useRef<string | null>(null);
  const consultarRef = useRef(consultar);
  consultarRef.current = consultar;

  useEffect(() => {
    if (!reconsultaInicial || reconsultaInicial.modulo !== "trabalho_escravo") {
      return;
    }
    const chave = reconsultaInicial.cnpjcpf;
    if (!chave || reconsultaAuditoriaRef.current === chave) return;

    const timer = window.setTimeout(() => {
      if (reconsultaAuditoriaRef.current === chave) return;
      reconsultaAuditoriaRef.current = chave;
      void consultarRef.current(chave).finally(() => {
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
    await consultar(termo);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    const ehTeclaNumerica = /^[0-9]$/.test(e.key);
    const temSelecao =
      e.currentTarget.selectionStart !== null &&
      e.currentTarget.selectionEnd !== null &&
      e.currentTarget.selectionStart !== e.currentTarget.selectionEnd;

    if (
      ehTeclaNumerica &&
      !temSelecao &&
      termo.length >= MAX_CPF_CNPJ_LENGTH
    ) {
      avisarLimiteMaximo();
    }
  };

  const handleReconsultar = async (item: ItemHistoricoTrabalhoEscravo) => {
    if (!item.cnpjcpf || carregando) return;
    await reconsultarItem(item);
  };

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregando}
        title="Consultando base..."
        subtitle="Verificando registros de Trabalho Escravo para o CPF/CNPJ informado."
      />

      <HistoricoConsultasModal
        isOpen={historicoAberto}
        itens={historicoItens}
        carregando={carregandoHistorico}
        onClose={fecharHistorico}
        onReconsultar={handleReconsultar}
      />

      <div className={styles.conteudoPrincipal}>
        <section className={styles.blocoBase}>
          <form id="form-trabalho-escravo" onSubmit={handleSubmit}>
            <Input
              id="trabalho-escravo-cnpjcpf-input"
              name="trabalho_escravo_cnpjcpf"
              label="CPF ou CNPJ do fornecedor"
              type="text"
              inputMode="numeric"
              autoComplete="on"
              maxLength={MAX_CPF_CNPJ_LENGTH}
              size="sm"
              groupClassName={styles.campoInputWrap}
              placeholder="000.000.000-00 ou 00.000.000/0000-00"
              value={termo}
              disabled={carregando}
              onChange={(e) => setTermo(e.target.value)}
              onKeyDown={handleKeyDown}
              onClear={termo.length > 0 && !carregando ? limpar : undefined}
              clearLabel="Limpar CPF ou CNPJ"
              hint={
                <>
                  Dica: digite e pressione <strong>Enter</strong> para consultar.
                </>
              }
            />
          </form>
        </section>

        <section className={`${styles.blocoBase} ${styles.blocoResultadoTabela}`}>
          {!buscou ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhuma consulta realizada ainda</strong>
              <span>
                Preencha o CPF ou CNPJ acima e use o botão <strong>Consultar</strong> na
                barra inferior.
              </span>
            </div>
          ) : erro ? (
            <div className={styles.estadoGuia}>
              <strong>Falha na consulta</strong>
              <span>{erro}</span>
            </div>
          ) : resultados.length === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhum registro encontrado</strong>
              <span>
                Não há ocorrências na base para <strong>{ultimoTermo}</strong>.
              </span>
            </div>
          ) : (
            <>
              <div className={styles.resultadoTopo}>
                <span>
                  Resultados para <strong>{ultimoTermo}</strong>
                </span>
                <strong>{resultados.length} registro(s)</strong>
              </div>

              <div className={styles.tabelaWrap}>
                <table className={styles.tabela}>
                  <thead>
                    <tr>
                      <th>Ano Ação</th>
                      <th>UF</th>
                      <th>Empregador</th>
                      <th>CPF/CNPJ</th>
                      <th>Estabelecimento</th>
                      <th>Trabalhadores</th>
                      <th>CNAE</th>
                      <th>Decisão</th>
                      <th>Inclusão</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resultados.map((item, idx) => (
                      <tr
                        key={
                          item.id ??
                          `${item.cnpjcpf}-${item.ano_acao_fiscal}-${idx}`
                        }
                      >
                        <td>{item.ano_acao_fiscal}</td>
                        <td>{item.uf}</td>
                        <td>{item.empregador}</td>
                        <td>{item.cnpjcpf}</td>
                        <td>{item.estabelecimento}</td>
                        <td>{item.trabalhadores_envolvidos}</td>
                        <td>{item.cnae}</td>
                        <td>{item.decisao_procedencia}</td>
                        <td>{item.inclusao_cadastro}</td>
                      </tr>
                    ))}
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
            form="form-trabalho-escravo"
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
            onClick={limpar}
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
          Apenas 1 CPF ou CNPJ por consulta
        </span>
      </footer>
    </div>
  );
};