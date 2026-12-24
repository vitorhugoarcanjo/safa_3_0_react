<!-- docs/privado/modules/car-automatico/MODULE.md -->
# Módulo: CAR Automático (car_automatico)

## Estado atual
- **Resumo:** Gestão de cadastros de CAR (estadual/federal), frequência, importação em lote, envio manual e em lote por e-mail, toggles rápidos de consultas (`BNL`, `PRIMI`, `MON`), auditoria e configurações gerais.
- **Caminho do doc:** `docs/privado/modules/car-automatico/MODULE.md` (TODO: confirmar se o repositório já usa esse diretório ou `car_automatico`).
- **Path Front:** `frontend/src/features/car_automatico` (TODO: confirmar lista completa de arquivos/rotas no pacote).
- **Arquivos front observados na conversa:**
  - `frontend/src/features/car_automatico/pages/CarAutomaticoPage.tsx`
  - `frontend/src/features/car_automatico/pages/CarAutomaticoPage.module.css`
  - `frontend/src/features/car_automatico/components/CarConsultasBadges.tsx`
  - `frontend/src/features/car_automatico/hooks/useCarAutomatico.ts`
  - `frontend/src/features/car_automatico/types.ts`
  - `frontend/src/features/car_automatico/api/carAutomaticoApi.ts` (referenciado no hook; TODO: anexar para validar rotas/payloads).
- **Endpoints e rotas backend:** TODO — não incluídos no pacote atual; confirmar blueprint/rotas em `backend/routes/` e scheduler em lote.
- **Persistência e auditoria:**
  - Interação com bases SQLite/GPKG e configuração centralizada (`Config` / `settings`, `VERSAO_SISTEMA`).
  - Consolidação de e-mails de monitoramento configurada para excluir relatórios vazios quando não há execução/falha/aviso (TODO: confirmar implementação exata no pacote backend).
  - Auditoria: TODO — confirmar eventos registrados em `backend/routes/auditoria/service.py`.

## O que pode ser ajustado com segurança
- Ajustes visuais e responsivos em `CarAutomaticoPage.module.css` e `CarConsultasBadges.tsx` seguindo tokens do tema e `PADRAO-UI-SAFA.md` (sem alterar contratos de API).
- Extração de documentação complementar e exemplos de uso desde que preservem o comportamento testado em homologação.

## O que NÃO quebrar / armadilhas
- **Tipagem `CarAutomaticoItem` vs `CarFormPayload`:** o item traz flags numéricas (`0`/`1`), enquanto o payload de atualização espera booleanos (`ativo`, `enviar_auto`, `consultar_tela_3`, `consultar_primi`, `consultar_monitoramento`).
- **Seleção em lote e filtros:** `idsSelecionados` deve continuar sendo higienizado quando `cars` mudar para não manter IDs obsoletos.
- **Controle de acesso na UI:** ações de envio manual/em lote e atalhos de auditoria geral dependem de `usuarioLogadoTipo` (`master` / `gerente`) e `onIrParaAuditoriaGeral`.
- **Regras de e-mail:** não reintroduzir envio de relatório HTML de monitoramento vazio sem validar o critério de negócio.

## Dívida técnica e pendências
- TODO: adicionar lock por chave `id:campo` em `alternarConsulta` para evitar condição de corrida em cliques duplos rápidos.
- TODO: refatorar injeção de CSS inline em e-mails (`_injetar_estilos_monitoramento`, TODO: confirmar arquivo no backend).
- TODO: validar aderência completa ao `PADRAO-UI-SAFA.md` e `verificar_css.py` (remover `:global()` residuais e revisar `scrollbar-gutter` / `ghost` + `iconOnly` conforme o padrão do projeto).
- TODO: anexar `carAutomaticoApi.ts`, rotas backend, scheduler e testes de falha parcial de SMTP para fechar o inventário técnico.