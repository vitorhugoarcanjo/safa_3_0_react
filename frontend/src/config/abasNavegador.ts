////////////////////////////////////////////
// --- Nome e ícone de cada tela na aba ---
////////////////////////////////////////////

import {
  Database,
  FileText,
  Home,
  Leaf,
  Lock,
  Map,
  Scale,
  ShieldCheck,
  Sprout,
  TreePine,
  Users,
} from "lucide-react";

import {
  IconeBoi,
  type AbaSistema,
  type IconeMenu,
} from "../components/layout/Sidebar";
import { SISTEMA_CONFIG } from "./settings";

export interface AbaNavegador {
  titulo: string;
  icone: IconeMenu;
}

export const ABA_SISTEMA: AbaNavegador = {
  titulo: SISTEMA_CONFIG.titulo,
  icone: TreePine,
};

export const ABA_LOGIN: AbaNavegador = {
  titulo: "Acesso ao sistema",
  icone: Lock,
};

export const ABAS_NAVEGADOR: Record<AbaSistema, AbaNavegador> = {
  inicio: {
    titulo: "Início",
    icone: Home,
  },
  protocolo_primi: {
    titulo: "PROTOCOLO PRIMI",
    icone: Leaf,
  },
  boi_na_linha: {
    titulo: "PROGRAMA BOI NA LINHA",
    icone: IconeBoi,
  },
  analise_imovel_rural: {
    titulo: "ANÁLISE AMBIENTAL DE IMÓVEL RURAL",
    icone: Sprout,
  },
  trabalho_escravo: {
    titulo: "TRABALHO ESCRAVO",
    icone: Scale,
  },
  gestao_car_automatico: {
    titulo: "GESTÃO CAR AUTOMÁTICO",
    icone: FileText,
  },
  config_usuarios: {
    titulo: "Configurações · Usuários",
    icone: Users,
  },
  config_auditoria: {
    titulo: "Configurações · Auditoria",
    icone: ShieldCheck,
  },
  config_importar_banco: {
    titulo: "Configurações · Importar Banco de Dados",
    icone: Database,
  },
  config_master_mapa: {
    titulo: "Master · Mapa de Módulos",
    icone: Map,
  },
};
