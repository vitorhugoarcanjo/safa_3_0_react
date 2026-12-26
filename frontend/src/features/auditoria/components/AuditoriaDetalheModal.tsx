import React from "react";
import { X } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import {
  ehModuloConsultaComposta,
  ehStatusAlerta,
  extrairDetalhesRegistro,
  formatarAlvo,
  formatarStatusOuEvento,
  listarCarsEstaduaisRegistro,
  listarCarsFederaisRegistro,
  listarDestinosRegistro,
  listarDocumentosRegistro,
} from "../exibicao";
import type { RegistroAuditoria } from "../types";
import styles from "./AuditoriaDetalheModal.module.css";

interface AuditoriaDetalheModalProps {
  registro: RegistroAuditoria | null;
  onFechar: () => void;
}

const ListaValores: React.FC<{
  titulo: string;
  itens: string[];
}> = ({ titulo, itens }) => (
  <div className={styles.boxDetalhe}>
    <span className={styles.rotulo}>
      {titulo} ({itens.length})
    </span>
    {itens.length > 0 ? (
      <ul
        className={`${styles.listaVisual} ${
          itens.length > 5 ? styles.listaRolavel : ""
        }`}
      >
        {itens.map((item, idx) => (
          <li key={`${titulo}-${idx}-${item}`} className={styles.linhaVisual}>
            <span className={styles.indiceItem}>{idx + 1}.</span>
            <strong className={styles.textoItem}>{item}</strong>
          </li>
        ))}
      </ul>
    ) : (
      <p className={styles.valorTexto}>-</p>
    )}
  </div>
);

export const AuditoriaDetalheModal: React.FC<AuditoriaDetalheModalProps> = ({
  registro,
  onFechar,
}) => {
  if (!registro) return null;

  const detalhes = extrairDetalhesRegistro(registro);
  const eventoLabel = formatarStatusOuEvento(registro);
  const eventoAlerta = ehStatusAlerta(registro, eventoLabel);
  const alvoTexto = formatarAlvo(registro);

  const docs = listarDocumentosRegistro(registro);
  const carsEst = listarCarsEstaduaisRegistro(registro);
  const carsFed = listarCarsFederaisRegistro(registro);
  const destinos = listarDestinosRegistro(registro);
  const consultaComposta = ehModuloConsultaComposta(registro.modulo);

  const extras: Array<{ rotulo: string; valor: string }> = [];
  if (registro.qtd_calculos_distancia && destinos.length === 0) {
    extras.push({
      rotulo: "Propriedades auxiliares",
      valor: String(registro.qtd_calculos_distancia),
    });
  }
  if (registro.modulo === "trabalho_escravo") {
    extras.push({
      rotulo: "Registros encontrados",
      valor: String(registro.qtd_trabalho_escravo || 0),
    });
  }
  if (detalhes.total_registros !== undefined && detalhes.total_registros !== null) {
    extras.push({
      rotulo: "Total de registros",
      valor: String(detalhes.total_registros),
    });
  }
  if (detalhes.aprovado_geral !== undefined && detalhes.aprovado_geral !== null) {
    extras.push({
      rotulo: "Aprovado geral",
      valor: detalhes.aprovado_geral ? "Sim" : "Não",
    });
  }
  if (detalhes.arquivo_gpkg) {
    extras.push({ rotulo: "Arquivo da base", valor: String(detalhes.arquivo_gpkg) });
  }
  if (detalhes.data_base) {
    extras.push({ rotulo: "Data da base", valor: String(detalhes.data_base) });
  }
  if (detalhes.erro) {
    extras.push({ rotulo: "Erro", valor: String(detalhes.erro) });
  }
  if (registro.ip_address) {
    extras.push({ rotulo: "IP", valor: registro.ip_address });
  }

  return (
    <Modal
      isOpen={Boolean(registro)}
      onClose={onFechar}
      size="xl"
      title={`Detalhes da Auditoria · ${registro.modulo_formatado || registro.modulo}`}
      subtitle="Registro completo da consulta selecionada."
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
            <span className={styles.label}>Status</span>
            <span
              className={`${styles.badgeEvento} ${
                eventoAlerta ? styles.tomPerigo : styles.tomPrimario
              }`}
            >
              {eventoLabel}
            </span>
          </div>
        </div>

        <div className={styles.secaoItens}>
          <h4 className={styles.subtituloSecao}>
            Parâmetros e resultados da consulta
          </h4>

          {(carsEst.length > 0 || carsFed.length > 0) && (
            <div className={styles.gridCarTopo}>
              <div className={styles.boxCar}>
                <span className={styles.rotulo}>CAR Estadual</span>
                <strong className={styles.valorDestaque}>
                  {carsEst.join(", ") || "-"}
                </strong>
              </div>
              <div className={styles.boxCar}>
                <span className={styles.rotulo}>CAR Federal</span>
                <strong className={styles.valorDestaque}>
                  {carsFed.join(", ") || "-"}
                </strong>
              </div>
            </div>
          )}

          {(consultaComposta ||
            registro.modulo === "trabalho_escravo" ||
            docs.length > 0 ||
            destinos.length > 0) && (
            <div className={styles.gridDetalhes}>
              {(consultaComposta ||
                registro.modulo === "trabalho_escravo" ||
                docs.length > 0) && (
                <ListaValores titulo="CPF / CNPJ" itens={docs} />
              )}
              {(consultaComposta || destinos.length > 0) && (
                <ListaValores
                  titulo="Propriedades auxiliares"
                  itens={destinos}
                />
              )}
            </div>
          )}

          {extras.length > 0 && (
            <div className={styles.itensGrid}>
              {extras.map((item) => (
                <div key={item.rotulo} className={styles.itemParametro}>
                  <span className={styles.label}>{item.rotulo}</span>
                  <p className={styles.textoBloco}>{item.valor}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
};
