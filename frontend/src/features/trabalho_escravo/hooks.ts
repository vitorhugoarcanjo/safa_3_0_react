import { useEffect, useRef, useState } from "react";
import { useToastContext } from "../../contexts/ToastContext";
import {
  buscarHistoricoTrabalhoEscravo,
  consultarTrabalhoEscravo,
} from "./api";
import type {
  ItemHistoricoTrabalhoEscravo,
  RegistroTrabalhoEscravo,
} from "./types";

export const MAX_CPF_CNPJ_LENGTH = 18; // 00.000.000/0000-00

export function apenasDigitos(valor: string): string {
  return valor.replace(/\D/g, "").slice(0, 14);
}

export function formatarCpfCnpj(valor: string): string {
  const digitos = apenasDigitos(valor);

  if (digitos.length <= 11) {
    return digitos
      .replace(/^(\d{3})(\d)/, "$1.$2")
      .replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3")
      .replace(/\.(\d{3})(\d{1,2})$/, ".$1-$2");
  }

  return digitos
    .replace(/^(\d{2})(\d)/, "$1.$2")
    .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1/$2")
    .replace(/(\d{4})(\d{1,2})$/, "$1-$2");
}

function cpfValido(cpf: string): boolean {
  if (cpf.length !== 11 || /^(\d)\1{10}$/.test(cpf)) return false;

  let soma = 0;
  for (let i = 0; i < 9; i++) soma += Number(cpf[i]) * (10 - i);
  let resto = (soma * 10) % 11;
  if (resto === 10) resto = 0;
  if (resto !== Number(cpf[9])) return false;

  soma = 0;
  for (let i = 0; i < 10; i++) soma += Number(cpf[i]) * (11 - i);
  resto = (soma * 10) % 11;
  if (resto === 10) resto = 0;
  return resto === Number(cpf[10]);
}

function cnpjValido(cnpj: string): boolean {
  if (cnpj.length !== 14 || /^(\d)\1{13}$/.test(cnpj)) return false;

  const pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
  const pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

  let soma = 0;
  for (let i = 0; i < 12; i++) soma += Number(cnpj[i]) * pesos1[i];
  let resto = soma % 11;
  const dig1 = resto < 2 ? 0 : 11 - resto;
  if (dig1 !== Number(cnpj[12])) return false;

  soma = 0;
  for (let i = 0; i < 13; i++) soma += Number(cnpj[i]) * pesos2[i];
  resto = soma % 11;
  const dig2 = resto < 2 ? 0 : 11 - resto;
  return dig2 === Number(cnpj[13]);
}

export function validarDocumentoFiscal(valor: string): string | null {
  const digitos = apenasDigitos(valor);

  if (!digitos) {
    return "Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) para consultar.";
  }

  if (digitos.length < 11) {
    return "Documento incompleto. Digite um CPF com 11 dígitos ou CNPJ com 14 dígitos.";
  }

  if (digitos.length > 11 && digitos.length < 14) {
    return "CNPJ incompleto. Um CNPJ possui exatamente 14 dígitos.";
  }

  if (digitos.length === 11 && !cpfValido(digitos)) {
    return "CPF inválido. Verifique os números digitados.";
  }

  if (digitos.length === 14 && !cnpjValido(digitos)) {
    return "CNPJ inválido. Verifique os números digitados.";
  }

  return null;
}

export function useTrabalhoEscravo() {
  const { toastSuccess, toastWarning, toastError, toastInfo } = useToastContext();

  const [termo, setTermo] = useState("");
  const [ultimoTermo, setUltimoTermo] = useState("");
  const [resultados, setResultados] = useState<RegistroTrabalhoEscravo[]>([]);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [buscou, setBuscou] = useState(false);

  const [historicoAberto, setHistoricoAberto] = useState(false);
  const [historicoItens, setHistoricoItens] = useState<ItemHistoricoTrabalhoEscravo[]>([]);
  const [carregandoHistorico, setCarregandoHistorico] = useState(false);

  const montadoRef = useRef(true);
  const consultaSeqRef = useRef(0);
  const historicoSeqRef = useRef(0);

  useEffect(() => {
    montadoRef.current = true;
    return () => {
      montadoRef.current = false;
    };
  }, []);

  const avisarLimiteMaximo = () => {
    toastInfo("Limite máximo de 14 dígitos atingido para CNPJ.");
  };

  const atualizarTermo = (valorEntrada: string) => {
    const digitosAnteriores = apenasDigitos(termo);
    const digitosNovos = apenasDigitos(valorEntrada);
    const formatado = formatarCpfCnpj(valorEntrada);

    setTermo(formatado);
    if (erro) {
      setErro("");
    }

    if (digitosAnteriores.length < 14 && digitosNovos.length === 14) {
      avisarLimiteMaximo();
    }
  };

  const carregarHistorico = async () => {
    if (carregandoHistorico) return;
    const seq = ++historicoSeqRef.current;
    setCarregandoHistorico(true);
    try {
      const itens = await buscarHistoricoTrabalhoEscravo(8);
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      setHistoricoItens(itens);
    } catch {
      if (!montadoRef.current || seq !== historicoSeqRef.current) return;
      toastError("Não foi possível carregar as últimas consultas.");
      setHistoricoItens([]);
    } finally {
      if (montadoRef.current && seq === historicoSeqRef.current) {
        setCarregandoHistorico(false);
      }
    }
  };

  const abrirHistorico = async () => {
    if (carregando) return;
    setHistoricoAberto(true);
    await carregarHistorico();
  };

  const fecharHistorico = () => {
    historicoSeqRef.current += 1;
    setHistoricoAberto(false);
    setCarregandoHistorico(false);
  };

  const consultar = async (valorEntrada?: string) => {
    if (carregando) return;

    const textoAtual = valorEntrada ?? termo;
    const formatado = formatarCpfCnpj(textoAtual);
    setTermo(formatado);

    const erroValidacao = validarDocumentoFiscal(formatado);
    if (erroValidacao) {
      setErro(erroValidacao);
      toastWarning(erroValidacao);
      return;
    }

    const seq = ++consultaSeqRef.current;
    const digitosLimpos = apenasDigitos(formatado);
    setErro("");
    setCarregando(true);
    setBuscou(true);
    setUltimoTermo(formatado);

    try {
      const dados = await consultarTrabalhoEscravo(digitosLimpos);
      if (!montadoRef.current || seq !== consultaSeqRef.current) return;

      setResultados(dados);

      if (dados.length > 0) {
        toastSuccess(`Consulta concluída: ${dados.length} registro(s) encontrado(s).`);
      } else {
        toastWarning("Nenhum registro encontrado para o CPF/CNPJ informado.");
      }
    } catch {
      if (!montadoRef.current || seq !== consultaSeqRef.current) return;
      const msgErro = "Não foi possível concluir a consulta de Trabalho Escravo.";
      setErro(msgErro);
      setResultados([]);
      toastError(msgErro);
    } finally {
      if (montadoRef.current && seq === consultaSeqRef.current) {
        setCarregando(false);
      }
    }
  };

  const reconsultarItem = async (item: ItemHistoricoTrabalhoEscravo) => {
    if (!item.cnpjcpf || carregando) return;
    const formatado = formatarCpfCnpj(item.cnpjcpf);
    setHistoricoAberto(false);
    setCarregandoHistorico(false);
    setTermo(formatado);
    await consultar(formatado);
  };

  const limpar = () => {
    if (carregando) return;
    consultaSeqRef.current += 1;
    setTermo("");
    setUltimoTermo("");
    setResultados([]);
    setErro("");
    setBuscou(false);
    toastSuccess("Consulta de Trabalho Escravo limpa com sucesso.");
  };

  return {
    termo,
    setTermo: atualizarTermo,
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
  };
}