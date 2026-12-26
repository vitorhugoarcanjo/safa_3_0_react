<!-- docs/privado/modules/master-mapa/MODULE.md -->
# Módulo: Mapa de Módulos (master_mapa)

## Estado atual
- **Resumo:** Inventário técnico restrito ao perfil master. Lê `docs/privado/architecture/module-map.json`, mostra arquivos, rotas e o `MODULE.md` de cada feature.
- **Caminho do doc:** `docs/privado/modules/master-mapa/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/master_mapa/pages/MasterMapaPage.tsx`
  - `frontend/src/features/master_mapa/api.ts`
  - `frontend/src/features/master_mapa/types.ts`
  - `frontend/src/features/master_mapa/components/GuiaModuloModal.tsx`
- **Rotas backend (`backend/routes/mapa_modulos/routes.py`):**
  - `[GET] /api/master/mapa-modulos`
  - `[POST] /api/master/mapa-modulos/regenerar`
- **Geração do manifesto:** `scripts/gerar_mapa_modulos.py` varre `frontend/src/features`, rotas Flask e `docs/privado/modules/*/MODULE.md`.

## O que pode ser ajustado com segurança
- Layout da tela master, busca e visualização do pacote do módulo.
- Conteúdo dos `MODULE.md`, desde que descrevam o código real.

## O que NÃO quebrar / armadilhas
- Acesso só para `tipo === "master"`.
- Regenerar o mapa só em debug ou com `SAFA_ALLOW_MAPA_REGENERATE`.
- O scanner aceita pasta com `_` ou `-` (`analise_imovel_rural` e `analise-imovel-rural`).

## Dívida técnica e pendências
- Depois de criar ou alterar um `MODULE.md`, regenerar o mapa para a tela master refletir o texto novo.
