import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useToastContext } from "../../contexts/ToastContext";
import { buscarAuditoriaGeral } from "./api";
import type {
  FiltrosAuditoria,
  RegistroAuditoria,
  UsuarioFiltroAuditoria,
} from "./types";

export const ITENS_POR_PAGINA_AUDITORIA = 50;
const LIMITE_BUSCA_AUDITORIA = 500;

const FILTROS_INICIAIS: FiltrosAuditoria = {
  modulo: "",
  userId: "todos",
  busca: "",
};

function parseDataHoraTimestamp(valor?: string | null): number {
  const texto = (valor || "").trim();
  if (!texto) return 0;

  // Formato DD/MM/YYYY HH:MM:SS
  const brMatch = texto.match(
    /^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?$/
  );
  if (brMatch) {
    const [, dia, mes, ano, hora = "00", min = "00", seg = "00"] = brMatch;
    return new Date(
      Number(ano),
      Number(mes) - 1,
      Number(dia),
      Number(hora),
      Number(min),
      Number(seg)
    ).getTime();
  }

  // Formato ISO YYYY-MM-DD HH:MM:SS ou YYYY-MM-DDTHH:MM:SS
  const normalizado = texto.replace(" ", "T");
  const parsed = Date.parse(normalizado);
  return Number.isNaN(parsed) ? 0 : parsed;
}

function ordenarPorDataHoraRecente(itens: RegistroAuditoria[]): RegistroAuditoria[] {
  return [...itens].sort((a, b) => {
    const diffTempo =
      parseDataHoraTimestamp(b.timestamp) - parseDataHoraTimestamp(a.timestamp);
    if (diffTempo !== 0) return diffTempo;
    return Number(b.id || 0) - Number(a.id || 0);
  });
}

export function useAuditoria() {
  const { toastError } = useToastContext();

  const [filtros, setFiltros] = useState<FiltrosAuditoria>(FILTROS_INICIAIS);
  const [registros, setRegistros] = useState<RegistroAuditoria[]>([]);
  const [usuarios, setUsuarios] = useState<UsuarioFiltroAuditoria[]>([]);
  const [paginaAtual, setPaginaAtual] = useState(1);
  const [carregandoModal, setCarregandoModal] = useState(false);
  const [atualizandoLista, setAtualizandoLista] = useState(false);
  const [erro, setErro] = useState("");

  const jaCarregouInicialRef = useRef(false);
  const debounceTimerRef = useRef<number | null>(null);
  const ultimaBuscaEnviadaRef = useRef("");
  const requisicaoSeqRef = useRef(0);

  const carregar = useCallback(
    async (
      filtrosAlvo: FiltrosAuditoria,
      resetarPagina = true,
      comModalBloqueante = false
    ) => {
      const seq = ++requisicaoSeqRef.current;
      if (comModalBloqueante) {
        setCarregandoModal(true);
      } else {
        setAtualizandoLista(true);
      }
      setErro("");

      const filtrosLimpos: FiltrosAuditoria = {
        ...filtrosAlvo,
        busca: filtrosAlvo.busca.trim(),
      };

      try {
        const dados = await buscarAuditoriaGeral(
          filtrosLimpos,
          LIMITE_BUSCA_AUDITORIA,
          true
        );
        if (seq !== requisicaoSeqRef.current) return;

        const ordenados = ordenarPorDataHoraRecente(dados.registros);
        setRegistros(ordenados);
        setUsuarios(dados.usuarios);
        ultimaBuscaEnviadaRef.current = filtrosLimpos.busca;
        if (resetarPagina) {
          setPaginaAtual(1);
        }
      } catch {
        if (seq !== requisicaoSeqRef.current) return;
        const msg = "Não foi possível carregar os registros de auditoria.";
        setErro(msg);
        setRegistros([]);
        toastError(msg);
      } finally {
        if (seq === requisicaoSeqRef.current) {
          setCarregandoModal(false);
          setAtualizandoLista(false);
        }
      }
    },
    [toastError]
  );

  // Carga inicial
  useEffect(() => {
    if (jaCarregouInicialRef.current) return;
    jaCarregouInicialRef.current = true;
    void carregar(FILTROS_INICIAIS, true, true);
  }, [carregar]);

  // Filtro automático ao alterar módulo ou usuário (imediato, sem modal bloqueante)
  useEffect(() => {
    if (!jaCarregouInicialRef.current) return;
    void carregar(filtros, true, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtros.modulo, filtros.userId]);

  // Filtro automático ao digitar na busca (debounce de 350ms, sem bloquear o input)
  useEffect(() => {
    if (!jaCarregouInicialRef.current) return;
    const buscaTrim = filtros.busca.trim();
    if (buscaTrim === ultimaBuscaEnviadaRef.current) return;

    if (debounceTimerRef.current) {
      window.clearTimeout(debounceTimerRef.current);
    }
    debounceTimerRef.current = window.setTimeout(() => {
      void carregar(filtros, true, false);
    }, 350);

    return () => {
      if (debounceTimerRef.current) {
        window.clearTimeout(debounceTimerRef.current);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtros.busca]);

  const totalPaginas = useMemo(
    () => Math.max(1, Math.ceil(registros.length / ITENS_POR_PAGINA_AUDITORIA)),
    [registros.length]
  );

  const paginaSegura = Math.min(Math.max(1, paginaAtual), totalPaginas);

  const registrosPagina = useMemo(() => {
    const inicio = (paginaSegura - 1) * ITENS_POR_PAGINA_AUDITORIA;
    return registros.slice(inicio, inicio + ITENS_POR_PAGINA_AUDITORIA);
  }, [registros, paginaSegura]);

  const atualizarModulo = (modulo: string) => {
    setFiltros((prev) => ({ ...prev, modulo }));
  };

  const atualizarUsuario = (userId: string) => {
    setFiltros((prev) => ({ ...prev, userId }));
  };

  const atualizarBusca = (busca: string) => {
    setFiltros((prev) => ({ ...prev, busca }));
  };

  const aplicarFiltros = async () => {
    if (debounceTimerRef.current) {
      window.clearTimeout(debounceTimerRef.current);
    }
    await carregar(filtros, true, true);
  };

  const limparFiltros = async () => {
    if (debounceTimerRef.current) {
      window.clearTimeout(debounceTimerRef.current);
    }
    ultimaBuscaEnviadaRef.current = "";
    setFiltros(FILTROS_INICIAIS);
    await carregar(FILTROS_INICIAIS, true, true);
  };

  const irPaginaAnterior = () => {
    setPaginaAtual((prev) => Math.max(1, prev - 1));
  };

  const irProximaPagina = () => {
    setPaginaAtual((prev) => Math.min(totalPaginas, prev + 1));
  };

  return {
    filtros,
    registros,
    registrosPagina,
    usuarios,
    paginaAtual: paginaSegura,
    totalPaginas,
    itensPorPagina: ITENS_POR_PAGINA_AUDITORIA,
    carregando: carregandoModal,
    atualizandoLista,
    erro,
    atualizarModulo,
    atualizarUsuario,
    atualizarBusca,
    aplicarFiltros,
    limparFiltros,
    irPaginaAnterior,
    irProximaPagina,
  };
}