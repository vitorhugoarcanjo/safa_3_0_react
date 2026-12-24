// frontend\src\features\usuarios\hooks.ts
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
  Usuario,
} from "./types";

export interface FiltrosUsuarios {
  tipo: string;
  busca: string;
  carAuto: string;
  status: string;
}

const DEBOUNCE_BUSCA_MS = 320;

export function useUsuarios() {
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [filtroTipo, setFiltroTipo] = useState<string>("");
  const [busca, setBusca] = useState<string>("");
  const [filtroCarAuto, setFiltroCarAuto] = useState<string>("");
  const [filtroStatus, setFiltroStatus] = useState<string>("ativo");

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

  const filtrosAtuaisRef = useRef<FiltrosUsuarios>({
    tipo: "",
    busca: "",
    carAuto: "",
    status: "ativo",
  });

  filtrosAtuaisRef.current = {
    tipo: filtroTipo,
    busca,
    carAuto: filtroCarAuto,
    status: filtroStatus,
  };

  const executarConsulta = useCallback(
    async (
      filtros: FiltrosUsuarios,
      primeiraCarga = false,
      forcarBusca = false
    ) => {
      const buscaNormalizada = filtros.busca.trim();

      if (
        !primeiraCarga &&
        !forcarBusca &&
        buscaNormalizada === ultimaBuscaConsultadaRef.current &&
        filtros.tipo === filtrosAtuaisRef.current.tipo &&
        filtros.carAuto === filtrosAtuaisRef.current.carAuto &&
        filtros.status === filtrosAtuaisRef.current.status
      ) {
        return;
      }

      const seq = ++requestSeqRef.current;

      if (primeiraCarga) {
        setCarregandoInicial(true);
      } else {
        setAtualizandoLista(true);
      }
      setErro(null);

      try {
        const res = await listarUsuarios({
          tipo: filtros.tipo,
          busca: buscaNormalizada,
          carAuto: filtros.carAuto,
          status: filtros.status,
        });

        if (seq !== requestSeqRef.current) return;

        if (!res.ok) {
          setErro(res.error || "Não foi possível carregar os usuários.");
          setUsuarios([]);
          return;
        }

        setUsuarios(Array.isArray(res.usuarios) ? res.usuarios : []);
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
    void executarConsulta(
      { tipo: "", busca: "", carAuto: "", status: "ativo" },
      true,
      true
    );
    return () => {
      if (debounceBuscaRef.current) {
        window.clearTimeout(debounceBuscaRef.current);
      }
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

  const limparFiltros = useCallback(() => {
    if (debounceBuscaRef.current) {
      window.clearTimeout(debounceBuscaRef.current);
    }
    ultimaBuscaConsultadaRef.current = "";
    setFiltroTipo("");
    setBusca("");
    setFiltroCarAuto("");
    setFiltroStatus("ativo");
    void executarConsulta(
      { tipo: "", busca: "", carAuto: "", status: "ativo" },
      false,
      true
    );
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
    salvarNovo,
    salvarEdicao,
    remover,
    reativar,
  };
}