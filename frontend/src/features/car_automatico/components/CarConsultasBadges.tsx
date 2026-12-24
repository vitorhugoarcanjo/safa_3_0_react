// frontend/src/features/car_automatico/components/CarConsultasBadges.tsx
import React from "react";
import { Check } from "lucide-react";
import type { CampoConsultaCar } from "../hooks/useCarAutomatico";
import styles from "./CarConsultasBadges.module.css";

export interface CarConsultasFlags {
  id?: number;
  consultar_tela_3?: number | boolean | null;
  consultar_primi?: number | boolean | null;
  consultar_monitoramento?: number | boolean | null;
}

interface CarConsultasBadgesProps {
  car: CarConsultasFlags;
  disabled?: boolean;
  onAlternarConsulta?: (id: number, campo: CampoConsultaCar) => Promise<boolean> | void;
}

interface OpcaoConsulta {
  campo: CampoConsultaCar;
  sigla: string;
  nomeCompleto: string;
}

const OPCOES_CONSULTA: OpcaoConsulta[] = [
  { campo: "consultar_tela_3", sigla: "BNL", nomeCompleto: "Boi na Linha" },
  { campo: "consultar_primi", sigla: "PRIMI", nomeCompleto: "Protocolo PRIMI" },
  { campo: "consultar_monitoramento", sigla: "MON", nomeCompleto: "Monitoramento" },
];

const isFlagAtiva = (valor: number | boolean | null | undefined): boolean =>
  valor === true || Number(valor) === 1;

export const CarConsultasBadges: React.FC<CarConsultasBadgesProps> = ({
  car,
  disabled = false,
  onAlternarConsulta,
}) => {
  const podeAlternar = Boolean(onAlternarConsulta && typeof car.id === "number");

  return (
    <div className={styles.grupo} role="group" aria-label="Consultas do CAR">
      {OPCOES_CONSULTA.map((opcao) => {
        const ativa = isFlagAtiva(car[opcao.campo]);

        if (!podeAlternar) {
          if (!ativa) return null;
          return (
            <span
              key={opcao.campo}
              className={`${styles.chip} ${styles.chipAtivo}`}
              title={`${opcao.nomeCompleto} marcado`}
            >
              <Check size={11} strokeWidth={2.5} aria-hidden="true" />
              <span>{opcao.sigla}</span>
            </span>
          );
        }

        return (
          <button
            key={opcao.campo}
            type="button"
            disabled={disabled}
            aria-pressed={ativa}
            title={`${opcao.nomeCompleto}: ${
              ativa
                ? "marcado (clique para desmarcar)"
                : "desmarcado (clique para marcar)"
            }`}
            className={`${styles.chip} ${styles.chipBotao} ${
              ativa ? styles.chipAtivo : styles.chipInativo
            }`}
            onClick={() => {
              if (typeof car.id === "number" && onAlternarConsulta) {
                void onAlternarConsulta(car.id, opcao.campo);
              }
            }}
          >
            {ativa ? (
              <Check size={11} strokeWidth={2.5} aria-hidden="true" />
            ) : null}
            <span>{opcao.sigla}</span>
          </button>
        );
      })}
    </div>
  );
};