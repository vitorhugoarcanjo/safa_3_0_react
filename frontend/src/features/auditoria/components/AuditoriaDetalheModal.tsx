// frontend/src/features/auditoria/components/AuditoriaDetalheModal.tsx
import React from "react";
import { ArrowRight, X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type { DetalhesAuditoria, RegistroAuditoria } from "../types";
import styles from "./AuditoriaDetalheModal.module.css";

interface AuditoriaDetalheModalProps {
  registro: RegistroAuditoria | null;
  onFechar: () => void;
}

const ROTULOS_CAMPOS: Record<string, string> = {
  name: "Nome",
  email: "E-mail",
  telefone: "Telefone",
  endereco: "Endereço",
  tipo: "Perfil",
  acesso_car_automatico: "CAR Auto",
  ativo: "Situação",
  password: "Senha",
};

const ROTULOS_EVENTO: Record<string, string> = {
  USUARIO_CRIADO: "Usuário criado",
  USUARIO_EDITADO: "Usuário editado",
  USUARIO_INATIVADO: "Usuário inativado",
  USUARIO_REATIVADO: "Usuário reativado",
};

function parseObjeto(valor: unknown): Record<string, unknown> {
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

function formatarValor(campo: string, valor: unknown): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (campo === "ativo") {
    return valor === true || valor === 1 || valor === "1" ? "Ativo" : "Inativo";
  }
  if (campo === "acesso_car_automatico") {
    return valor === true || valor === 1 || valor === "1" ? "Sim" : "Não";
  }
  if (typeof valor === "boolean") {
    return valor ? "Sim" : "Não";
  }
  return String(valor);
}

export const AuditoriaDetalheModal: React.FC<AuditoriaDetalheModalProps> = ({
  registro,
  onFechar,
}) => {
  if (!registro) return null;

  const detalhes = (
    Object.keys(parseObjeto(registro.detalhes)).length > 0
      ? parseObjeto(registro.detalhes)
      : parseObjeto(registro.detalhes_json)
  ) as DetalhesAuditoria;

  const ehUsuario = registro.modulo === "config_usuarios";
  const evento = (ehUsuario ? registro.acao : null) || registro.status_geral || "-";
  const eventoLabel = ROTULOS_EVENTO[evento] || evento;
  const eventoAlerta = /inativad|erro|falha|bloquead|restric|reprovad/i.test(
    evento.replace(/^sem[_\s-]?restric/i, "")
  );

  const alteracoesObj = parseObjeto(detalhes.alteracoes);
  const diffs = Object.entries(alteracoesObj)
    .filter(([campo]) => {
      if (
        (evento === "USUARIO_INATIVADO" || evento === "USUARIO_REATIVADO") &&
        campo === "ativo"
      ) {
        return false;
      }
      return true;
    })
    .map(([campo, diffRaw]) => {
      const diff = parseObjeto(diffRaw);
      return {
        campo,
        rotulo: ROTULOS_CAMPOS[campo] || campo,
        antes: formatarValor(campo, diff.antes),
        depois: formatarValor(campo, diff.depois),
      };
    });

  const alvoTexto = ehUsuario
    ? [detalhes.alvo_nome, detalhes.alvo_login ? `(${detalhes.alvo_login})` : ""]
        .filter(Boolean)
        .join(" ") || "-"
    : registro.fazenda_destino_itens?.join(", ") || registro.fazenda_destino || "-";

  return (
    <Modal
      isOpen={Boolean(registro)}
      onClose={onFechar}
      size="xl"
      title={`Detalhes da Auditoria · ${registro.modulo_formatado || registro.modulo}`}
      subtitle="Registro completo do evento selecionado."
      footer={
        <Button type="button" variant="primary" size="sm" onClick={onFechar}>
          <X size={14} strokeWidth={1.75} />
          Fechar
        </Button>
      }
    >
      <div className={styles.container}>
        <div className={styles.metaGrid}>
          <div className={styles.metaItem}>
            <span className={styles.label}>Data / Hora</span>
            <strong className={styles.valor}>{registro.timestamp || "-"}</strong>
          </div>
          <div className={styles.metaItem}>
            <span className={styles.label}>Executado por</span>
            <strong
              className={styles.valor}
              title={`${registro.usuario_nome} (${registro.usuario_tipo || "-"})`}
            >
              {registro.usuario_nome} ({registro.usuario_tipo || "-"})
            </strong>
          </div>
          <div className={styles.metaItem}>
            <span className={styles.label}>Alvo / Referência</span>
            <strong className={styles.valor} title={alvoTexto}>
              {alvoTexto}
            </strong>
          </div>
          <div className={styles.metaItem}>
            <span className={styles.label}>Evento / Status</span>
            <span
              className={`${styles.badgeEvento} ${
                eventoAlerta ? styles.tomPerigo : styles.tomPrimario
              }`}
            >
              {eventoLabel}
            </span>
          </div>
        </div>

        {diffs.length > 0 && (
          <div className={styles.secaoDiff}>
            <h4 className={styles.subtituloSecao}>Alterações registradas</h4>
            <div className={styles.listaDiff}>
              {diffs.map((item) => (
                <div key={item.campo} className={styles.linhaDiff}>
                  <span className={styles.campoDiff}>{item.rotulo}</span>
                  <div className={styles.colunasDiff}>
                    <div className={styles.boxAntes}>
                      <span className={styles.tagMini}>Antes</span>
                      <span className={styles.textoDiff}>{item.antes}</span>
                    </div>
                    <ArrowRight size={14} strokeWidth={1.75} className={styles.seta} />
                    <div className={styles.boxDepois}>
                      <span className={styles.tagMini}>Depois</span>
                      <span className={styles.textoDiff}>{item.depois}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {!ehUsuario && (
          <div className={styles.secaoItens}>
            <h4 className={styles.subtituloSecao}>Parâmetros e resultados da consulta</h4>
            <div className={styles.itensGrid}>
              <div className={styles.itemParametro}>
                <span className={styles.label}>CPF / CNPJ</span>
                <p className={styles.textoBloco}>
                  {registro.cnpjcpf_itens?.join(", ") || registro.cnpjcpf || "-"}
                </p>
              </div>
              <div className={styles.itemParametro}>
                <span className={styles.label}>CAR Estadual</span>
                <p className={styles.textoBloco}>
                  {registro.car_estadual_itens?.join(", ") ||
                    registro.car_estadual ||
                    "-"}
                </p>
              </div>
              <div className={styles.itemParametro}>
                <span className={styles.label}>CAR Federal</span>
                <p className={styles.textoBloco}>
                  {registro.car_federal_itens?.join(", ") ||
                    registro.car_federal ||
                    "-"}
                </p>
              </div>
              <div className={styles.itemParametro}>
                <span className={styles.label}>Fazendas destino</span>
                <p className={styles.textoBloco}>
                  {registro.fazenda_destino_itens?.join(", ") ||
                    registro.fazenda_destino ||
                    "-"}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
};