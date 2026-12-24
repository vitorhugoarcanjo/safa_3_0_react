// frontend/src/features/master_mapa/components/GuiaModuloModal.tsx
import React from "react";
import { Button } from "../../../components/ui/button/Button";
import { Modal } from "../../../components/ui/modal/Modal";
import type { ModuleMapItem } from "../types";
import styles from "./GuiaModuloModal.module.css";

interface GuiaModuloModalProps {
  isOpen: boolean;
  modulo: ModuleMapItem | null;
  tituloModulo: string;
  resumoModulo: string;
  podeRegenerar: boolean;
  onClose: () => void;
}

export const GuiaModuloModal: React.FC<GuiaModuloModalProps> = ({
  isOpen,
  modulo,
  tituloModulo,
  resumoModulo,
  podeRegenerar,
  onClose,
}) => {
  if (!modulo) return null;

  const totalArquivosFront =
    modulo.pages.length + modulo.hooks.length + modulo.apis.length;

  return (
    <Modal
      isOpen={isOpen}
      title={`Guia do módulo • ${tituloModulo}`}
      subtitle={`${modulo.slug} — o que faz, o que ajustar e o que evitar`}
      size="lg"
      onClose={onClose}
      footer={
        <Button type="button" variant="primary" size="sm" onClick={onClose}>
          Entendi
        </Button>
      }
    >
      <div className={styles.corpo}>
        <section className={styles.bloco}>
          <h4 className={styles.tituloSecao}>Para que serve esta tela</h4>
          <p className={styles.texto}>
            {resumoModulo} Aqui você vê o retrato real do módulo (
            <strong>{totalArquivosFront}</strong> artefato(s) de front,{" "}
            <strong>{modulo.apiEndpoints.length}</strong> endpoint(s) mapeado(s) e{" "}
            <strong>{modulo.backendRoutes.length}</strong> rota(s) vinculada(s)).
          </p>
        </section>

        <section className={styles.bloco}>
          <h4 className={styles.tituloSecao}>O que você pode fazer e ajustar</h4>
          <ul className={styles.lista}>
            <li>
              <strong>Filtrar rápido:</strong> use a busca por slug, endpoint{" "}
              <code>/api/</code>, hook ou arquivo antes de sair abrindo pastas.
            </li>
            <li>
              <strong>Atualizar leitura:</strong> clique em <em>Atualizar</em> para
              reler o <code>module-map.json</code> sem reescanear o disco.
            </li>
            <li>
              <strong>Regenerar (só local/dev):</strong>{" "}
              {podeRegenerar
                ? "habilitado neste ambiente; use após criar/remover rotas, hooks ou MODULE.md."
                : "bloqueado neste ambiente (modo leitura); rode o scanner localmente ou no CI."}
            </li>
            <li>
              <strong>Documentar com honestidade:</strong> edite o{" "}
              <code>MODULE.md</code> do módulo quando mudar contrato, regra de
              bloqueio ou dependência crítica.
            </li>
          </ul>
        </section>

        <section className={styles.bloco}>
          <h4 className={styles.tituloSecao}>O que NÃO fazer</h4>
          <ul className={styles.listaAlerta}>
            <li>
              <strong>Não tratar o mapa como verdade absoluta:</strong> regex/scanner
              pode errar prefixo dinâmico ou rota fora do padrão; confirme o arquivo
              antes de refatorar.
            </li>
            <li>
              <strong>Não escrever “mundo ideal” no MODULE.md:</strong> registre o
              estado real (inclusive gambiarras) e deixe melhorias futuras em um
              bloco separado.
            </li>
            <li>
              <strong>Não ligar regeneração irrestrita em produção:</strong> mantenha{" "}
              <code>SAFA_ALLOW_MAPA_REGENERATE=false</code> fora do seu PC.
            </li>
            <li>
              <strong>Não versionar segredos ou bancos locais:</strong> respeite o{" "}
              <code>.gitignore</code> da raiz.
            </li>
          </ul>
        </section>

        <section className={styles.bloco}>
          <h4 className={styles.tituloSecao}>Checklist antes de pedir revisão à IA</h4>
          <p className={styles.textoMuted}>
            Leve o caminho em <code>{modulo.path}</code>, as rotas listadas em{" "}
            <em>Rotas Backend vinculadas</em> e o trecho relevante do{" "}
            <code>MODULE.md</code> (se existir).
          </p>
        </section>
      </div>
    </Modal>
  );
};