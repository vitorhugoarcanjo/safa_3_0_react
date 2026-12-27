// frontend/src/features/importar_banco/hooks.ts
import { useCallback, useEffect, useRef, useState } from "react";
import {
  atualizarDataBaseManual,
  buscarPainelBanco,
  buscarProgressoImportacao,
  abortarUploadInspecao,
  cancelarProcessoImportacao,
  cancelarStagingBanco,
  confirmarImportacaoBanco,
  criarProgressId,
  inspecionarBaseAtiva,
  inspecionarUploadBanco,
} from "./api";
import type {
  BaseAtivaInfo,
  InspecaoSchemaPayload,
  ProgressoImportacao,
  RegistroControleBase,
} from "./types";

export interface ContextoInspecaoModal {
  modo: "upload" | "ativa";
  jobId?: string;
  arquivoOriginal: string;
  inspecao: InspecaoSchemaPayload;
}

const DEBOUNCE_BUSCA_MS = 300;
const EXTENSOES_PERMITIDAS = [".gpkg", ".sqlite", ".zip"];

/** Data local no formato YYYY-MM-DD, sem deslocar o dia pelo fuso UTC. */
export function dataLocalIso(data: Date = new Date()): string {
  const ano = data.getFullYear();
  const mes = String(data.getMonth() + 1).padStart(2, "0");
  const dia = String(data.getDate()).padStart(2, "0");
  return `${ano}-${mes}-${dia}`;
}

export function formatarBytes(bytes: number): string {
  if (!bytes || bytes <= 0) return "0 B";
  const unidades = ["B", "KB", "MB", "GB", "TB"];
  let valor = bytes;
  let idx = 0;
  while (valor >= 1024 && idx < unidades.length - 1) {
    valor /= 1024;
    idx += 1;
  }
  return idx === 0 ? `${valor} B` : `${valor.toFixed(2)} ${unidades[idx]}`;
}

export function formatarOrigemRotulo(origem: string): string {
  const norm = (origem || "").toLowerCase();
  if (norm === "automatico") return "Automático";
  if (norm === "ajuste_data") return "Ajuste manual";
  if (norm === "manual") return "Manual";
  if (norm.startsWith("controle_sistema:")) {
    return formatarOrigemRotulo(norm.split(":")[1] || "manual");
  }
  if (norm === "nome_arquivo") return "Nome do arquivo";
  if (norm === "arquivo_mtime") return "Data do arquivo";
  return origem || "—";
}

export function useImportarBanco() {
  const [baseAtiva, setBaseAtiva] = useState<BaseAtivaInfo | null>(null);
  const [historico, setHistorico] = useState<RegistroControleBase[]>([]);

  const [filtroOrigem, setFiltroOrigem] = useState<string>("");
  const [busca, setBusca] = useState<string>("");

  const [arquivoSelecionado, setArquivoSelecionado] = useState<File | null>(
    null
  );
  const [carregandoInicial, setCarregandoInicial] = useState<boolean>(true);
  const [atualizandoLista, setAtualizandoLista] = useState<boolean>(false);
  const [inspecionando, setInspecionando] = useState<boolean>(false);
  const [inspecionandoAtiva, setInspecionandoAtiva] = useState<boolean>(false);
  const [confirmando, setConfirmando] = useState<boolean>(false);
  const [salvandoData, setSalvandoData] = useState<boolean>(false);
  const [progresso, setProgresso] = useState<ProgressoImportacao | null>(null);
  const [cancelandoProcesso, setCancelandoProcesso] = useState<boolean>(false);
  const progressoIdRef = useRef<string | null>(null);

  const [contextoInspecao, setContextoInspecao] =
    useState<ContextoInspecaoModal | null>(null);
  const [modalEditarDataAberto, setModalEditarDataAberto] =
    useState<boolean>(false);
  const [registroDetalhe, setRegistroDetalhe] =
    useState<RegistroControleBase | null>(null);

  const [erro, setErro] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const requestSeqRef = useRef<number>(0);
  const abortPainelRef = useRef<AbortController | null>(null);
  const primeiraCargaRef = useRef<boolean>(true);
  const pollProgressoRef = useRef<number | null>(null);

  const pararPollProgresso = useCallback(() => {
    if (pollProgressoRef.current !== null) {
      window.clearInterval(pollProgressoRef.current);
      pollProgressoRef.current = null;
    }
  }, []);

  const aplicarProgresso = useCallback((proximo: ProgressoImportacao) => {
    setProgresso((atual) => {
      if (atual && proximo.percentual + 0.4 < atual.percentual && !proximo.concluido) {
        return atual;
      }
      return proximo;
    });
  }, []);

  const iniciarPollProgresso = useCallback(
    (progressId: string) => {
      pararPollProgresso();
      const consultar = async () => {
        try {
          const atual = await buscarProgressoImportacao(progressId);
          if (atual.etapa !== "aguardando") {
            aplicarProgresso(atual);
          }
        } catch {
          // A consulta de progresso não deve interromper o envio ou a ativação.
        }
      };
      void consultar();
      pollProgressoRef.current = window.setInterval(() => {
        void consultar();
      }, 400);
    },
    [aplicarProgresso, pararPollProgresso]
  );

  const limparMensagens = useCallback(() => {
    setErro(null);
    setFeedback(null);
  }, []);

  const carregarPainel = useCallback(
    async (origemAtual: string, buscaAtual: string) => {
      const seq = ++requestSeqRef.current;
      abortPainelRef.current?.abort();
      const controller = new AbortController();
      abortPainelRef.current = controller;

      if (primeiraCargaRef.current) {
        setCarregandoInicial(true);
      } else {
        setAtualizandoLista(true);
      }

      try {
        const dados = await buscarPainelBanco(
          { origem: origemAtual, busca: buscaAtual.trim() },
          controller.signal
        );
        if (seq !== requestSeqRef.current) return;

        setBaseAtiva(dados.base_ativa);
        setHistorico(dados.historico);
        primeiraCargaRef.current = false;
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (seq !== requestSeqRef.current) return;
        setErro(
          err instanceof Error
            ? err.message
            : "Erro ao carregar dados da base GeoPackage."
        );
      } finally {
        if (seq === requestSeqRef.current) {
          setCarregandoInicial(false);
          setAtualizandoLista(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    const timer = window.setTimeout(
      () => {
        void carregarPainel(filtroOrigem, busca);
      },
      primeiraCargaRef.current ? 0 : DEBOUNCE_BUSCA_MS
    );

    return () => {
      window.clearTimeout(timer);
    };
  }, [filtroOrigem, busca, carregarPainel]);

  useEffect(() => {
    return () => {
      abortPainelRef.current?.abort();
      pararPollProgresso();
    };
  }, [pararPollProgresso]);

  const selecionarArquivo = useCallback((arquivo: File | null) => {
    if (!arquivo) {
      setArquivoSelecionado(null);
      return;
    }

    const nomeLower = arquivo.name.toLowerCase();
    const valido = EXTENSOES_PERMITIDAS.some((ext) => nomeLower.endsWith(ext));
    if (!valido) {
      setErro("Formato inválido. Selecione um arquivo .gpkg, .sqlite ou .zip.");
      return;
    }

    setErro(null);
    setArquivoSelecionado(arquivo);
  }, []);

  const analisarArquivoSelecionado = useCallback(async () => {
    if (!arquivoSelecionado) {
      setErro("Selecione um arquivo .gpkg, .sqlite ou .zip antes de analisar.");
      return;
    }

    limparMensagens();
    const progressId = criarProgressId();
    progressoIdRef.current = progressId;
    setProgresso({
      etapa: "envio",
      titulo: "Enviando a base",
      detalhe: `Preparando o envio de ${formatarBytes(arquivoSelecionado.size)}`,
      percentual: 0,
      concluido: false,
      erro: null,
    });
    setInspecionando(true);
    iniciarPollProgresso(progressId);
    try {
      const res = await inspecionarUploadBanco(
        arquivoSelecionado,
        progressId,
        (carregado, total) => {
          const percentual = total > 0 ? Math.min(78, (carregado / total) * 78) : 0;
          aplicarProgresso({
            etapa: "envio",
            titulo: "Enviando a base",
            detalhe: `${formatarBytes(carregado)} de ${formatarBytes(total)}`,
            percentual,
            concluido: false,
            erro: null,
          });
        }
      );
      setContextoInspecao({
        modo: "upload",
        jobId: res.data.job_id,
        arquivoOriginal: res.data.arquivo_original,
        inspecao: res.data.inspecao,
      });
    } catch (err) {
      setErro(
        err instanceof Error
          ? err.message
          : "Falha ao analisar o arquivo enviado."
      );
    } finally {
      pararPollProgresso();
      progressoIdRef.current = null;
      setCancelandoProcesso(false);
      setInspecionando(false);
      setProgresso(null);
    }
  }, [
    aplicarProgresso,
    arquivoSelecionado,
    iniciarPollProgresso,
    limparMensagens,
    pararPollProgresso,
  ]);

  const validarBaseAtiva = useCallback(async () => {
    limparMensagens();
    const progressId = criarProgressId();
    progressoIdRef.current = progressId;
    setProgresso({
      etapa: "schema",
      titulo: "Validando a base ativa",
      detalhe: "Lendo tabelas e colunas da base em produção",
      percentual: 2,
      concluido: false,
      erro: null,
    });
    setInspecionandoAtiva(true);
    iniciarPollProgresso(progressId);
    try {
      const res = await inspecionarBaseAtiva(progressId);
      setContextoInspecao({
        modo: "ativa",
        arquivoOriginal: res.data.arquivo,
        inspecao: res.data.inspecao,
      });
    } catch (err) {
      setErro(
        err instanceof Error
          ? err.message
          : "Não foi possível validar a base ativa."
      );
    } finally {
      pararPollProgresso();
      progressoIdRef.current = null;
      setCancelandoProcesso(false);
      setInspecionandoAtiva(false);
      setProgresso(null);
    }
  }, [iniciarPollProgresso, limparMensagens, pararPollProgresso]);

  const confirmarImportacao = useCallback(
    async (params: {
      aceitarAvisos: boolean;
      observacao: string;
      dataReferencia: string;
    }) => {
      if (!contextoInspecao?.jobId) return;

      limparMensagens();
      setProgresso({
        etapa: "indices",
        titulo: "Preparando a nova base",
        detalhe: "A base em produção ainda não foi trocada",
        percentual: 1,
        concluido: false,
        erro: null,
      });
      setConfirmando(true);
      progressoIdRef.current = contextoInspecao.jobId;
      iniciarPollProgresso(contextoInspecao.jobId);
      try {
        const res = await confirmarImportacaoBanco({
          job_id: contextoInspecao.jobId,
          aceitar_avisos: params.aceitarAvisos,
          observacao: params.observacao.trim() || undefined,
          data_referencia: params.dataReferencia.trim() || undefined,
        });

        setContextoInspecao(null);
        setArquivoSelecionado(null);
        setFeedback(
          res.message || "Base GeoPackage importada e ativada com sucesso."
        );
        await carregarPainel(filtroOrigem, busca);
      } catch (err) {
        setErro(
          err instanceof Error
            ? err.message
            : "Erro ao processar e ativar o novo banco."
        );
      } finally {
        pararPollProgresso();
        progressoIdRef.current = null;
        setCancelandoProcesso(false);
        setConfirmando(false);
        setProgresso(null);
      }
    },
    [
      busca,
      carregarPainel,
      contextoInspecao,
      filtroOrigem,
      iniciarPollProgresso,
      limparMensagens,
      pararPollProgresso,
    ]
  );

  const cancelarProcesso = useCallback(async () => {
    const progressId = progressoIdRef.current;
    if (!progressId || cancelandoProcesso) return;
    setCancelandoProcesso(true);
    abortarUploadInspecao();
    try {
      await cancelarProcessoImportacao(progressId);
    } catch (err) {
      setCancelandoProcesso(false);
      setErro(
        err instanceof Error
          ? err.message
          : "Não foi possível cancelar o processo."
      );
    }
  }, [cancelandoProcesso]);

  const cancelarInspecao = useCallback(async () => {
    if (!contextoInspecao) return;

    if (contextoInspecao.modo === "ativa" || !contextoInspecao.jobId) {
      setContextoInspecao(null);
      return;
    }

    const jobId = contextoInspecao.jobId;
    setContextoInspecao(null);

    try {
      const msg = await cancelarStagingBanco(jobId);
      setFeedback(msg);
    } catch (err) {
      setErro(
        err instanceof Error ? err.message : "Erro ao descartar arquivo temporário."
      );
    }
  }, [contextoInspecao]);

  const salvarDataManual = useCallback(
    async (params: { dataReferencia: string; observacao: string }) => {
      limparMensagens();
      setSalvandoData(true);
      try {
        const res = await atualizarDataBaseManual({
          data_referencia: params.dataReferencia,
          observacao: params.observacao,
        });
        setModalEditarDataAberto(false);
        setFeedback(
          res.message || "Data da última atualização alterada com sucesso."
        );
        await carregarPainel(filtroOrigem, busca);
      } catch (err) {
        setErro(
          err instanceof Error
            ? err.message
            : "Erro ao atualizar data de referência."
        );
      } finally {
        setSalvandoData(false);
      }
    },
    [busca, carregarPainel, filtroOrigem, limparMensagens]
  );

  const limparFiltros = useCallback(() => {
    setFiltroOrigem("");
    setBusca("");
  }, []);

  const recarregar = useCallback(() => {
    void carregarPainel(filtroOrigem, busca);
  }, [busca, carregarPainel, filtroOrigem]);

  return {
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
  };
}