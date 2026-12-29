// frontend/src/components/layout/Sidebar.tsx
import React, { useEffect, useRef, useState } from "react";
import {
  ChevronDown,
  Database,
  FileText,
  Leaf,
  LogOut,
  Map,
  Menu,
  Scale,
  Settings,
  ShieldCheck,
  Sprout,
  TreePine,
  Users,
  X,
  type LucideIcon,
  type LucideProps,
} from "lucide-react";
import { useSistema } from "../../contexts/SistemaContext";
import styles from "./Sidebar.module.css";

// O lucide-react não tem ícone de boi (o "Beef" é um bife), então este é
// desenhado aqui, no mesmo estilo de linha dos outros.
export const IconeBoi: React.FC<LucideProps> = ({
  size = 24,
  strokeWidth = 2,
  color = "currentColor",
}) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke={color}
    strokeWidth={strokeWidth}
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <path d="M7 6.5C5.5 6.5 3.5 5.5 3 3" />
    <path d="M17 6.5C18.5 6.5 20.5 5.5 21 3" />
    <path d="M6.9 9.2C5 8.6 3.2 9 2.5 10.6C4 11.8 5.6 11.8 7 11" />
    <path d="M17.1 9.2C19 8.6 20.8 9 21.5 10.6C20 11.8 18.4 11.8 17 11" />
    <path d="M7 6.5C9 5.8 15 5.8 17 6.5L16.3 14.5C17 15.5 17 17 17 18.5C17 20.5 15 21.5 12 21.5C9 21.5 7 20.5 7 18.5C7 17 7 15.5 7.7 14.5Z" />
    <path d="M9.5 10.5h.01M14.5 10.5h.01M10 18.5h.01M14 18.5h.01" />
  </svg>
);

export type IconeMenu = LucideIcon | React.FC<LucideProps>;

export type AbaSistema =
  | "inicio"
  | "protocolo_primi"
  | "boi_na_linha"
  | "analise_imovel_rural"
  | "trabalho_escravo"
  | "gestao_car_automatico"
  | "config_usuarios"
  | "config_auditoria"
  | "config_importar_banco"
  | "config_master_mapa";

export interface ItemMenuSafa {
  id: string;
  label: string;
  rota: AbaSistema;
  icone: IconeMenu;
}

export interface SubItemConfigSafa {
  id: string;
  label: string;
  rota: Extract<
    AbaSistema,
    | "config_usuarios"
    | "config_auditoria"
    | "config_importar_banco"
    | "config_master_mapa"
  >;
  icone: IconeMenu;
  apenasMaster?: boolean;
}

interface UsuarioSessao {
  id?: number;
  name?: string;
  login_id?: string;
  tipo?: string;
  acesso_car_automatico?: boolean;
}

interface SidebarProps {
  tituloSistema?: string;
  subtituloSistema?: string;
  itensMenu?: ItemMenuSafa[];
  subItensConfig?: SubItemConfigSafa[];
  rotaAtiva?: AbaSistema;
  onSelecionarRota?: (rota: AbaSistema) => void;
  usuario?: UsuarioSessao | null;
  onLogout?: () => void;
  children: React.ReactNode;
}

export const ITENS_MENU_SAFA: ItemMenuSafa[] = [
  {
    id: "protocolo_primi",
    label: "PROTOCOLO PRIMI",
    rota: "protocolo_primi",
    icone: Leaf,
  },
  {
    id: "boi_na_linha",
    label: "PROGRAMA BOI NA LINHA",
    rota: "boi_na_linha",
    icone: IconeBoi,
  },
  {
    id: "analise_imovel_rural",
    label: "ANÁLISE AMBIENTAL DE IMÓVEL RURAL",
    rota: "analise_imovel_rural",
    icone: Sprout,
  },
  {
    id: "trabalho_escravo",
    label: "TRABALHO ESCRAVO",
    rota: "trabalho_escravo",
    icone: Scale,
  },
  {
    id: "gestao_car_automatico",
    label: "GESTÃO CAR AUTOMÁTICO",
    rota: "gestao_car_automatico",
    icone: FileText,
  },
];

export const SUBITENS_CONFIG_SAFA: SubItemConfigSafa[] = [
  {
    id: "config_usuarios",
    label: "Usuários",
    rota: "config_usuarios",
    icone: Users,
  },
  {
    id: "config_auditoria",
    label: "Auditoria",
    rota: "config_auditoria",
    icone: ShieldCheck,
  },
  {
    id: "config_importar_banco",
    label: "Importar Banco de Dados",
    rota: "config_importar_banco",
    icone: Database,
  },
  {
    id: "config_master_mapa",
    label: "Mapa de Módulos",
    rota: "config_master_mapa",
    icone: Map,
    apenasMaster: true,
  },
];

const ROTAS_CONFIG = new Set<AbaSistema>([
  "config_usuarios",
  "config_auditoria",
  "config_importar_banco",
  "config_master_mapa",
]);

const ATRASO_FECHAR_SIDEBAR_MS = 150;
const ID_SUBMENU_CONFIG = "submenu-configuracoes";
const ATRASO_ABRIR_SUBMENU_MS = 180;

const ehFocoDeTeclado = (alvo: EventTarget): boolean => {
  try {
    return (alvo as HTMLElement).matches(":focus-visible");
  } catch {
    return false;
  }
};

export const Sidebar: React.FC<SidebarProps> = ({
  tituloSistema,
  subtituloSistema,
  itensMenu = ITENS_MENU_SAFA,
  subItensConfig = SUBITENS_CONFIG_SAFA,
  rotaAtiva = "inicio",
  onSelecionarRota = () => {},
  usuario,
  onLogout = () => {},
  children,
}) => {
  const sistema = useSistema();
  const tituloExibido = tituloSistema ?? sistema.tituloComVersao;
  const subtituloExibido = subtituloSistema ?? sistema.subtitulo;
  const [hoverSidebar, setHoverSidebar] = useState(false);
  const [mobileAberta, setMobileAberta] = useState(false);
  const [submenuConfigAberto, setSubmenuConfigAberto] = useState(
    ROTAS_CONFIG.has(rotaAtiva)
  );
  const timerFecharRef = useRef<number | null>(null);
  const timerAbrirConfigRef = useRef<number | null>(null);
  const mouseDentroRef = useRef(false);

  const emRotaConfig = ROTAS_CONFIG.has(rotaAtiva);

  useEffect(() => {
    setSubmenuConfigAberto(emRotaConfig);
  }, [emRotaConfig]);

  useEffect(() => {
    return () => {
      if (timerFecharRef.current !== null) {
        window.clearTimeout(timerFecharRef.current);
      }
      if (timerAbrirConfigRef.current !== null) {
        window.clearTimeout(timerAbrirConfigRef.current);
      }
    };
  }, []);

  const listaMenu = Array.isArray(itensMenu) ? itensMenu : ITENS_MENU_SAFA;

  const perfil = (usuario?.tipo || "").toLowerCase();
  const ehMaster = perfil === "master";
  const podeAcessarConfig = ehMaster || perfil === "gerente";

  const listaSubConfig = (
    Array.isArray(subItensConfig) ? subItensConfig : SUBITENS_CONFIG_SAFA
  ).filter((sub) => !sub.apenasMaster || ehMaster);

  const limparTimerFechar = () => {
    if (timerFecharRef.current !== null) {
      window.clearTimeout(timerFecharRef.current);
      timerFecharRef.current = null;
    }
  };

  const handleSidebarEnter = () => {
    limparTimerFechar();
    setHoverSidebar(true);
  };

  const handleSidebarLeave = () => {
    limparTimerFechar();
    timerFecharRef.current = window.setTimeout(() => {
      setHoverSidebar(false);
      if (!emRotaConfig) {
        setSubmenuConfigAberto(false);
      }
      timerFecharRef.current = null;
    }, ATRASO_FECHAR_SIDEBAR_MS);
  };

  const handleSidebarFocus = (e: React.FocusEvent<HTMLElement>) => {
    if (ehFocoDeTeclado(e.target)) {
      handleSidebarEnter();
    }
  };

  const handleSidebarBlur = (e: React.FocusEvent<HTMLElement>) => {
    if (mouseDentroRef.current) {
      return;
    }
    if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
      handleSidebarLeave();
    }
  };

  const limparTimerAbrirConfig = () => {
    if (timerAbrirConfigRef.current !== null) {
      window.clearTimeout(timerAbrirConfigRef.current);
      timerAbrirConfigRef.current = null;
    }
  };

  const handleConfigEnter = () => {
    if (!podeAcessarConfig) {
      return;
    }
    limparTimerAbrirConfig();
    timerAbrirConfigRef.current = window.setTimeout(() => {
      setSubmenuConfigAberto(true);
      timerAbrirConfigRef.current = null;
    }, ATRASO_ABRIR_SUBMENU_MS);
  };

  const handleConfigLeave = () => {
    limparTimerAbrirConfig();
    if (!emRotaConfig) {
      setSubmenuConfigAberto(false);
    }
  };

  const handleConfigFocus = (e: React.FocusEvent<HTMLElement>) => {
    if (podeAcessarConfig && ehFocoDeTeclado(e.target)) {
      limparTimerAbrirConfig();
      setSubmenuConfigAberto(true);
    }
  };

  const handleConfigBlur = (e: React.FocusEvent<HTMLElement>) => {
    if (
      !emRotaConfig &&
      !e.currentTarget.contains(e.relatedTarget as Node | null)
    ) {
      setSubmenuConfigAberto(false);
    }
  };

  const handleNavegar = (rota: AbaSistema) => {
    limparTimerFechar();
    limparTimerAbrirConfig();
    mouseDentroRef.current = false;
    setHoverSidebar(false);
    setMobileAberta(false);
    if (!ROTAS_CONFIG.has(rota)) {
      setSubmenuConfigAberto(false);
    }
    onSelecionarRota(rota);
  };

  const handleToggleConfig = () => {
    limparTimerAbrirConfig();
    if (emRotaConfig) {
      setSubmenuConfigAberto(true);
      return;
    }
    const temHover =
      typeof window !== "undefined" &&
      window.matchMedia("(hover: hover)").matches;
    if (temHover) {
      setSubmenuConfigAberto(true);
      return;
    }
    setSubmenuConfigAberto((prev) => !prev);
  };

  const mostrarSubmenu = podeAcessarConfig && submenuConfigAberto;

  const nomeExibicao = usuario?.name || usuario?.login_id || "Usuário";
  const inicialAvatar = nomeExibicao.trim().charAt(0).toUpperCase() || "S";

  return (
    <div className={styles.shell}>
      <header className={styles.topbarMobile}>
        <div className={styles.mobileTitleGroup}>
          <span className={styles.brandBadge}>
            <TreePine aria-hidden="true" strokeWidth={1.75} />
          </span>
          <span>{tituloExibido}</span>
        </div>
        <button
          type="button"
          className={styles.menuBtnMobile}
          aria-label={mobileAberta ? "Fechar menu" : "Abrir menu"}
          aria-expanded={mobileAberta}
          onClick={() => setMobileAberta((prev) => !prev)}
        >
          {mobileAberta ? (
            <X aria-hidden="true" strokeWidth={1.75} />
          ) : (
            <Menu aria-hidden="true" strokeWidth={1.75} />
          )}
        </button>
      </header>

      {mobileAberta && (
        <div
          className={styles.backdrop}
          onClick={() => setMobileAberta(false)}
          aria-hidden="true"
        />
      )}

      <aside
        className={[
          styles.sidebar,
          hoverSidebar ? styles.sidebarExpandida : "",
          mobileAberta ? styles.sidebarAbertaMobile : "",
        ]
          .filter(Boolean)
          .join(" ")}
        onMouseEnter={() => {
          mouseDentroRef.current = true;
          handleSidebarEnter();
        }}
        onMouseLeave={() => {
          mouseDentroRef.current = false;
          handleSidebarLeave();
        }}
        onFocus={handleSidebarFocus}
        onBlur={handleSidebarBlur}
      >
        <button
          type="button"
          className={styles.brandRow}
          onClick={() => handleNavegar("inicio")}
          title="Ir para Início"
          aria-label="Ir para Início"
        >
          <span className={styles.brandBadge}>
            <TreePine aria-hidden="true" strokeWidth={1.75} />
          </span>
          <span className={styles.brandText}>
            <span className={styles.brandTitle}>{tituloExibido}</span>
            <span className={styles.brandSub}>{subtituloExibido}</span>
          </span>
        </button>

        <nav className={styles.navList} aria-label="Menu principal">
          {listaMenu.map((item) => {
            const ativo = rotaAtiva === item.rota;
            const Icone = item.icone;
            return (
              <button
                key={item.id}
                type="button"
                className={[styles.navItem, ativo ? styles.navItemAtivo : ""]
                  .filter(Boolean)
                  .join(" ")}
                aria-current={ativo ? "page" : undefined}
                onClick={() => handleNavegar(item.rota)}
                title={item.label}
              >
                <span className={styles.navIcon} aria-hidden="true">
                  <Icone strokeWidth={1.75} />
                </span>
                <span className={styles.navLabel}>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className={styles.footerBox}>
          {podeAcessarConfig && (
            <div
              className={styles.configBloco}
              onMouseEnter={handleConfigEnter}
              onMouseLeave={handleConfigLeave}
              onFocus={handleConfigFocus}
              onBlur={handleConfigBlur}
            >
              <button
                type="button"
                className={[
                  styles.navItem,
                  styles.configBtn,
                  emRotaConfig ? styles.navItemAtivo : "",
                ]
                  .filter(Boolean)
                  .join(" ")}
                aria-expanded={mostrarSubmenu}
                aria-controls={ID_SUBMENU_CONFIG}
                onClick={handleToggleConfig}
                title="Configurações"
              >
                <span className={styles.navIcon} aria-hidden="true">
                  <Settings strokeWidth={1.75} />
                </span>
                <span className={styles.navLabel}>CONFIGURAÇÕES</span>
                <span
                  className={[
                    styles.chevron,
                    mostrarSubmenu ? styles.chevronAberta : "",
                  ]
                    .filter(Boolean)
                    .join(" ")}
                  aria-hidden="true"
                >
                  <ChevronDown strokeWidth={2} />
                </span>
              </button>

              <div
                id={ID_SUBMENU_CONFIG}
                className={[
                  styles.submenuWrap,
                  mostrarSubmenu ? styles.submenuWrapAberto : "",
                ]
                  .filter(Boolean)
                  .join(" ")}
                aria-hidden={!mostrarSubmenu}
              >
                <div className={styles.submenuInner}>
                  <div
                    className={styles.submenuLista}
                    role="group"
                    aria-label="Submenu de Configurações"
                  >
                    {listaSubConfig.map((sub) => {
                      const subAtivo = rotaAtiva === sub.rota;
                      const IconeSub = sub.icone;
                      return (
                        <button
                          key={sub.id}
                          type="button"
                          tabIndex={mostrarSubmenu ? 0 : -1}
                          className={[
                            styles.subItem,
                            subAtivo ? styles.subItemAtivo : "",
                          ]
                            .filter(Boolean)
                            .join(" ")}
                          aria-current={subAtivo ? "page" : undefined}
                          onClick={() => handleNavegar(sub.rota)}
                          title={sub.label}
                        >
                          <span className={styles.subIcon} aria-hidden="true">
                            <IconeSub strokeWidth={1.75} />
                          </span>
                          <span className={styles.subLabel}>{sub.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}

          <div className={styles.userCard}>
            <div className={styles.userAvatar}>{inicialAvatar}</div>
            <div className={styles.userMeta}>
              <span className={styles.userName}>{nomeExibicao}</span>
              <span className={styles.userRole}>
                {usuario?.tipo || "operador"}
              </span>
            </div>
          </div>

          <button
            type="button"
            className={styles.logoutBtn}
            onClick={onLogout}
            title="Sair do sistema"
            aria-label="Sair do sistema"
          >
            <span aria-hidden="true">
              <LogOut strokeWidth={1.75} />
            </span>
            <span className={styles.logoutText}>Sair</span>
          </button>
        </div>
      </aside>

      <main className={styles.mainContent}>{children}</main>
    </div>
  );
};