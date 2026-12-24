// frontend/src/features/protocolo_primi/utils/montarConjuntosProtocoloPrimi.tsx
import { Button } from "../../../components/ui/button/Button";
import type {
  ConjuntoAccordionItem,
  TabelaPreviewItem,
} from "../../../components/ui/conjuntos/ConjuntosAccordion.types";
import type {
  CalculoDistanciaItem,
  ConsultaProtocoloPrimiPayload,
} from "../types";
import { formatarCpfCnpj, somenteDigitos } from "./formatarCpfCnpj";

interface OpcoesMontagemConjuntos {
  resultado: ConsultaProtocoloPrimiPayload;
  possuiDestinoInformado: boolean;
  possuiCnpjCpfInformado: boolean;
  documentosTrabalhoEscravo?: string[];
  cnpjCpfFallback?: string;
  carregando: boolean;
  excluindoId: string | number | null;
  onExcluirDistancia: (id: string | number) => void;
  onExcluirTrabalhoEscravo: (doc: string) => void;
}

export function montarConjuntosProtocoloPrimi({
  resultado,
  possuiDestinoInformado,
  possuiCnpjCpfInformado,
  documentosTrabalhoEscravo = [],
  carregando,
  excluindoId,
  onExcluirDistancia,
  onExcluirTrabalhoEscravo,
}: OpcoesMontagemConjuntos): ConjuntoAccordionItem[] {
  const conjuntosExtras: ConjuntoAccordionItem[] = [];

  const te = resultado.validacoes?.trabalho_escravo;
  const registrosTE = te?.registros ?? [];

  const docsConsultados = Array.from(
    new Set(
      [
        ...documentosTrabalhoEscravo.map((d) => somenteDigitos(d)),
        somenteDigitos(resultado.cnpjcpf || ""),
        ...registrosTE.map((r) => somenteDigitos(String(r.cnpjcpf ?? ""))),
      ].filter(Boolean)
    )
  );

  const exibeTrabalhoEscravo = Boolean(
    te &&
      (possuiCnpjCpfInformado ||
        docsConsultados.length > 0 ||
        registrosTE.length > 0)
  );

  if (te && exibeTrabalhoEscravo) {
    const tabelasTE: TabelaPreviewItem[] = [];

    if (registrosTE.length > 0) {
      tabelasTE.push({
        codigo: "TE_REGISTROS",
        tabela: "REGISTROS DE TRABALHO ESCRAVO",
        total: registrosTE.length,
        colunas: [
          "Ano",
          "UF",
          "Empregador",
          "CPF/CNPJ",
          "Estabelecimento",
          "Trabalhadores",
          "Decisão",
          "Ações",
        ],
        preview: registrosTE.map((reg, idx) => {
          const docRegistro = somenteDigitos(
            String(reg.cnpjcpf || docsConsultados[0] || "")
          );
          const chaveExclusao = `te_${docRegistro}`;
          return [
            reg.ano_acao_fiscal ?? "-",
            reg.uf ?? "-",
            reg.empregador ?? "-",
            reg.cnpjcpf ? formatarCpfCnpj(String(reg.cnpjcpf)) : "-",
            reg.estabelecimento ?? "-",
            reg.trabalhadores_envolvidos ?? "-",
            reg.decisao_procedencia ?? "-",
            <Button
              key={`del-te-${idx}`}
              type="button"
              variant="secondary"
              size="sm"
              disabled={carregando || excluindoId === chaveExclusao}
              onClick={() => onExcluirTrabalhoEscravo(docRegistro)}
            >
              {excluindoId === chaveExclusao ? "Excluindo..." : "Excluir"}
            </Button>,
          ];
        }),
      });
    } else if (docsConsultados.length > 0) {
      tabelasTE.push({
        codigo: "TE_CONSULTADOS",
        tabela: "CPF / CNPJ CONSULTADOS",
        total: docsConsultados.length,
        colunas: ["CPF/CNPJ", "Situação", "Ações"],
        preview: docsConsultados.map((docItem) => {
          const chaveExclusao = `te_${docItem}`;
          const mensagemSituacao =
            te.mensagem ||
            (te.indisponivel
              ? "INDISPONÍVEL: Base de trabalho escravo indisponível no momento."
              : "APROVADO: Sem registros de trabalho escravo para este CNPJ/CPF.");

          return [
            formatarCpfCnpj(docItem),
            mensagemSituacao,
            <Button
              key={`del-te-${docItem}`}
              type="button"
              variant="secondary"
              size="sm"
              disabled={carregando || excluindoId === chaveExclusao}
              onClick={() => onExcluirTrabalhoEscravo(docItem)}
            >
              {excluindoId === chaveExclusao ? "Excluindo..." : "Excluir"}
            </Button>,
          ];
        }),
      });
    } else {
      tabelasTE.push({
        codigo: "TE_STATUS",
        tabela: "SITUAÇÃO / CONSULTA",
        total: 0,
        colunas: [],
        preview: [],
        erro_tabela:
          te.mensagem ||
          "Sem ocorrências registradas para o CPF/CNPJ informado.",
      });
    }

    const totalExibidoTE =
      registrosTE.length > 0 ? registrosTE.length : docsConsultados.length;

    conjuntosExtras.push({
      nome: "TRABALHO ESCRAVO",
      descricao:
        "Consulta de registros relacionados a trabalho análogo ao escravo.",
      total_registros: totalExibidoTE,
      possui_dados: true,
      tabelas: tabelasTE,
    });
  }

  const calculos: CalculoDistanciaItem[] =
    resultado.validacoes?.distancia?.calculos ?? [];
  const alertas: string[] = resultado.validacoes?.distancia?.alertas ?? [];

  if (possuiDestinoInformado) {
    const tabelasAux: TabelaPreviewItem[] = [];

    if (calculos.length > 0) {
      tabelasAux.push({
        codigo: "AUX_DISTANCIA",
        tabela: "CÁLCULO DE DISTÂNCIA (PROPRIEDADES AUXILIARES)",
        total: calculos.length,
        colunas: [
          "Origem",
          "Propriedade Auxiliar",
          "Distância (km)",
          "Status",
          "Ações",
        ],
        preview: calculos.map((calc) => [
          calc.origem,
          calc.destino,
          Number(calc.distancia_km ?? 0).toFixed(2),
          calc.status,
          <Button
            key={`del-dist-${String(calc.id)}`}
            type="button"
            variant="secondary"
            size="sm"
            disabled={carregando || excluindoId === calc.id}
            onClick={() => onExcluirDistancia(calc.id)}
          >
            {excluindoId === calc.id ? "Excluindo..." : "Excluir"}
          </Button>,
        ]),
      });
    }

    if (alertas.length > 0 || calculos.length === 0) {
      tabelasAux.push({
        codigo: "AUX_ALERTAS",
        tabela: "ALERTAS / OBSERVAÇÕES",
        total: alertas.length,
        colunas: [],
        preview: [],
        itens_erro:
          alertas.length > 0
            ? alertas
            : [
                "Nenhum cálculo de distância retornado para as propriedades auxiliares informadas.",
              ],
      });
    }

    conjuntosExtras.push({
      nome: "PROPRIEDADES AUXILIARES",
      descricao:
        "Validação de distância entre a propriedade de origem e as auxiliares.",
      total_registros: calculos.length,
      possui_dados: true,
      tabelas: tabelasAux,
    });
  }

  return [...(resultado.conjuntos ?? []), ...conjuntosExtras];
}