// frontend/src/App.tsx
////////////////////////////////////////////
// --- Raiz da aplicação (auth + pós-login) ---
////////////////////////////////////////////

import React, { useCallback, useEffect, useState } from "react";

import { AppHeader } from "./components/layout/AppHeader";
import {
  ABA_LOGIN,
  ABA_SISTEMA,
  ABAS_NAVEGADOR,
} from "./config/abasNavegador";
import {
  ITENS_MENU_SAFA,
  SUBITENS_CONFIG_SAFA,
  Sidebar,
  type AbaSistema,
} from "./components/layout/Sidebar";
import { LoadingModal } from "./components/ui/loading/LoadingModal";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { SistemaProvider, useSistema } from "./contexts/SistemaContext";
import { ToastProvider, useToastContext } from "./contexts/ToastContext";
import { LoginPage } from "./features/auth/pages/LoginPage";
import { AuditoriaPage } from "./features/auditoria/pages/AuditoriaPage";
import {
  lerPedidoReconsultaDaUrl,
  limparParametrosReconsultaDaUrl,
  type PedidoReconsultaAuditoria,
} from "./features/auditoria/reconsulta";
import { CarAutomaticoPage } from "./features/car_automatico/pages/CarAutomaticoPage";
import {
  InicioPage,
  type AtalhoModulo,
} from "./features/inicio_pos_login/pages/InicioPage";
import { TrabalhoEscravoPage } from "./features/trabalho_escravo/pages/TrabalhoEscravoPage";
import { AnaliseImovelRuralPage } from "./features/analise_imovel_rural/pages/AnaliseImovelRuralPage";
import { BoiNaLinhaPage } from "./features/boi_na_linha/pages/BoiNaLinhaPage";
import { ProtocoloPrimiPage } from "./features/protocolo_primi/pages/ProtocoloPrimiPage";
import { UsuariosPage } from "./features/usuarios/pages/UsuariosPage";
import { MasterMapaPage } from "./features/master_mapa/pages/MasterMapaPage";
import { ImportarBancoPage } from "./features/importar_banco/pages/ImportarBancoPage";
import { aplicarAbaNavegador } from "./utils/abaNavegador";
import { preloadAllPages } from "./utils/preloadPages";

const CHAVE_ROTA_SAFA = "safa_rota_ativa";

const ATALHOS_INICIO: AtalhoModulo[] = [
  {
    id: "protocolo_primi",
    titulo: "🌿 PROTOCOLO PRIMI",
    descricao: "Acompanhe e valide registros do Protocolo PRIMI.",
    rota: "protocolo_primi",
    labelBotao: "Abrir módulo",
  },
  {
    id: "boi_na_linha",
    titulo: "🐂 PROGRAMA BOI NA LINHA",
    descricao: "Consulte e gerencie análises do Programa Boi na Linha.",
    rota: "boi_na_linha",
    labelBotao: "Abrir módulo",
  },
  {
    id: "analise_imovel_rural",
    titulo: "🌱 ANÁLISE AMBIENTAL DE IMÓVEL RURAL",
    descricao: "Avalie conformidade ambiental e documentação rural.",
    rota: "analise_imovel_rural",
    labelBotao: "Abrir módulo",
  },
  {
    id: "trabalho_escravo",
    titulo: "⚖️ TRABALHO ESCRAVO",
    descricao: "Verifique restrições trabalhistas na cadeia de fornecedores.",
    rota: "trabalho_escravo",
    labelBotao: "Abrir módulo",
  },
  {
    id: "gestao_car_automatico",
    titulo: "📝 GESTÃO CAR AUTOMÁTICO",
    descricao: "Acompanhe consultas e atualizações da base CAR.",
    rota: "gestao_car_automatico",
    labelBotao: "Abrir módulo",
  },
];

const TITULOS_ROTA: Record<AbaSistema, { titulo: string; descricao: string }> = {
  inicio: {
    titulo: "Início",
    descricao: "Visão geral dos módulos do sistema.",
  },
  protocolo_primi: {
    titulo: "🌿 PROTOCOLO PRIMI",
    descricao: "Módulo de análise e acompanhamento do Protocolo PRIMI.",
  },
  boi_na_linha: {
    titulo: "🐂 PROGRAMA BOI NA LINHA",
    descricao: "Módulo do Programa Boi na Linha.",
  },
  analise_imovel_rural: {
    titulo: "🌱 ANÁLISE AMBIENTAL DE IMÓVEL RURAL",
    descricao: "Módulo de análise ambiental de imóvel rural.",
  },
  trabalho_escravo: {
    titulo: "⚖️ TRABALHO ESCRAVO",
    descricao: "Módulo de verificação de trabalho escravo.",
  },
  gestao_car_automatico: {
    titulo: "📝 GESTÃO CAR AUTOMÁTICO",
    descricao: "Módulo de gestão do CAR automático.",
  },
  config_usuarios: {
    titulo: "👥 Configurações · Usuários",
    descricao: "Cadastro, edição, perfis e permissões de usuários.",
  },
  config_auditoria: {
    titulo: "🛡️ Configurações · Auditoria",
    descricao: "Histórico das consultas realizadas nos módulos.",
  },
  config_importar_banco: {
    titulo: "🗄️ Configurações · Importar Banco de Dados",
    descricao: "Atualização e importação de bases de dados.",
  },
  config_master_mapa: {
    titulo: "🗺️ Master · Mapa de Módulos",
    descricao: "Visão técnica de arquivos, rotas, endpoints e regras de cada módulo.",
  },
};

const lerRotaSalva = (): AbaSistema => {
  try {
    const daSessao = window.sessionStorage.getItem(
      CHAVE_ROTA_SAFA
    ) as AbaSistema | null;
    if (daSessao && daSessao in TITULOS_ROTA) return daSessao;

    const salva = window.localStorage.getItem(CHAVE_ROTA_SAFA) as AbaSistema | null;
    return salva && salva in TITULOS_ROTA ? salva : "inicio";
  } catch {
    return "inicio";
  }
};

const salvarRotaSessao = (rota: AbaSistema) => {
  try {
    window.sessionStorage.setItem(CHAVE_ROTA_SAFA, rota);
  } catch {
    // ignora falha de armazenamento
  }
};

const salvarRota = (rota: AbaSistema) => {
  try {
    window.sessionStorage.setItem(CHAVE_ROTA_SAFA, rota);
    window.localStorage.setItem(CHAVE_ROTA_SAFA, rota);
  } catch {
    // ignora falha de armazenamento
  }
};

const limparRotaSalva = () => {
  try {
    window.sessionStorage.removeItem(CHAVE_ROTA_SAFA);
    window.localStorage.removeItem(CHAVE_ROTA_SAFA);
  } catch {
    // ignora falha de armazenamento
  }
};

const AppContent: React.FC = () => {
  const { isAuthenticated, isCheckingSession, bootstrapped, user, logout } =
    useAuth();
  const { toastInfo } = useToastContext();
  const sistema = useSistema();
  const [pedidoInicialUrl] = useState(() => lerPedidoReconsultaDaUrl());
  const [rotaAtiva, setRotaAtiva] = useState<AbaSistema>(() =>
    pedidoInicialUrl ? pedidoInicialUrl.modulo : lerRotaSalva()
  );
  const [menuExpandido, setMenuExpandido] = useState(false);
  const [reconsultaPendente, setReconsultaPendente] =
    useState<PedidoReconsultaAuditoria | null>(() => pedidoInicialUrl);

  useEffect(() => {
    preloadAllPages();
  }, []);

  useEffect(() => {
    if (isCheckingSession && !bootstrapped) {
      aplicarAbaNavegador(ABA_SISTEMA.titulo, ABA_SISTEMA.icone);
      return;
    }

    if (!isAuthenticated) {
      aplicarAbaNavegador(ABA_LOGIN.titulo, ABA_LOGIN.icone);
      return;
    }

    const aba = ABAS_NAVEGADOR[rotaAtiva] || ABAS_NAVEGADOR.inicio;
    aplicarAbaNavegador(aba.titulo, aba.icone);
  }, [bootstrapped, isAuthenticated, isCheckingSession, rotaAtiva]);

  useEffect(() => {
    setMenuExpandido(false);
  }, [rotaAtiva]);

  useEffect(() => {
    if (!pedidoInicialUrl) return;
    salvarRotaSessao(pedidoInicialUrl.modulo);
  }, [pedidoInicialUrl]);

  const handleSelecionarRota = (novaRota: AbaSistema) => {
    setRotaAtiva(novaRota);
    salvarRota(novaRota);
    setMenuExpandido(false);
    setReconsultaPendente((atual) =>
      atual && atual.modulo !== novaRota ? null : atual
    );
  };

  const consumirReconsulta = useCallback(() => {
    setReconsultaPendente(null);
    limparParametrosReconsultaDaUrl();
  }, []);

  const handleLogout = async () => {
    await logout();
    limparRotaSalva();
    setRotaAtiva("inicio");
    setMenuExpandido(false);
    toastInfo("Saiu do sistema.");
  };

  if ((isCheckingSession && !bootstrapped) || sistema.carregando) {
    return (
      <LoadingModal
        isOpen={true}
        title="Verificando sessão..."
        subtitle="Consultando autenticação no servidor."
      />
    );
  }

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  const usuarioTipado = user as {
    id?: number;
    name?: string;
    login_id?: string;
    tipo?: string;
    acesso_car_automatico?: boolean;
  } | null;

  const nomeUsuario = usuarioTipado?.name || usuarioTipado?.login_id || "Usuário";
  const infoRota = TITULOS_ROTA[rotaAtiva] || TITULOS_ROTA.inicio;
  const ehMaster = usuarioTipado?.tipo === "master";
  const podeAcessarConfig =
    ehMaster || usuarioTipado?.tipo === "gerente";
  const podeAcessarCarAutomatico =
    podeAcessarConfig || Boolean(usuarioTipado?.acesso_car_automatico);

  return (
    <Sidebar
      tituloSistema={sistema.tituloComVersao}
      subtituloSistema={sistema.subtitulo}
      itensMenu={ITENS_MENU_SAFA}
      subItensConfig={SUBITENS_CONFIG_SAFA}
      rotaAtiva={rotaAtiva}
      onSelecionarRota={handleSelecionarRota}
      usuario={usuarioTipado}
      onLogout={handleLogout}
    >
      <AppHeader
        titulo={infoRota.titulo}
        descricao={infoRota.descricao}
        perfil={usuarioTipado?.tipo}
        versao={sistema.versaoFormatada}
        menuExpandido={menuExpandido}
      />

      {rotaAtiva === "inicio" ? (
        <InicioPage
          nomeUsuario={nomeUsuario}
          atalhos={ATALHOS_INICIO}
          onAbrirRota={(rota) => handleSelecionarRota(rota as AbaSistema)}
        />
      ) : (
        <>
          {/* ######################################## */}
          {/* ############## PAGINAS ################# */}
          {/* ######################################## */}
          {rotaAtiva === "protocolo_primi" && (
            <ProtocoloPrimiPage
              reconsultaInicial={
                reconsultaPendente?.modulo === "protocolo_primi"
                  ? reconsultaPendente
                  : null
              }
              onReconsultaConsumida={consumirReconsulta}
            />
          )}

          {rotaAtiva === "boi_na_linha" && (
            <BoiNaLinhaPage
              reconsultaInicial={
                reconsultaPendente?.modulo === "boi_na_linha"
                  ? reconsultaPendente
                  : null
              }
              onReconsultaConsumida={consumirReconsulta}
            />
          )}

          {rotaAtiva === "trabalho_escravo" && (
            <TrabalhoEscravoPage
              reconsultaInicial={
                reconsultaPendente?.modulo === "trabalho_escravo"
                  ? reconsultaPendente
                  : null
              }
              onReconsultaConsumida={consumirReconsulta}
            />
          )}

          {rotaAtiva === "analise_imovel_rural" && (
            <AnaliseImovelRuralPage
              reconsultaInicial={
                reconsultaPendente?.modulo === "analise_imovel_rural"
                  ? reconsultaPendente
                  : null
              }
              onReconsultaConsumida={consumirReconsulta}
            />
          )}

          {rotaAtiva === "gestao_car_automatico" &&
            (podeAcessarCarAutomatico ? (
              <CarAutomaticoPage
                usuarioLogadoTipo={usuarioTipado?.tipo}
                onIrParaAuditoriaGeral={
                  podeAcessarConfig
                    ? () => handleSelecionarRota("config_auditoria")
                    : undefined
                }
              />
            ) : (
              <section>
                <h1>Acesso negado</h1>
                <p>
                  Seu perfil não possui permissão para acessar a Gestão CAR
                  Automático.
                </p>
              </section>
            ))}

          {rotaAtiva === "config_usuarios" &&
            (podeAcessarConfig ? (
              <UsuariosPage
                usuarioLogadoId={usuarioTipado?.id}
                usuarioLogadoLogin={usuarioTipado?.login_id}
                usuarioLogadoTipo={usuarioTipado?.tipo}
              />
            ) : (
              <section>
                <h1>Acesso negado</h1>
                <p>Seu perfil não tem permissão para acessar esta tela.</p>
              </section>
            ))}

          {rotaAtiva === "config_auditoria" &&
            (podeAcessarConfig ? (
              <AuditoriaPage />
            ) : (
              <section>
                <h1>Acesso negado</h1>
                <p>Seu perfil não tem permissão para acessar esta tela.</p>
              </section>
            ))}

          {rotaAtiva === "config_importar_banco" &&
            (podeAcessarConfig ? (
              <ImportarBancoPage />
            ) : (
              <section>
                <h1>Acesso negado</h1>
                <p>Seu perfil não tem permissão para acessar esta tela.</p>
              </section>
            ))}

          {rotaAtiva === "config_master_mapa" &&
            (ehMaster ? (
              <MasterMapaPage />
            ) : (
              <section>
                <h1>Acesso negado</h1>
                <p>Apenas usuários com perfil Master podem acessar esta tela.</p>
              </section>
            ))}

          {/* Fallback temporário para rotas ainda não implementadas */}
          {rotaAtiva !== "protocolo_primi" &&
            rotaAtiva !== "boi_na_linha" &&
            rotaAtiva !== "trabalho_escravo" &&
            rotaAtiva !== "analise_imovel_rural" &&
            rotaAtiva !== "gestao_car_automatico" &&
            rotaAtiva !== "config_usuarios" &&
            rotaAtiva !== "config_auditoria" &&
            rotaAtiva !== "config_importar_banco" &&
            rotaAtiva !== "config_master_mapa" && (
              <section>
                <h1>{infoRota.titulo}</h1>
                <p>{infoRota.descricao}</p>
              </section>
            )}
        </>
      )}
    </Sidebar>
  );
};

export const App: React.FC = () => {
  return (
    <ToastProvider>
      <SistemaProvider>
        <AuthProvider>
          <AppContent />
        </AuthProvider>
      </SistemaProvider>
    </ToastProvider>
  );
};

export default App;