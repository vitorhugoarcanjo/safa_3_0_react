// frontend/src/features/protocolo-primi/hooks/useRelatorioProtocoloPrimi.ts
import { useEffect, useRef, useState } from "react";
import { useToastContext } from "../../../contexts/ToastContext";
import { baixarRelatorioPdfProtocoloPrimi } from "../api";
import type { ConsultaProtocoloPrimiPayload } from "../types";
import {
  MAX_CAR_ESTADUAL,
  MAX_CAR_FEDERAL,
  normalizarCodigoCar,
  normalizarDocumento,
} from "./useConsultaProtocoloPrimi";

interface ContextoRelatorioProtocoloPrimi {
  resultado: ConsultaProtocoloPrimiPayload | null;
  carEstadual: string;
  carFederal: string;
  cnpjcpf: string;
  ultimaConsulta: {
    carEstadual: string;
    carFederal: string;
    cnpjcpf: string;
  };
  ocupadoExterno: boolean;
}

export function useRelatorioProtocoloPrimi({
  resultado,
  carEstadual,
  carFederal,
  cnpjcpf,
  ultimaConsulta,
  ocupadoExterno,
}: ContextoRelatorioProtocoloPrimi) {
  const { toastSuccess, toastWarning, toastError } = useToastContext();

  const [gerandoRelatorio, setGerandoRelatorio] = useState(false);

  const montadoRef = useRef(true);
  const relatorioAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    montadoRef.current = true;
    return () => {
      montadoRef.current = false;
      relatorioAbortRef.current?.abort();
    };
  }, []);

  const cancelarRelatorio = () => {
    relatorioAbortRef.current?.abort();
  };

  const gerarRelatorio = async () => {
    if (ocupadoExterno || gerandoRelatorio || !resultado) return;

    const estadualRef = normalizarCodigoCar(
      resultado.car_estadual || ultimaConsulta.carEstadual || carEstadual,
      MAX_CAR_ESTADUAL
    );
    const federalRef = normalizarCodigoCar(
      resultado.car_federal || ultimaConsulta.carFederal || carFederal,
      MAX_CAR_FEDERAL
    );
    const docRef = normalizarDocumento(
      resultado.cnpjcpf || ultimaConsulta.cnpjcpf || cnpjcpf
    );

    if (!estadualRef && !federalRef) {
      toastWarning(
        "Consulte um CAR Estadual ou Federal antes de gerar o relatório."
      );
      return;
    }

    relatorioAbortRef.current?.abort();
    const controller = new AbortController();
    relatorioAbortRef.current = controller;

    setGerandoRelatorio(true);
    let objectUrl: string | null = null;

    try {
      const blob = await baixarRelatorioPdfProtocoloPrimi(
        {
          carEstadual: estadualRef,
          carFederal: federalRef,
          cnpjcpf: docRef,
        },
        controller.signal
      );

      if (!montadoRef.current) return;

      objectUrl = URL.createObjectURL(blob);
      const abaPdf = window.open(objectUrl, "_blank", "noopener,noreferrer");
      if (!abaPdf) {
        const link = document.createElement("a");
        link.href = objectUrl;
        link.download = "relatorio_protocolo_primi.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
      }

      toastSuccess("Relatório PDF gerado com sucesso.");
      window.setTimeout(() => {
        if (objectUrl) URL.revokeObjectURL(objectUrl);
      }, 60_000);
    } catch (err) {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
      if (!montadoRef.current) return;
      if (err instanceof DOMException && err.name === "AbortError") return;

      const msgErro =
        err instanceof Error && err.message
          ? err.message
          : "Não foi possível gerar o relatório PDF do Protocolo Primi.";
      toastError(msgErro);
    } finally {
      if (montadoRef.current) {
        setGerandoRelatorio(false);
      }
    }
  };

  return {
    gerandoRelatorio,
    gerarRelatorio,
    cancelarRelatorio,
  };
}