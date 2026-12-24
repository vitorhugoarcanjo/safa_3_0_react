import {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  MAX_CNPJCPF_DIGITOS,
  MAX_DESTINOS_V1,
  useConsultaBoiNaLinha,
} from "./useConsultaBoiNaLinha";
import { useHistoricoBoiNaLinha } from "./useHistoricoBoiNaLinha";
import { useRelatorioBoiNaLinha } from "./useRelatorioBoiNaLinha";

export {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  MAX_CNPJCPF_DIGITOS,
  MAX_DESTINOS_V1,
};

export function useBoiNaLinha() {
  const consulta = useConsultaBoiNaLinha();

  const relatorio = useRelatorioBoiNaLinha({
    resultado: consulta.resultado,
    carEstadual: consulta.carEstadual,
    carFederal: consulta.carFederal,
    cnpjcpf: consulta.cnpjcpf,
    ultimaConsulta: consulta.ultimaConsulta,
    ocupadoExterno: consulta.carregando || consulta.excluindoId !== null,
  });

  const historico = useHistoricoBoiNaLinha(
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