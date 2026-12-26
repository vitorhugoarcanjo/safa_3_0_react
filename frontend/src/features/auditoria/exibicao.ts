import type { DetalhesAuditoria, RegistroAuditoria } from "./types";

const ROTULOS_STATUS: Record<string, string> = {
  SEM_RESTRICAO: "Sem restrição",
  RESTRICAO_ENCONTRADA: "Restrição encontrada",
  SEM_REGISTROS: "Sem registros",
  COM_REGISTROS: "Com registros",
  ERRO_VALIDACAO: "Erro de validação",
  ERRO_CONSULTA: "Erro na consulta",
  APROVADO: "Aprovado",
  REPROVADO: "Reprovado",
  SUCESSO: "Sucesso",
  ERRO: "Erro",
  OK: "OK",
};

export function parseObjetoJsonSeguro(valor: unknown): Record<string, unknown> {
  if (!valor) return {};
  if (typeof valor === "object" && !Array.isArray(valor)) {
    return valor as Record<string, unknown>;
  }
  if (typeof valor === "string" && valor.trim()) {
    try {
      const parsed = JSON.parse(valor);
      if (typeof parsed === "string") {
        const parsedTwice = JSON.parse(parsed);
        if (
          parsedTwice &&
          typeof parsedTwice === "object" &&
          !Array.isArray(parsedTwice)
        ) {
          return parsedTwice as Record<string, unknown>;
        }
      }
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>;
      }
    } catch {
      return {};
    }
  }
  return {};
}

export function extrairDetalhesRegistro(
  reg: RegistroAuditoria
): DetalhesAuditoria {
  const direto = parseObjetoJsonSeguro(reg.detalhes);
  if (Object.keys(direto).length > 0) {
    return direto as DetalhesAuditoria;
  }
  return parseObjetoJsonSeguro(reg.detalhes_json) as DetalhesAuditoria;
}

function textoUtil(valor?: string | null): string {
  const texto = String(valor || "").trim();
  if (!texto || texto === "-") return "";
  return texto;
}

export function listaUtil(
  itens?: string[] | null,
  fallback?: string | null
): string[] {
  if (itens && itens.length > 0) {
    return itens.map((item) => item.trim()).filter((item) => item && item !== "-");
  }
  const texto = textoUtil(fallback);
  return texto ? [texto] : [];
}

export function listarDocumentosRegistro(reg: RegistroAuditoria): string[] {
  return listaUtil(reg.cnpjcpf_itens, reg.cnpjcpf);
}

export function listarCarsEstaduaisRegistro(reg: RegistroAuditoria): string[] {
  return listaUtil(reg.car_estadual_itens, reg.car_estadual);
}

export function listarCarsFederaisRegistro(reg: RegistroAuditoria): string[] {
  return listaUtil(reg.car_federal_itens, reg.car_federal);
}

export function listarDestinosRegistro(reg: RegistroAuditoria): string[] {
  return listaUtil(reg.fazenda_destino_itens, reg.fazenda_destino);
}

export function ehModuloConsultaComposta(modulo?: string | null): boolean {
  const chave = String(modulo || "").trim();
  return chave === "protocolo_primi" || chave === "boi_na_linha";
}

function textoCarFederal(car: string, compacto: boolean): string {
  if (!compacto || car.length <= 22) return `CAR Federal ${car}`;
  return `CAR Fed. …${car.slice(-8)}`;
}

function rotuloQuantidade(
  quantidade: number,
  singular: string,
  plural: string
): string {
  return quantidade === 1 ? `1 ${singular}` : `${quantidade} ${plural}`;
}

export function formatarStatusOuEvento(reg: RegistroAuditoria): string {
  const status = String(reg.status_geral || "").trim();
  if (!status) return "-";
  if (ROTULOS_STATUS[status]) return ROTULOS_STATUS[status];
  if (/^sem[_\s-]?restric/i.test(status)) return "Sem restrição";
  if (/^com[_\s-]?restric/i.test(status)) return "Com restrição";
  return status;
}

export function ehStatusAlerta(
  reg: RegistroAuditoria,
  statusTexto: string
): boolean {
  const bruto = `${reg.status_geral || ""} ${statusTexto}`;
  return /restric|reprovad|erro|falha|alerta/i.test(bruto);
}

export function listarAlvosRegistro(reg: RegistroAuditoria): string[] {
  const carsEst = listarCarsEstaduaisRegistro(reg);
  const carsFed = listarCarsFederaisRegistro(reg);
  const docs = listarDocumentosRegistro(reg);
  const fazendas = listarDestinosRegistro(reg);

  if (reg.modulo === "trabalho_escravo") return docs;
  if (reg.modulo === "analise_imovel_rural") {
    return carsEst.length > 0 ? carsEst : carsFed;
  }
  if (ehModuloConsultaComposta(reg.modulo)) {
    if (carsEst.length > 0) return carsEst;
    if (carsFed.length > 0) return carsFed;
    if (docs.length > 0) return docs;
    return fazendas;
  }

  if (carsEst.length > 0) return carsEst;
  if (docs.length > 0) return docs;
  if (fazendas.length > 0) return fazendas;
  return carsFed;
}

export function formatarAlvo(
  reg: RegistroAuditoria,
  _detalhes?: DetalhesAuditoria
): string {
  const alvos = listarAlvosRegistro(reg);
  if (alvos.length === 0) return "-";
  return alvos.length > 1 ? `${alvos[0]} +${alvos.length - 1}` : alvos[0];
}

export function tituloAlvo(reg: RegistroAuditoria): string {
  const alvos = listarAlvosRegistro(reg);
  return alvos.length > 0 ? alvos.join(", ") : "-";
}

export function montarPartesResumo(
  reg: RegistroAuditoria,
  detalhes: DetalhesAuditoria,
  compacto = true
): string[] {
  const docs = listarDocumentosRegistro(reg);
  const carsFed = listarCarsFederaisRegistro(reg);
  const fazendas = listarDestinosRegistro(reg);
  const partes: string[] = [];

  if (reg.modulo === "trabalho_escravo") {
    if (docs.length > 1) {
      partes.push(rotuloQuantidade(docs.length, "CPF/CNPJ", "CPF/CNPJ"));
    }
    const qtd = Number(reg.qtd_trabalho_escravo || 0);
    partes.push(rotuloQuantidade(qtd, "registro", "registros"));
    return partes;
  }

  if (reg.modulo === "analise_imovel_rural") {
    if (carsFed[0]) partes.push(textoCarFederal(carsFed[0], compacto));
    const total = Number(detalhes.total_registros || 0);
    if (total > 0) {
      partes.push(rotuloQuantidade(total, "registro", "registros"));
    }
    return partes.length > 0 ? partes : ["Consulta registrada"];
  }

  if (docs.length > 0) {
    partes.push(rotuloQuantidade(docs.length, "CPF/CNPJ", "CPF/CNPJ"));
  }

  const qtdAuxiliares =
    fazendas.length > 0
      ? fazendas.length
      : Number(reg.qtd_calculos_distancia || 0);
  if (qtdAuxiliares > 0) {
    partes.push(
      rotuloQuantidade(
        qtdAuxiliares,
        "propriedade auxiliar",
        "propriedades auxiliares"
      )
    );
  }

  if (partes.length > 0) return partes;

  if (carsFed[0]) return [textoCarFederal(carsFed[0], compacto)];

  const total = Number(detalhes.total_registros || 0);
  if (total > 0) return [rotuloQuantidade(total, "registro", "registros")];

  const erro = textoUtil(String(detalhes.erro || ""));
  if (erro) return [erro];

  return ["Consulta registrada"];
}

export function formatarResumoLimpo(
  reg: RegistroAuditoria,
  detalhes: DetalhesAuditoria
): string {
  return montarPartesResumo(reg, detalhes, false).join(" · ");
}
