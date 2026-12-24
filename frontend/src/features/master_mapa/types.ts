// frontend/src/features/master_mapa/types.ts

export interface ModuleDocInfo {
  exists: boolean;
  path: string;
  content?: string;
}

export interface BackendRouteInfo {
  file: string;
  route: string;
  methods: string[];
}

export interface ModuleMapItem {
  slug: string;
  path: string;
  pages: string[];
  hooks: string[];
  apis: string[];
  apiEndpoints: string[];
  backendRoutes: BackendRouteInfo[];
  doc: ModuleDocInfo;
}

export interface ModuleMapMeta {
  generatedAt: string;
  ultimaAtualizacao: string;
  ultimaAtualizacaoEpoch: number;
  idadeSegundos: number;
  sha256: string;
  desatualizado: boolean;
  podeRegenerar: boolean;
}

export interface ModuleMapResponse {
  generatedAt: string;
  ultimaAtualizacao?: string;
  totalModules: number;
  totalBackendRoutes: number;
  modules: ModuleMapItem[];
  meta?: ModuleMapMeta;
}

export interface RegenerarMapaResponse {
  arquivo: string;
  ultimaAtualizacao: string;
  meta: ModuleMapMeta;
  totalModules: number;
  totalBackendRoutes: number;
  mapa: ModuleMapResponse;
}

export interface RespostaApiMapaModulos<T> {
  ok?: boolean;
  message?: string;
  error?: string;
  data?: T;
}