// frontend\src\features\protocolo_primi\hooks\useProtocoloPrimi.ts
import {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  MAX_CNPJCPF_DIGITOS,
  MAX_DESTINOS_V1,
  useConsultaProtocoloPrimi,
} from "./useConsultaProtocoloPrimi";
import { useHistoricoProtocoloPrimi } from "./useHistoricoProtocoloPrimi";
import { useRelatorioProtocoloPrimi } from "./useRelatorioProtocoloPrimi";

export {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  MAX_CNPJCPF_DIGITOS,
  MAX_DESTINOS_V1,
};

export function useProtocoloPrimi() {
  const consulta = useConsultaProtocoloPrimi();

  const relatorio = useRelatorioProtocoloPrimi({
    resultado: consulta.resultado,
    carEstadual: consulta.carEstadual,
    carFederal: consulta.carFederal,
    cnpjcpf: consulta.cnpjcpf,
    ultimaConsulta: consulta.ultimaConsulta,
    ocupadoExterno: consulta.carregando || consulta.excluindoId !== null,
  });

  const historico = useHistoricoProtocoloPrimi(
    consulta.consultar,
    consulta.carregando || relatorio.gerandoRelatorio
  );

  const limpar = async () => {
    relatorio.cancelarRelatorio();
    await consulta.limpar(() => {
      historico.limparHistoricoLocal();
    });
  };

  return {
    ...consulta,
    ...historico,
    gerandoRelatorio: relatorio.gerandoRelatorio,
    gerarRelatorio: relatorio.gerarRelatorio,
    limpar,
  };
}