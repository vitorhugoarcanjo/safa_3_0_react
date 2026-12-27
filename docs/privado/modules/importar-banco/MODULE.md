<!-- docs/privado/modules/importar-banco/MODULE.md -->
# Módulo: Importar Banco de Dados (`importar_banco`)

## Estado atual
- **Resumo:** Atualiza a base GeoPackage (`.gpkg`) com staging isolado, validação de schema, índices, municípios, saneamento de encoding e controle oficial da data exibida nos módulos e PDFs. Acesso restrito a `master` e `gerente`.
- **Caminho do doc:** `docs/privado/modules/importar-banco/MODULE.md`
- **Rota da tela:** `config_importar_banco` (Configurações → Importar Banco de Dados)
- **Arquivos front:**
  - `frontend/src/features/importar_banco/pages/ImportarBancoPage.tsx`
  - `frontend/src/features/importar_banco/pages/ImportarBancoPage.module.css`
  - `frontend/src/features/importar_banco/hooks.ts`
  - `frontend/src/features/importar_banco/api.ts`
  - `frontend/src/features/importar_banco/types.ts`
  - `frontend/src/features/importar_banco/components/InspecaoBancoModal.tsx`
  - `frontend/src/features/importar_banco/components/EditarDataBaseModal.tsx`
  - `frontend/src/features/importar_banco/components/DetalheAtualizacaoModal.tsx`
  - `frontend/src/features/importar_banco/components/ProgressoImportacaoModal.tsx`
- **Rotas backend (`backend/routes/importar_banco/routes.py`):**
  - `[GET] /api/importar-banco/painel`
  - `[POST] /api/importar-banco/inspecionar`
  - `[POST] /api/importar-banco/inspecionar-ativa`
  - `[POST] /api/importar-banco/confirmar`
  - `[DELETE] /api/importar-banco/staging/<job_id>`
  - `[GET] /api/importar-banco/progresso/<progress_id>` — etapa e percentual reais da inspeção ou da ativação
  - `[POST] /api/importar-banco/progresso/<progress_id>/cancelar` — pede a interrupção; a base em produção permanece intacta
  - `[PATCH] /api/importar-banco/data-atualizacao`
- **Permissões (`backend/routes/importar_banco/permissions.py`):**
  - Somente `master` e `gerente`. Sem sessão → `401`. Sem perfil → `403`.
- **Tabelas (`validacion.db`):**
  - `controle_base_gpkg`

## O que pode ser ajustado com segurança
- Contrato de tabelas/colunas em `backend/routes/importar_banco/configs.py` (`CONTRATO_TABELAS_GPKG`).
- Dicionário de encoding em `FRAGMENTOS_CORRECAO_ENCODING`.
- Textos da tela, filtros do histórico e layout dos cards de status.
- Integração automática futura chamando `importar_gpkg_programatico(..., origem="automatico")`.

## O que NÃO quebrar / armadilhas
- Staging antes da ativação: a base `.gpkg` em produção só é trocada depois de validação, índices, municípios e encoding.
- `data_referencia_base` só entra em `controle_base_gpkg` ao final de `importar_gpkg_programatico`, depois de todas as etapas.
- Se o registro em `validacion.db` falhar após a troca do arquivo, restaurar o `.gpkg` a partir do backup (`reverter_ativacao_gpkg`).
- Restaurar triggers em `try/finally` dentro de `_corrigir_encoding_tabela`.
- Invalidar `invalidar_cache_gpkg()` e `get_municipios_dict(forcar_recarregar=True)` após troca da base ou edição da data.
- `obter_metadados_gpkg()` prioriza o registro `ativo = 1` de `controle_base_gpkg` (PDFs e demais módulos).
- Manter `MAX_BACKUPS_MANTIDOS = 1` por causa de bases ~20 GB.
- Trava `@roles_required("master", "gerente")` em todas as rotas.
- Progresso real: o envio usa os bytes do navegador; índices, municípios, encoding e backup publicam a etapa em `GET /progresso/<id>`. O Flask precisa atender essa consulta em paralelo (`threaded=True`).
- A correção de acentuação percorre a tabela por `rowid` e atualiza pelo próprio `rowid`. Não voltar ao `UPDATE` por nome distinto, que varre a tabela inteira a cada valor.
- Durante a ativação, o modal de diagnóstico fecha e o modal de progresso mostra a etapa, a contagem e o tempo. O tamanho fica fixo no `Modal` compartilhado `xl`. O cancelamento passa por `POST /progresso/<id>/cancelar` e não troca a base ativa.
- Datas padrão da tela usam calendário local (`dataLocalIso`), não `toISOString()`.

## Dívida técnica e pendências
- O servidor de desenvolvimento do Flask não é o canal ideal para upload de ~20 GB; em produção o proxy reverso também precisa aceitar o mesmo teto (`MAX_CONTENT_LENGTH`, padrão 32 GiB).
