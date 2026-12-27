// frontend/src/features/importar_banco/pages/ImportarBancoPage.tsx
import React, { useEffect, useRef } from "react";
import {
  Calendar,
  CheckCircle2,
  Database,
  Eye,
  FileUp,
  Pencil,
  ShieldCheck,
} from "lucide-react";
import { AcoesLinha } from "../../../components/ui/acoes-linha/AcoesLinha";
import { Button } from "../../../components/ui/button/Button";
import { Input } from "../../../components/ui/input/Input";
import { LoadingModal } from "../../../components/ui/loading/LoadingModal";
import { Select } from "../../../components/ui/select/Select";
import { useToastContext } from "../../../contexts/ToastContext";
import { DetalheAtualizacaoModal } from "../components/DetalheAtualizacaoModal";
import { EditarDataBaseModal } from "../components/EditarDataBaseModal";
import { InspecaoBancoModal } from "../components/InspecaoBancoModal";
import { ProgressoImportacaoModal } from "../components/ProgressoImportacaoModal";
import {
  formatarBytes,
  formatarOrigemRotulo,
  useImportarBanco,
} from "../hooks";
import styles from "./ImportarBancoPage.module.css";

export const ImportarBancoPage: React.FC = () => {
  const { toastSuccess, toastError } = useToastContext();
  const inputFileRef = useRef<HTMLInputElement | null>(null);

  const {
    baseAtiva,
    historico,
    filtroOrigem,
    setFiltroOrigem,
    busca,
    setBusca,
    arquivoSelecionado,
    selecionarArquivo,
    carregandoInicial,
    atualizandoLista,
    inspecionando,
    inspecionandoAtiva,
    confirmando,
    salvandoData,
    progresso,
    cancelandoProcesso,
    contextoInspecao,
    modalEditarDataAberto,
    setModalEditarDataAberto,
    registroDetalhe,
    setRegistroDetalhe,
    erro,
    feedback,
    limparMensagens,
    analisarArquivoSelecionado,
    validarBaseAtiva,
    confirmarImportacao,
    cancelarProcesso,
    cancelarInspecao,
    salvarDataManual,
    limparFiltros,
    recarregar,
  } = useImportarBanco();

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

  const ocupado =
    carregandoInicial ||
    inspecionando ||
    inspecionandoAtiva ||
    confirmando ||
    salvandoData;

  const progressoReal = inspecionando || inspecionandoAtiva || confirmando;
  const carregandoLeve = carregandoInicial || salvandoData;
  const tituloLoading = salvandoData
    ? "Atualizando data da base..."
    : "Carregando controle da base...";
  const subtituloLoading = "Aguarde enquanto o servidor processa a operação.";

  const abrirSeletorArquivo = () => {
    if (ocupado) return;
    inputFileRef.current?.click();
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    selecionarArquivo(file);
    e.target.value = "";
  };

  return (
    <div className={styles.telaShell}>
      <LoadingModal
        isOpen={carregandoLeve && !progressoReal}
        title={tituloLoading}
        subtitle={subtituloLoading}
        chave="banco:painel"
      />

      <ProgressoImportacaoModal
        isOpen={progressoReal}
        modo={
          confirmando ? "ativacao" : inspecionandoAtiva ? "ativa" : "inspecao"
        }
        progresso={progresso}
        cancelando={cancelandoProcesso}
        onCancelar={() => void cancelarProcesso()}
      />

      <div className={styles.conteudoPrincipal}>
        <section className={`${styles.blocoBase} ${styles.painelTopo}`}>
          <div className={styles.cardsStatusGrid}>
            <div className={styles.statusCard}>
              <div className={styles.statusCardInfo}>
                <span className={styles.statusIcone} aria-hidden="true">
                  <Database size={18} strokeWidth={1.75} />
                </span>
                <div className={styles.statusTextos}>
                  <span className={styles.statusRotulo}>Base .gpkg Ativa</span>
                  <span
                    className={styles.statusValor}
                    title={baseAtiva?.arquivo || "Nenhum arquivo .gpkg encontrado"}
                  >
                    {baseAtiva?.arquivo || "Não configurada"}
                  </span>
                  <span className={styles.statusSub}>
                    {baseAtiva?.disponivel
                      ? formatarBytes(baseAtiva.tamanho_bytes)
                      : "Envie um arquivo abaixo"}
                  </span>
                </div>
              </div>
              <span
                className={`${styles.badge} ${styles.badgeComPonto} ${
                  baseAtiva?.disponivel ? styles.badgeAtivo : styles.badgeErro
                }`}
              >
                {baseAtiva?.disponivel ? "Ativa" : "Ausente"}
              </span>
            </div>

            <div className={styles.statusCard}>
              <div className={styles.statusCardInfo}>
                <span className={styles.statusIcone} aria-hidden="true">
                  <Calendar size={18} strokeWidth={1.75} />
                </span>
                <div className={styles.statusTextos}>
                  <span className={styles.statusRotulo}>
                    Última Atualização
                  </span>
                  <span className={styles.statusValor}>
                    {baseAtiva?.data_atualizacao_br || "—"}
                  </span>
                  <span className={styles.statusSub}>
                    {baseAtiva?.origem_atualizacao
                      ? `Origem: ${formatarOrigemRotulo(
                          baseAtiva.origem_atualizacao
                        )}`
                      : "Sem registro"}
                  </span>
                </div>
              </div>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                iconOnly
                title="Alterar data manualmente"
                aria-label="Alterar data manualmente"
                disabled={ocupado || !baseAtiva?.disponivel}
                onClick={() => setModalEditarDataAberto(true)}
              >
                <Pencil size={14} strokeWidth={1.75} />
              </Button>
            </div>

            <div className={styles.statusCard}>
              <div className={styles.statusCardInfo}>
                <span className={styles.statusIcone} aria-hidden="true">
                  <ShieldCheck size={18} strokeWidth={1.75} />
                </span>
                <div className={styles.statusTextos}>
                  <span className={styles.statusRotulo}>
                    Integridade dos Módulos
                  </span>
                  <span className={styles.statusValor}>
                    {baseAtiva?.registro_controle
                      ? `${baseAtiva.registro_controle.total_tabelas} tabelas`
                      : "Verificar schema"}
                  </span>
                  <span className={styles.statusSub}>
                    {baseAtiva?.registro_controle
                      ? `${baseAtiva.registro_controle.total_avisos} aviso(s) na última carga`
                      : "Primi, Boi na Linha e Análise"}
                  </span>
                </div>
              </div>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado || !baseAtiva?.disponivel}
                onClick={() => void validarBaseAtiva()}
              >
                Validar
              </Button>
            </div>
          </div>

          <div
            className={`${styles.uploadBar} ${
              arquivoSelecionado ? styles.uploadBarComArquivo : ""
            }`}
          >
            <input
              ref={inputFileRef}
              type="file"
              accept=".gpkg,.sqlite,.zip"
              className={styles.inputArquivoOculto}
              onChange={handleFileChange}
            />

            <div className={styles.uploadInfo}>
              <span className={styles.statusIcone} aria-hidden="true">
                {arquivoSelecionado ? (
                  <CheckCircle2 size={18} strokeWidth={1.75} />
                ) : (
                  <FileUp size={18} strokeWidth={1.75} />
                )}
              </span>
              <div className={styles.uploadTextoWrap}>
                <span
                  className={styles.uploadTitulo}
                  title={arquivoSelecionado?.name || undefined}
                >
                  {arquivoSelecionado
                    ? arquivoSelecionado.name
                    : "Atualizar Base Geoespacial (.gpkg, .sqlite ou .zip)"}
                </span>
                <span className={styles.uploadSub}>
                  {arquivoSelecionado
                    ? `${formatarBytes(
                        arquivoSelecionado.size
                      )} • Pronto para inspeção de tabelas e colunas antes da troca.`
                    : "O arquivo passa por staging e validação de schema antes de substituir a base atual."}
                </span>
              </div>
            </div>

            <div className={styles.uploadAcoes}>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={ocupado}
                onClick={abrirSeletorArquivo}
              >
                {arquivoSelecionado ? "Trocar arquivo" : "Escolher arquivo"}
              </Button>

              {arquivoSelecionado && (
                <>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    disabled={ocupado}
                    onClick={() => selecionarArquivo(null)}
                  >
                    Limpar
                  </Button>
                  <Button
                    type="button"
                    variant="primary"
                    size="sm"
                    isLoading={inspecionando}
                    loadingText="Analisando..."
                    disabled={ocupado}
                    onClick={() => void analisarArquivoSelecionado()}
                  >
                    Analisar e importar
                  </Button>
                </>
              )}
            </div>
          </div>
        </section>

        <section className={styles.blocoBase}>
          <form
            className={styles.filtersRow}
            onSubmit={(e) => {
              e.preventDefault();
              recarregar();
            }}
          >
            <Select
              id="filtro-origem-banco"
              label="Origem"
              size="sm"
              groupClassName={styles.fieldGroup}
              value={filtroOrigem}
              disabled={ocupado}
              onChange={(e) => setFiltroOrigem(e.target.value)}
            >
              <option value="">Todas as origens</option>
              <option value="manual">Manual</option>
              <option value="automatico">Automático</option>
              <option value="ajuste_data">Ajuste manual</option>
            </Select>

            <Input
              id="busca-historico-banco"
              name="busca_historico_banco"
              label="Buscar no histórico"
              type="text"
              size="sm"
              groupClassName={styles.grow}
              placeholder="Arquivo, responsável ou observação..."
              value={busca}
              disabled={ocupado}
              onChange={(e) => setBusca(e.target.value)}
              onClear={busca && !ocupado ? () => setBusca("") : undefined}
              clearLabel="Limpar busca"
            />

            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={ocupado || (!filtroOrigem && !busca)}
              onClick={limparFiltros}
            >
              Limpar filtros
            </Button>
          </form>
        </section>

        <section
          className={`${styles.blocoBase} ${styles.blocoResultadoTabela}`}
        >
          {!carregandoInicial && historico.length === 0 ? (
            <div className={styles.estadoGuia}>
              <strong>Nenhuma atualização registrada ainda</strong>
              <span>
                Envie uma base GeoPackage acima ou valide a base ativa para
                registrar o histórico.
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
                    <th>Data da Base</th>
                    <th>Arquivo</th>
                    <th>Tamanho</th>
                    <th>Origem</th>
                    <th>Status</th>
                    <th>Avisos</th>
                    <th>Responsável</th>
                    <th>Registrado em</th>
                    <th className={styles.colActions}>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {historico.map((item) => (
                    <tr
                      key={item.id}
                      className={!item.ativo ? styles.linhaInativa : undefined}
                    >
                      <td className={styles.mono}>
                        {item.data_referencia_br}
                      </td>
                      <td>
                        <span
                          className={`${styles.textoTruncado} ${styles.textoTruncadoLargo}`}
                          title={item.arquivo_nome}
                        >
                          {item.arquivo_nome}
                        </span>
                      </td>
                      <td>{item.tamanho_formatado}</td>
                      <td>
                        <span
                          className={`${styles.badge} ${styles.badgeOrigem}`}
                        >
                          {formatarOrigemRotulo(item.origem)}
                        </span>
                      </td>
                      <td>
                        <span
                          className={`${styles.badge} ${
                            styles.badgeComPonto
                          } ${
                            item.ativo
                              ? styles.badgeAtivo
                              : styles.badgeHistorico
                          }`}
                        >
                          {item.ativo ? "Ativa" : "Histórico"}
                        </span>
                      </td>
                      <td>
                        <span
                          className={`${styles.badge} ${
                            item.total_avisos > 0
                              ? styles.badgeAviso
                              : styles.badgeAtivo
                          }`}
                        >
                          {item.total_avisos > 0
                            ? `${item.total_avisos} aviso(s)`
                            : "Sem avisos"}
                        </span>
                      </td>
                      <td>
                        <span
                          className={styles.textoTruncado}
                          title={item.usuario_nome}
                        >
                          {item.usuario_nome}
                        </span>
                      </td>
                      <td className={styles.mono}>{item.criado_em}</td>
                      <td className={styles.colActions}>
                        <AcoesLinha
                          rotulo={`Ações de ${item.arquivo_nome}`}
                          acoes={[
                            {
                              chave: "detalhe",
                              rotulo: "Ver detalhes",
                              icone: <Eye size={14} strokeWidth={1.75} />,
                              disabled: ocupado,
                              title: "Ver resumo do pipeline e avisos",
                              ariaLabel: `Ver detalhes de ${item.arquivo_nome}`,
                              onClick: () => setRegistroDetalhe(item),
                            },
                          ]}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <footer className={styles.barraAcoesTela}>
        <div className={styles.botoesAcao}>
          <Button
            type="button"
            variant="primary"
            size="sm"
            disabled={ocupado}
            onClick={abrirSeletorArquivo}
          >
            <span className={styles.rotuloCompleto}>Selecionar nova base</span>
            <span className={styles.rotuloCurto}>Nova base</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={ocupado || !baseAtiva?.disponivel}
            onClick={() => void validarBaseAtiva()}
          >
            <span className={styles.rotuloCompleto}>Validar base ativa</span>
            <span className={styles.rotuloCurto}>Validar</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={ocupado || !baseAtiva?.disponivel}
            onClick={() => setModalEditarDataAberto(true)}
          >
            <span className={styles.rotuloCompleto}>Editar data</span>
            <span className={styles.rotuloCurto}>Data</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            disabled={ocupado || atualizandoLista}
            onClick={recarregar}
          >
            Atualizar
          </Button>
        </div>
        <span className={styles.dicaBarraPilula}>
          {historico.length}{" "}
          {historico.length === 1
            ? "registro de atualização"
            : "registros de atualização"}
        </span>
      </footer>

      <InspecaoBancoModal
        contexto={confirmando ? null : contextoInspecao}
        confirmando={confirmando}
        onCancelar={() => void cancelarInspecao()}
        onConfirmar={(params) => void confirmarImportacao(params)}
      />

      <EditarDataBaseModal
        isOpen={modalEditarDataAberto}
        dataAtualIso={baseAtiva?.data_atualizacao_iso || ""}
        observacaoAtual={baseAtiva?.observacao || ""}
        salvando={salvandoData}
        onFechar={() => setModalEditarDataAberto(false)}
        onSalvar={(params) => void salvarDataManual(params)}
      />

      <DetalheAtualizacaoModal
        registro={registroDetalhe}
        onFechar={() => setRegistroDetalhe(null)}
      />
    </div>
  );
};

export default ImportarBancoPage;