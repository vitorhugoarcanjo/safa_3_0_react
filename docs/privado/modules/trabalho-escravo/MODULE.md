<!-- docs/privado/modules/trabalho-escravo/MODULE.md -->
# Módulo: Trabalho Escravo (trabalho_escravo)

## Estado atual
- **Resumo:** Consulta de CPF/CNPJ na base de trabalho escravo, com histórico das últimas pesquisas.
- **Caminho do doc:** `docs/privado/modules/trabalho-escravo/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/trabalho_escravo/pages/TrabalhoEscravoPage.tsx`
  - `frontend/src/features/trabalho_escravo/hooks.ts`
  - `frontend/src/features/trabalho_escravo/api.ts`
  - `frontend/src/features/trabalho_escravo/types.ts`
  - `frontend/src/features/trabalho_escravo/components/HistoricoConsultasModal.tsx`
- **Rotas backend (`backend/routes/trabalho_escravo/routes.py`):**
  - `[POST] /api/trabalho-escravo/consultar`
  - `[GET] /api/trabalho-escravo/historico`
- **Persistência e auditoria:**
  - Consulta em `backend/routes/trabalho_escravo/service.py`.
  - Documento normalizado (remove máscara) antes da busca.
  - Histórico e evento gravados via `backend/routes/auditoria/service.py`.

## O que pode ser ajustado com segurança
- Layout da consulta, histórico e estados vazios.
- Máscara visual do CPF/CNPJ, desde que o backend continue aceitando com ou sem pontuação.

## O que NÃO quebrar / armadilhas
- A busca ignora `.`, `-` e `/` no campo `cnpjcpf`.
- Resultados ordenados por `ano_acao_fiscal` decrescente.
- Esta consulta também é reutilizada como validação dentro de Boi na Linha e Protocolo Primi.

## Dívida técnica e pendências
- Completar o inventário de colunas exibidas na tabela de resultado.
