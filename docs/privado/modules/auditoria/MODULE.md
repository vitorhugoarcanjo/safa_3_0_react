<!-- docs/privado/modules/auditoria/MODULE.md -->

# Módulo: Auditoria (auditoria)

## Estado atual
- **Resumo:** Registro e consulta de eventos de auditoria do sistema (incluindo eventos executados pelo módulo `boi_na_linha` via `backend/routes/auditoria/service.py`: `CONSULTA_BOI_NA_LINHA`, `EXCLUIR_CALCULO_DISTANCIA`, `EXCLUIR_TRABALHO_ESCRAVO`, `LIMPAR_BOI_NA_LINHA` e geração de PDF).
- **Caminho do doc:** `docs/privado/modules/auditoria/MODULE.md`
- **Arquivos/rotas confirmados no pacote:**
  - `backend/routes/auditoria/service.py`
  - **Endpoints / rotas backend próprios:** TODO — não listados no pacote atual.
  - **Arquivos frontend próprios:** TODO — não listados no pacote atual.
- **Estrutura de `detalhes` pós-refatoração do `boi_na_linha` (`POST /consultar`):**
  - `car_estadual` e `car_federal` (normalizados em maiúsculo).
  - `cnpjcpf` e `cnpjcpfs` (lista única normalizada com documentos informados, retornados em trabalho escravo e/ou salvos do usuário no módulo).
  - `fazendas_destino` e `destinos_calculados` (destinos que consolidaram cálculo de distância).
  - `total_calculos_distancia`, `total_registros` e `aprovado_geral`.
- **Histórico / consolidação referenciada:** `GET /api/boi-na-linha/historico` consolida por CAR de origem (`car_estadual`, `car_federal`) refletindo o estado mais recente e limita às 5 últimas consultas únicas.

## O que pode ser ajustado com segurança
- Formatação de visualização/exibição dos eventos `LIMPAR_BOI_NA_LINHA`, `EXCLUIR_CALCULO_DISTANCIA`, `EXCLUIR_TRABALHO_ESCRAVO` e `CONSULTA_BOI_NA_LINHA`, desde que preserve a leitura retrocompatível de `detalhes_json`.
- Padronização do payload de `detalhes` para novos módulos (ex.: `protocolo_primi`) antes de publicar contratos definitivos.
- Documentar neste arquivo as rotas HTTP, tabelas/colunas de persistência e componentes de UI do módulo após inspeção do código.

## O que NÃO quebrar / armadilhas
- **Fallback em `detalhes_json` legado:** registros antigos podem não conter `cnpjcpfs` ou `destinos_calculados`; manter fallback seguro para `cnpjcpf` e `fazendas_destino`.
- **Não usar auditoria como fallback de estado ativo:** a limpeza de contexto do `boi_na_linha` (`validacion.db`) não deve ser revertida ou reidratada por registros antigos de auditoria.
- **Consistência em eventos de limpeza:** evitar reintroduzir `totais` obsoletos em `LIMPAR_BOI_NA_LINHA` caso o contrato pós-refatoração os tenha removido (TODO: confirmar implementação exata em `backend/routes/auditoria/service.py`).

## Dívida técnica e pendências
- Garantir leitura segura de `detalhes_json` antigos vs. novos (`cnpjcpfs`, `destinos_calculados` com fallback para `cnpjcpf` e `fazendas_destino`).
- Confirmar exibição legível de `LIMPAR_BOI_NA_LINHA` (com `totais` removidos), `EXCLUIR_CALCULO_DISTANCIA`, `EXCLUIR_TRABALHO_ESCRAVO` e `CONSULTA_BOI_NA_LINHA`.
- Alinhar e padronizar os campos de `detalhes` enviados a `registrar_auditoria` na criação do módulo `protocolo_primi`.
- Registrar no `MODULE.md` os arquivos de rota/UI do módulo de auditoria, permissões e schema real (TODO: não fornecidos no pacote).