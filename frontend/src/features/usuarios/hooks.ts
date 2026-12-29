// frontend/src/features/usuarios/hooks.ts
import { useCallback, useEffect, useRef, useState } from "react";
import {
  criarUsuario,
  editarUsuario,
  excluirUsuario,
  listarUsuarios,
  reativarUsuario,
} from "./api";
import type {
  CriarUsuarioPayload,
  EditarUsuarioPayload,
  FiltroPresenca,
  Usuario,
} from "./types";

export interface FiltrosUsuarios {
  tipo: string;
  busca: string;
  carAuto: string;
  status: string;
  presenca: FiltroPresenca;
}

const DEBOUNCE_BUSCA_MS = 320;
const AUTO_REFRESH_MS = 30_000;

const FILTROS_PADRAO: FiltrosUsuarios = {
  tipo: "",
  busca: "",
  carAuto: "",
  status: "ativo",
  presenca: "",
};

export function useUsuarios() {
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [filtroTipo, setFiltroTipo] = useState<string>("");
  const [busca, setBusca] = useState<string>("");
  const [filtroCarAuto, setFiltroCarAuto] = useState<string>("");
  const [filtroStatus, setFiltroStatus] = useState<string>("ativo");
  const [filtroPresenca, setFiltroPresenca] = useState<FiltroPresenca>("");
  const [totalOnline, setTotalOnline] = useState<number>(0);

  const [carregandoInicial, setCarregandoInicial] = useState<boolean>(true);
  const [atualizandoLista, setAtualizandoLista] = useState<boolean>(false);
  const [salvando, setSalvando] = useState<boolean>(false);
  const [erro, setErro] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [podeCriar, setPodeCriar] = useState<boolean>(false);
  const [podeExcluir, setPodeExcluir] = useState<boolean>(false);
  const [podeAlterarTipo, setPodeAlterarTipo] = useState<boolean>(false);

  const requestSeqRef = useRef<number>(0);
  const inicialConcluidaRef = useRef<boolean>(false);
  const debounceBuscaRef = useRef<number | null>(null);
  const ultimaBuscaConsultadaRef = useRef<string>("");
  const salvandoRef = useRef<boolean>(false);

  const filtrosAtuaisRef = useRef<FiltrosUsuarios>(FILTROS_PADRAO);

  filtrosAtuaisRef.current = {
    tipo: filtroTipo,
    busca,
    carAuto: filtroCarAuto,
    status: filtroStatus,
    presenca: filtroPresenca,
  };
  salvandoRef.current = salvando;

  const executarConsulta = useCallback(
    async (
      filtros: FiltrosUsuarios,
      primeiraCarga = false,
      forcarBusca = false,
      silencioso = false
    ) => {
      const buscaNormalizada = filtros.busca.trim();

      if (
        !primeiraCarga &&
        !forcarBusca &&
        buscaNormalizada === ultimaBuscaConsultadaRef.current &&
        filtros.tipo === filtrosAtuaisRef.current.tipo &&
        filtros.carAuto === filtrosAtuaisRef.current.carAuto &&
        filtros.status === filtrosAtuaisRef.current.status &&
        filtros.presenca === filtrosAtuaisRef.current.presenca
      ) {
        return;
      }

      const seq = ++requestSeqRef.current;

      if (primeiraCarga) {
        setCarregandoInicial(true);
      } else {
        setAtualizandoLista(true);
      }
      if (!silencioso) {
        setErro(null);
      }

      try {
        const res = await listarUsuarios({
          tipo: filtros.tipo,
          busca: buscaNormalizada,
          carAuto: filtros.carAuto,
          status: filtros.status,
          presenca: filtros.presenca,
        });

        if (seq !== requestSeqRef.current) return;

        if (!res.ok) {
          if (!silencioso) {
            setErro(res.error || "Não foi possível carregar os usuários.");
            setUsuarios([]);
            setTotalOnline(0);
          }
          return;
        }

        const lista = Array.isArray(res.usuarios) ? res.usuarios : [];
        setUsuarios(lista);
        setTotalOnline(
          typeof res.total_online === "number"
            ? res.total_online
            : lista.filter((item) => item.esta_online).length
        );
        setPodeCriar(Boolean(res.pode_criar));
        setPodeExcluir(Boolean(res.pode_excluir));
        setPodeAlterarTipo(Boolean(res.pode_alterar_tipo));
        ultimaBuscaConsultadaRef.current = buscaNormalizada;
      } finally {
        if (seq === requestSeqRef.current) {
          setCarregandoInicial(false);
          setAtualizandoLista(false);
          inicialConcluidaRef.current = true;
        }
      }
    },
    []
  );

  useEffect(() => {
    if (inicialConcluidaRef.current) return;
    void executarConsulta(FILTROS_PADRAO, true, true);
    return () => {
      if (debounceBuscaRef.current) {
        window.clearTimeout(debounceBuscaRef.current);
      }
    };
  }, [executarConsulta]);

  useEffect(() => {
    const atualizarSeVisivel = () => {
      if (!inicialConcluidaRef.current) return;
      if (document.visibilityState !== "visible") return;
      if (salvandoRef.current) return;
      void executarConsulta(filtrosAtuaisRef.current, false, true, true);
    };

    const timer = window.setInterval(atualizarSeVisivel, AUTO_REFRESH_MS);
    document.addEventListener("visibilitychange", atualizarSeVisivel);

    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", atualizarSeVisivel);
    };
  }, [executarConsulta]);

  const alterarFiltroTipo = useCallback(
    (novoTipo: string) => {
      setFiltroTipo(novoTipo);
      void executarConsulta(
        { ...filtrosAtuaisRef.current, tipo: novoTipo },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const alterarFiltroCarAuto = useCallback(
    (novoCarAuto: string) => {
      setFiltroCarAuto(novoCarAuto);
      void executarConsulta(
        { ...filtrosAtuaisRef.current, carAuto: novoCarAuto },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const alterarFiltroStatus = useCallback(
    (novoStatus: string) => {
      setFiltroStatus(novoStatus);
      void executarConsulta(
        { ...filtrosAtuaisRef.current, status: novoStatus },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const alterarFiltroPresenca = useCallback(
    (novaPresenca: string) => {
      const valor: FiltroPresenca =
        novaPresenca === "online" || novaPresenca === "offline"
          ? novaPresenca
          : "";
      setFiltroPresenca(valor);
      void executarConsulta(
        { ...filtrosAtuaisRef.current, presenca: valor },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const alterarBusca = useCallback(
    (novoTexto: string) => {
      setBusca(novoTexto);
      if (debounceBuscaRef.current) {
        window.clearTimeout(debounceBuscaRef.current);
      }

      const normalizado = novoTexto.trim();
      if (normalizado === ultimaBuscaConsultadaRef.current) {
        return;
      }

      debounceBuscaRef.current = window.setTimeout(() => {
        void executarConsulta(
          { ...filtrosAtuaisRef.current, busca: novoTexto },
          false,
          false
        );
      }, DEBOUNCE_BUSCA_MS);
    },
    [executarConsulta]
  );

  const buscarAgora = useCallback(
    (textoOverride?: string) => {
      if (debounceBuscaRef.current) {
        window.clearTimeout(debounceBuscaRef.current);
      }
      const textoFinal =
        textoOverride !== undefined ? textoOverride : filtrosAtuaisRef.current.busca;
      if (textoOverride !== undefined) {
        setBusca(textoOverride);
      }
      void executarConsulta(
        { ...filtrosAtuaisRef.current, busca: textoFinal },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const carregar = useCallback(
    async (overrides?: Partial<FiltrosUsuarios>) => {
      await executarConsulta(
        {
          ...filtrosAtuaisRef.current,
          ...(overrides ?? {}),
        },
        false,
        true
      );
    },
    [executarConsulta]
  );

  const atualizarAgora = useCallback(() => {
    void executarConsulta(filtrosAtuaisRef.current, false, true);
  }, [executarConsulta]);

  const limparFiltros = useCallback(() => {
    if (debounceBuscaRef.current) {
      window.clearTimeout(debounceBuscaRef.current);
    }
    ultimaBuscaConsultadaRef.current = "";
    setFiltroTipo("");
    setBusca("");
    setFiltroCarAuto("");
    setFiltroStatus("ativo");
    setFiltroPresenca("");
    void executarConsulta(FILTROS_PADRAO, false, true);
  }, [executarConsulta]);

  const limparMensagens = useCallback(() => {
    setErro(null);
    setFeedback(null);
  }, []);

  const salvarNovo = async (payload: CriarUsuarioPayload): Promise<boolean> => {
    setSalvando(true);
    setErro(null);
    setFeedback(null);
    try {
      const res = await criarUsuario(payload);
      if (!res.ok) {
        setErro(res.error || "Erro ao cadastrar usuário.");
        return false;
      }
      setFeedback(res.message || "Usuário cadastrado com sucesso!");
      await carregar();
      return true;
    } finally {
      setSalvando(false);
    }
  };

  const salvarEdicao = async (
    userId: number,
    payload: EditarUsuarioPayload
  ): Promise<boolean> => {
    setSalvando(true);
    setErro(null);
    setFeedback(null);
    try {
      const res = await editarUsuario(userId, payload);
      if (!res.ok) {
        setErro(res.error || "Erro ao atualizar usuário.");
        return false;
      }
      setFeedback(res.message || "Usuário atualizado com sucesso.");
      await carregar();
      return true;
    } finally {
      setSalvando(false);
    }
  };

  const remover = async (userId: number): Promise<boolean> => {
    setSalvando(true);
    setErro(null);
    setFeedback(null);
    try {
      const res = await excluirUsuario(userId);
      if (!res.ok) {
        setErro(res.error || "Erro ao inativar usuário.");
        return false;
      }
      setFeedback(res.message || "Usuário inativado com sucesso!");
      await carregar();
      return true;
    } finally {
      setSalvando(false);
    }
  };

  const reativar = async (userId: number): Promise<boolean> => {
    setSalvando(true);
    setErro(null);
    setFeedback(null);
    try {
      const res = await reativarUsuario(userId);
      if (!res.ok) {
        setErro(res.error || "Erro ao reativar usuário.");
        return false;
      }
      setFeedback(res.message || "Usuário reativado com sucesso!");
      await carregar();
      return true;
    } finally {
      setSalvando(false);
    }
  };

  return {
    usuarios,
    filtroTipo,
    setFiltroTipo,
    alterarFiltroTipo,
    busca,
    setBusca,
    alterarBusca,
    buscarAgora,
    filtroCarAuto,
    setFiltroCarAuto,
    alterarFiltroCarAuto,
    filtroStatus,
    setFiltroStatus,
    alterarFiltroStatus,
    filtroPresenca,
    alterarFiltroPresenca,
    totalOnline,
    limparFiltros,
    carregando: carregandoInicial,
    carregandoInicial,
    atualizandoLista,
    salvando,
    erro,
    feedback,
    limparMensagens,
    podeCriar,
    podeExcluir,
    podeAlterarTipo,
    carregar,
    atualizarAgora,
    salvarNovo,
    salvarEdicao,
    remover,
    reativar,
  };
}
