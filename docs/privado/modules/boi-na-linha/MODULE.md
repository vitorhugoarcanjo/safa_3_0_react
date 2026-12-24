<!-- docs/privado/modules/boi-na-linha/MODULE.md -->
# Módulo: Programa Boi na Linha (boi_na_linha)

## Estado atual
- **Resumo:** Conformidade do rebanho, consulta geoespacial (`.gpkg`), pendências, histórico consolidado (até 5 últimas consultas) e relatório em PDF (com opcionais de CPF/CNPJ para Trabalho Escravo e cálculo de distância para propriedades auxiliares).
- **Caminho do doc:** `docs/privado/modules/boi-na-linha/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/boi_na_linha/hooks/useConsultaBoiNaLinha.ts`
  - `frontend/src/features/boi_na_linha/hooks/useHistoricoBoiNaLinha.ts`
  - `frontend/src/features/boi_na_linha/components/HistoricoConsultasModal.tsx`
  - `frontend/src/features/boi_na_linha/components/HistoricoConsultasModal.module.css`
- **Endpoints detectados:** `/api/boi-na-linha`
- **Rotas backend vinculadas (`backend/routes/boi_na_linha/routes.py`):**
  - `[GET] /api/boi-na-linha/pendencias`
  - `[POST] /api/boi-na-linha/consultar`
  - `[GET] /api/boi-na-linha/historico`
  - `[DELETE] /api/boi-na-linha/distancia/<calculo_id>`
  - `[DELETE] /api/boi-na-linha/trabalho-escravo/<cnpjcpf>`
  - `[DELETE] /api/boi-na-linha/limpar` (e `[POST] /api/boi-na-linha/limpar`)
  - `[GET] /api/boi-na-linha/relatorio/pdf`
- **Persistência e auditoria:**
  - Contexto de CAR, cálculos de distância e pesquisas de trabalho escravo isolados por `user_id` e `modulo = "boi_na_linha"` no `validacion.db`.
  - Auditoria registrada via `backend/routes/auditoria/service.py` (`CONSULTA_BOI_NA_LINHA`, `EXCLUIR_CALCULO_DISTANCIA`, `EXCLUIR_TRABALHO_ESCRAVO`, `LIMPAR_BOI_NA_LINHA` e geração de PDF).

## O que pode ser ajustado com segurança
- Ajustes visuais e de layout em `HistoricoConsultasModal.tsx` / `HistoricoConsultasModal.module.css` preservando o limite de 5 consultas e a exibição de listas para CPF/CNPJ e propriedades auxiliares.
- Refinamentos de legibilidade no relatório PDF desde que mantenham `GET /api/boi-na-linha/relatorio/pdf` e o filtro de destinos consolidados.
- Expansão deste `MODULE.md` com os arquivos restantes da feature (`types.ts`, `api.ts`, `queries.py`, `validacoes.py`, `relatorio/`).

## O que NÃO quebrar / armadilhas
- **Limpeza atômica de pendências e contexto:** `limpar_tudo_boi_na_linha` e o fechamento do modal de pendências devem remover contexto de CAR, cálculos de distância e pesquisas de trabalho escravo do usuário no `validacion.db` sem reativar CAR antigo via fallback de auditoria.
- **Estado vigente vs. dados inexistentes:** CARs de destino inexistentes ficam apenas como alerta visual na consulta; não devem poluir destinos consolidados do histórico nem o PDF.
- **Histórico consolidado (`/historico`):** manter deduplicação por CAR de origem refletindo o estado vigente da consulta mais recente e o limite de 5 itens.
- **Tipagem TypeScript:** evitar estreitamento de `fazendas_destino` para `never` em `useHistoricoBoiNaLinha.ts` e `HistoricoConsultasModal.tsx`.

## Dívida técnica e pendências
- Atualizar o módulo de auditoria para ler com segurança os campos novos (`cnpjcpfs`, `destinos_calculados`, `totais` de limpeza) mantendo fallback para registros antigos de `detalhes_json`.
- Confirmar na prática o comportamento do `relatorio_pdf` após o fluxo de limpeza e reconsulta incremental.
- Completar neste `MODULE.md` a listagem exata de `queries.py`, `validacoes.py`, `configs.py` e `relatorio/` conforme revisão de código.