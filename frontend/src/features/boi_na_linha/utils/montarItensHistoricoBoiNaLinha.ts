import type { HistoricoConsultaCardItem } from "../../../components/ui/historico-consultas/HistoricoConsultasModal";
import type { ItemHistoricoBoiNaLinha } from "../types";

export function montarItensHistoricoBoiNaLinha(
  itens: ItemHistoricoBoiNaLinha[]
): HistoricoConsultaCardItem<ItemHistoricoBoiNaLinha>[] {
  return itens.map((item) => {
    const estadual = (item.car_estadual || "").trim();
    const federal = (item.car_federal || "").trim();
    const doc = (item.cnpjcpf || "").trim();
    const total =
      item.total_registros !== null && item.total_registros !== undefined
        ? Number(item.total_registros)
        : null;

    const campos = [
      estadual
        ? { rotulo: "CAR Estadual", valor: estadual, destaque: true }
        : null,
      federal
        ? { rotulo: "CAR Federal", valor: federal, destaque: true }
        : null,
      doc ? { rotulo: "CPF / CNPJ", valor: doc } : null,
    ].filter((c): c is NonNullable<typeof c> => c !== null);

    return {
      id: item.id,
      campos,
      statusTexto:
        total !== null
          ? total > 0
            ? `${total} registro(s)`
            : "Sem registros"
          : undefined,
      statusDestaque: total !== null && total > 0,
      timestamp: item.timestamp ?? undefined,
      podeReconsultar: Boolean(estadual || federal),
      payload: item,
    };
  });
}