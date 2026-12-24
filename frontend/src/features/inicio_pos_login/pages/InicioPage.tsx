// frontend/src/features/inicio_pos_login/pages/InicioPage.tsx
import React from "react";
import { ArrowRight } from "lucide-react";
import { Button } from "../../../components/ui/button/Button";
import styles from "./InicioPage.module.css";

// Aceita ícones do lucide-react e ícones próprios (ex.: IconeBoi da Sidebar).
type IconeAtalho = React.ComponentType<{ size?: number; strokeWidth?: number }>;

export interface AtalhoModulo {
  id: string;
  titulo: string;
  descricao: string;
  rota: string;
  labelBotao?: string;
  /** Opcional: ícone exibido no card. Sem ele, o card mostra só o título. */
  icone?: IconeAtalho;
}

interface InicioPageProps {
  nomeUsuario?: string;
  atalhos?: AtalhoModulo[];
  onAbrirRota?: (rota: string) => void;
}

const obterSaudacao = (agora: Date = new Date()): string => {
  const hora = agora.getHours();
  if (hora >= 5 && hora < 12) return "Bom dia";
  if (hora >= 12 && hora < 18) return "Boa tarde";
  return "Boa noite";
};

export const InicioPage: React.FC<InicioPageProps> = ({
  nomeUsuario = "Usuário",
  atalhos = [],
  onAbrirRota = () => {},
}) => {
  const listaAtalhos = Array.isArray(atalhos) ? atalhos : [];

  return (
    <section className={styles.pagina}>
      <div className={styles.container}>
        <div className={styles.heroCard}>
          <span className={styles.pill}>Ambiente Florestal Ativo</span>
          {/* O h1 da página fica no AppHeader; aqui usamos h2 */}
          <h2 className={styles.titulo}>
            {obterSaudacao()}, {nomeUsuario}
          </h2>
          <p className={styles.subtitulo}>
            Selecione um módulo no menu ou nos atalhos abaixo para iniciar.
          </p>
        </div>

        {listaAtalhos.length === 0 ? (
          <div className={styles.estadoGuia}>
            <strong>Nenhum módulo disponível</strong>
            <span>Seu perfil ainda não tem módulos liberados.</span>
          </div>
        ) : (
          <div className={styles.gridModulos}>
            {listaAtalhos.map((item) => {
              const Icone = item.icone;

              return (
                <article key={item.id} className={styles.moduloCard}>
                  <div className={styles.moduloTopo}>
                    {Icone ? (
                      <span className={styles.moduloIcone} aria-hidden="true">
                        <Icone size={20} strokeWidth={1.75} />
                      </span>
                    ) : null}
                    <h3 className={styles.moduloTitulo}>{item.titulo}</h3>
                  </div>

                  <p className={styles.moduloDescricao}>{item.descricao}</p>

                  <div className={styles.moduloAcao}>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={() => onAbrirRota(item.rota)}
                    >
                      <span>{item.labelBotao || "Abrir módulo"}</span>
                      <ArrowRight size={14} strokeWidth={1.75} aria-hidden="true" />
                    </Button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
};