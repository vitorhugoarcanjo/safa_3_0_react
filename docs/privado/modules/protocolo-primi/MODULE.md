<!-- docs/privado/modules/protocolo-primi/MODULE.md -->
# Módulo: Protocolo Primi (protocolo_primi)

## Estado atual
- **Resumo:** Conformidade do rebanho, pendências, histórico e relatório em PDF (com opcionais de CPF/CNPJ para Trabalho Escravo e cálculo de distância para propriedades auxiliares).
- **Caminho do doc:** `docs/privado/modules/protocolo-primi/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/protocolo_primi/pages/ProtocoloPrimiPage.tsx`
  - `frontend/src/features/protocolo_primi/hooks/index.ts`
  - `frontend/src/features/protocolo_primi/hooks/useConsultaProtocoloPrimi.ts`
  - `frontend/src/features/protocolo_primi/hooks/useHistoricoProtocoloPrimi.ts`
  - `frontend/src/features/protocolo_primi/hooks/useProtocoloPrimi.ts`
  - `frontend/src/features/protocolo_primi/hooks/useRelatorioProtocoloPrimi.ts`
  - `frontend/src/features/protocolo_primi/api.ts`
- **Endpoints detectados:** `/api/protocolo-primi`
- **Rotas backend vinculadas (`backend/routes/protocolo_primi/routes.py`):**
  - `[GET] /api/protocolo-primi/pendencias`
  - `[POST] /api/protocolo-primi/consultar`
  - `[GET] /api/protocolo-primi/historico`
  - `[DELETE] /api/protocolo-primi/distancia/<calculo_id>`
  - `[DELETE] /api/protocolo-primi/trabalho-escravo/<cnpjcpf>`
  - `[DELETE] /api/protocolo-primi/limpar`
  - `[GET] /api/protocolo-primi/relatorio/pdf`
- **Persistência e auditoria:**
  - Pendências e contexto de consulta persistidos no banco (confirmar tabela/isolamento por `user_id` e `modulo = "protocolo_primi"` no backend).
  - Auditoria: TODO — confirmar eventos registrados em `backend/routes/auditoria/service.py`.

## O que pode ser ajustado com segurança
- Ajustes visuais e de layout em `ProtocoloPrimiPage.tsx` mantendo os gatilhos de bloqueio e limpeza.
- Melhorias de legibilidade no relatório PDF desde que preservem `GET /api/protocolo-primi/relatorio/pdf`.
- Expansão deste `MODULE.md` com modais e arquivos auxiliares confirmados no código.

## O que NÃO quebrar / armadilhas
- **Bloqueio de inputs (CAR Estadual e CAR Federal):**
  - Permanecem livres durante a digitação.
  - Travam somente após `handleSubmit` / `consultar()` concluir com sucesso (sem modal de pendências aberto).
  - Em erro ou divergência/não correspondência do CAR, o campo afetado continua editável com `toastWarning` (sem exigir `×` ou limpar a tela).
  - Preencher o outro campo após consulta parcial não pode re-travar o campo antes do próximo envio.
- **Limpeza (`handleLimpar`):** deve resetar travamentos e limpar a consulta ativa via `useProtocoloPrimi`.
- **Contratos de rota:** manter métodos e caminhos em `backend/routes/protocolo_primi/routes.py` (incluindo exclusões individuais e `/limpar`).

## Dívida técnica e pendências
- Confirmar se `api.ts` monta subrotas dinamicamente (o scanner só detectou `/api/protocolo-primi`).
- Mapear e documentar os modais (`PendenciasConsultaModal`, `HistoricoConsultasModal`) e respectivos hooks/CSS.
- Validar regras de deduplicação, limite de itens do histórico e comportamento do PDF após limpeza e reconsulta.