// frontend/src/features/master_mapa/index.ts
export { buscarMapaModulos, regenerarMapaModulos } from "./api";
export { GuiaModuloModal } from "./components/GuiaModuloModal";
export { MasterMapaPage } from "./pages/MasterMapaPage";
export type {
  BackendRouteInfo,
  ModuleDocInfo,
  ModuleMapItem,
  ModuleMapMeta,
  ModuleMapResponse,
  RegenerarMapaResponse,
} from "./types";