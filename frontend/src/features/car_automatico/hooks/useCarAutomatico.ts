// frontend/src/features/car_automatico/hooks/useCarAutomatico.ts
import { useCallback, useEffect, useRef, useState } from "react";
import {
  alternarAtivoCarApi,
  alternarLoteCarsApi,
  atualizarCarApi,
  criarCarApi,
  enviarLoteCarsApi,
  enviarManualCarApi,
  excluirCarApi,
  excluirLoteCarsApi,
  importarLoteCarsApi,
  listarCarsApi,
} from "../api/carAutomaticoApi";
import type {
  CarAutomaticoFormPayload,
  CarAutomaticoItem,
  ListarCarsParams,
} from "../types";

export type CampoConsultaCar =
  | "consultar_tela_3"
  | "consultar_primi"
  | "consultar_monitoramento";

export interface RecarregarCarsOpcoes {
  inicial?: boolean;
  overrides?: Partial<ListarCarsParams>;
}

const isAtivoFlag = (valor: unknown): boolean =>
  valor === true || Number(valor) === 1;

export function useCarAutomatico() {
  const [cars, setCars] = useState<CarAutomaticoItem[]>([]);
  const [busca, setBusca] = useState<string>("");
  const [filtroStatus, setFiltroStatus] = useState<string>("ativo");
  const [filtroStatusEnvio, setFiltroStatusEnvio] = useState<string>("");

  const [carregandoInicial, setCarregandoInicial] = useState<boolean>(true);
  const [atualizandoLista, setAtualizandoLista] = useState<boolean>(false);
  const [salvando, setSalvando] = useState<boolean>(false);
  const [processandoLote, setProcessandoLote] = useState<boolean>(false);

  const [erro, setErro] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const filtrosRef = useRef({
    busca: "",
    status: "ativo",
    statusEnvio: "",
  });
  filtrosRef.current = {
    busca,
    status: filtroStatus,
    statusEnvio: filtroStatusEnvio,
  };

  const abortControllerRef = useRef<AbortController | null>(null);
  const debounceRef = useRef<number | null>(null);
  const primeiraCargaRef = useRef<boolean>(true);

  const limparMensagens = useCallback(() => {
    setErro(null);
    setFeedback(null);
  }, []);

  const recarregar = useCallback(async (opcoes: RecarregarCarsOpcoes = {}) => {
    const inicial = opcoes.inicial ?? false;
    const atual = filtrosRef.current;

    const params: ListarCarsParams = {
      busca: opcoes.overrides?.busca ?? atual.busca,
      status: opcoes.overrides?.status ?? atual.status,
      statusEnvio: opcoes.overrides?.statusEnvio ?? atual.statusEnvio,
    };

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const controller = new AbortController();
    abortControllerRef.current = controller;

    if (inicial) {
      setCarregandoInicial(true);
    } else {
      setAtualizandoLista(true);
    }
    setErro(null);

    try {
      const lista = await listarCarsApi(params, controller.signal);
      if (controller.signal.aborted) return;
      setCars(lista);
    } catch (err) {
      if (controller.signal.aborted) return;
      if (err instanceof DOMException && err.name === "AbortError") return;
      const msg =
        err instanceof Error ? err.message : "Erro ao carregar registros de CAR.";
      setErro(msg);
    } finally {
      if (!controller.signal.aborted) {
        setCarregandoInicial(false);
        setAtualizandoLista(false);
      }
    }
  }, []);

  useEffect(() => {
    if (primeiraCargaRef.current) {
      primeiraCargaRef.current = false;
      void recarregar({ inicial: true });
      return;
    }

    if (debounceRef.current) {
      window.clearTimeout(debounceRef.current);
    }

    debounceRef.current = window.setTimeout(() => {
      void recarregar({ inicial: false });
    }, 220);

    return () => {
      if (debounceRef.current) {
        window.clearTimeout(debounceRef.current);
      }
    };
  }, [busca, filtroStatus, filtroStatusEnvio, recarregar]);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      if (debounceRef.current) {
        window.clearTimeout(debounceRef.current);
      }
    };
  }, []);

  const alterarBusca = useCallback((valor: string) => {
    setBusca(valor);
  }, []);

  const alterarFiltroStatus = useCallback((valor: string) => {
    setFiltroStatus(valor);
  }, []);

  const alterarFiltroStatusEnvio = useCallback((valor: string) => {
    setFiltroStatusEnvio(valor);
  }, []);

  const limparFiltros = useCallback(() => {
    setBusca("");
    setFiltroStatus("ativo");
    setFiltroStatusEnvio("");
    void recarregar({
      inicial: false,
      overrides: {
        busca: "",
        status: "ativo",
        statusEnvio: "",
      },
    });
  }, [recarregar]);

  const salvarNovo = useCallback(
    async (payload: CarAutomaticoFormPayload): Promise<boolean> => {
      setSalvando(true);
      setErro(null);
      try {
        await criarCarApi(payload);
        setFeedback("CAR cadastrado com sucesso.");
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao cadastrar CAR."
        );
        return false;
      } finally {
        setSalvando(false);
      }
    },
    [recarregar]
  );

  const salvarEdicao = useCallback(
    async (id: number, payload: CarAutomaticoFormPayload): Promise<boolean> => {
      setSalvando(true);
      setErro(null);
      try {
        await atualizarCarApi(id, payload);
        setFeedback("CAR atualizado com sucesso.");
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao atualizar CAR."
        );
        return false;
      } finally {
        setSalvando(false);
      }
    },
    [recarregar]
  );

  const alternarConsulta = useCallback(
    async (id: number, campo: CampoConsultaCar): Promise<boolean> => {
      const alvo = cars.find((c) => c.id === id);
      if (!alvo) return false;

      const atualFlag = isAtivoFlag(alvo[campo]) ? 1 : 0;
      const proximoFlag = atualFlag === 1 ? 0 : 1;

      const estadoBnl = isAtivoFlag(alvo.consultar_tela_3);
      const estadoPrimi = isAtivoFlag(alvo.consultar_primi);
      const estadoMon = isAtivoFlag(alvo.consultar_monitoramento);

      const payload: CarAutomaticoFormPayload = {
        car_estadual: alvo.car_estadual,
        car_federal: alvo.car_federal ?? "",
        nome_proprietario: alvo.nome_proprietario ?? "",
        email_destino: alvo.email_destino,
        consultar_tela_3:
          campo === "consultar_tela_3" ? proximoFlag === 1 : estadoBnl,
        consultar_primi:
          campo === "consultar_primi" ? proximoFlag === 1 : estadoPrimi,
        consultar_monitoramento:
          campo === "consultar_monitoramento" ? proximoFlag === 1 : estadoMon,
        ativo: isAtivoFlag(alvo.ativo),
        enviar_auto: isAtivoFlag(alvo.enviar_auto),
        frequencia_envio: alvo.frequencia_envio,
        dia_envio: alvo.dia_envio,
      };

      setCars((prev) =>
        prev.map((item) =>
          item.id === id ? { ...item, [campo]: proximoFlag } : item
        )
      );
      setErro(null);

      try {
        await atualizarCarApi(id, payload);
        return true;
      } catch (err) {
        setCars((prev) =>
          prev.map((item) =>
            item.id === id ? { ...item, [campo]: atualFlag } : item
          )
        );
        setErro(
          err instanceof Error
            ? err.message
            : "Erro ao atualizar consulta do CAR."
        );
        return false;
      }
    },
    [cars]
  );

  const alternarAtivo = useCallback(
    async (id: number): Promise<boolean> => {
      setSalvando(true);
      setErro(null);
      try {
        const atualizado = await alternarAtivoCarApi(id);
        const estaAtivo = isAtivoFlag(atualizado?.ativo);
        setFeedback(
          estaAtivo ? "CAR reativado com sucesso." : "CAR inativado com sucesso."
        );
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao alterar situação do CAR."
        );
        return false;
      } finally {
        setSalvando(false);
      }
    },
    [recarregar]
  );

  const alternarLote = useCallback(
    async (ids: number[], acao: "ativar" | "inativar"): Promise<boolean> => {
      if (ids.length === 0) return false;
      setProcessandoLote(true);
      setErro(null);
      try {
        await alternarLoteCarsApi(ids, acao);
        setFeedback(
          acao === "ativar"
            ? `${ids.length} CAR(s) reativado(s).`
            : `${ids.length} CAR(s) inativado(s).`
        );
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error
            ? err.message
            : "Erro ao atualizar seleção em lote."
        );
        return false;
      } finally {
        setProcessandoLote(false);
      }
    },
    [recarregar]
  );

  const excluirCar = useCallback(
    async (id: number): Promise<boolean> => {
      setSalvando(true);
      setErro(null);
      try {
        await excluirCarApi(id);
        setFeedback("CAR excluído com sucesso.");
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(err instanceof Error ? err.message : "Erro ao excluir CAR.");
        return false;
      } finally {
        setSalvando(false);
      }
    },
    [recarregar]
  );

  const excluirLote = useCallback(
    async (ids: number[]): Promise<boolean> => {
      if (ids.length === 0) return false;
      setProcessandoLote(true);
      setErro(null);
      try {
        await excluirLoteCarsApi(ids);
        setFeedback(`${ids.length} CAR(s) excluído(s).`);
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao excluir CARs em lote."
        );
        return false;
      } finally {
        setProcessandoLote(false);
      }
    },
    [recarregar]
  );

  const importarLote = useCallback(
    async (arquivo: File): Promise<boolean> => {
      setSalvando(true);
      setErro(null);
      try {
        const res = await importarLoteCarsApi(arquivo);
        setFeedback(
          res.mensagem ||
            `Importação concluída: ${res.importados ?? 0} registro(s).`
        );
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao importar planilha."
        );
        return false;
      } finally {
        setSalvando(false);
      }
    },
    [recarregar]
  );

  const enviarManual = useCallback(
    async (id: number): Promise<boolean> => {
      setProcessandoLote(true);
      setErro(null);
      try {
        const msg = await enviarManualCarApi(id);
        setFeedback(msg || "Envio manual executado.");
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao executar envio manual."
        );
        await recarregar({ inicial: false });
        return false;
      } finally {
        setProcessandoLote(false);
      }
    },
    [recarregar]
  );

  const enviarLote = useCallback(
    async (ids: number[]): Promise<boolean> => {
      if (ids.length === 0) return false;
      setProcessandoLote(true);
      setErro(null);
      try {
        const msg = await enviarLoteCarsApi(ids);
        setFeedback(msg || `Envio em lote concluído para ${ids.length} CAR(s).`);
        await recarregar({ inicial: false });
        return true;
      } catch (err) {
        setErro(
          err instanceof Error ? err.message : "Erro ao executar envio em lote."
        );
        await recarregar({ inicial: false });
        return false;
      } finally {
        setProcessandoLote(false);
      }
    },
    [recarregar]
  );

  return {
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
  };
}