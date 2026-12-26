<!-- docs/privado/modules/analise-imovel-rural/MODULE.md -->
# Módulo: Análise de Imóvel Rural (analise_imovel_rural)

## Estado atual
- **Resumo:** Consulta ambiental do imóvel por CAR estadual e/ou federal, com histórico das últimas consultas e resultado em conjuntos.
- **Caminho do doc:** `docs/privado/modules/analise-imovel-rural/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/analise_imovel_rural/pages/AnaliseImovelRuralPage.tsx`
  - `frontend/src/features/analise_imovel_rural/hooks.ts`
  - `frontend/src/features/analise_imovel_rural/api.ts`
  - `frontend/src/features/analise_imovel_rural/types.ts`
  - `frontend/src/features/analise_imovel_rural/components/HistoricoConsultasModal.tsx`
- **Rotas backend (`backend/routes/analise_imovel_rural/routes.py`):**
  - `[POST] /api/analise-imovel-rural/consultar`
  - `[GET] /api/analise-imovel-rural/historico`
- **Persistência e auditoria:**
  - Consulta na base geoespacial (`.gpkg`) via `backend/routes/analise_imovel_rural/service.py`.
  - Histórico lido da auditoria do módulo `analise_imovel_rural`.
  - Eventos registrados em `backend/routes/auditoria/service.py`.

## O que pode ser ajustado com segurança
- Layout da página, histórico e accordion de conjuntos, sem alterar o contrato de `POST /consultar`.
- Textos de orientação e estados vazios.

## O que NÃO quebrar / armadilhas
- CAR estadual e federal precisam continuar podendo ser consultados juntos ou de forma parcial, conforme a validação atual.
- Histórico deve listar só consultas concluídas (`COM_REGISTROS` / `SEM_REGISTROS`).
- Reconsulta vinda da auditoria depende de `reconsultaInicial` na página.

## Dívida técnica e pendências
- Completar neste arquivo o inventário de campos retornados pela consulta.
