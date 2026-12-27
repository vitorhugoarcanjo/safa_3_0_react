// frontend/src/utils/preloadPages.ts
////////////////////////////////////////////
// --- Pré-carregamento pós-login ---
////////////////////////////////////////////

type LoaderFn = () => Promise<unknown>;

const PAGE_LOADERS: LoaderFn[] = [
  () => import("../features/auth/pages/LoginPage"),
  () => import("../features/inicio_pos_login/pages/InicioPage"),
  () => import("../features/trabalho_escravo/pages/TrabalhoEscravoPage"),
  () => import("../features/analise_imovel_rural/pages/AnaliseImovelRuralPage"),
  () => import("../features/car_automatico/pages/CarAutomaticoPage"),
  () => import("../features/usuarios/pages/UsuariosPage"),
  () => import("../features/auditoria/pages/AuditoriaPage"),
  () => import("../features/boi_na_linha/pages/BoiNaLinhaPage"),
  () => import("../features/protocolo_primi/pages/ProtocoloPrimiPage"),
  () => import("../features/master_mapa/pages/MasterMapaPage"),
  () => import("../features/importar_banco/pages/ImportarBancoPage"),
];

export async function preloadAllPages(): Promise<void> {
  await Promise.allSettled(PAGE_LOADERS.map((load) => load()));
}