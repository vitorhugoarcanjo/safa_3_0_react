# Fluxo e Arquitetura — Programa Boi na Linha

## 1. Visão Geral e Fontes de Dados
O módulo `boi_na_linha` atua dentro do SaaS SAFA com separação entre base espacial/cadastral e base transacional de estado/auditoria:

- **Base GeoPackage (`.gpkg` — leitura):** Localizada dinamicamente via `backend/utils/database/db_gpkg.py` (`GPKG_DB_PATH` ou arquivo `.gpkg` mais recente em `backend/instance/`). Contém camadas como `61010100` (ATP SIMCAR), `61010101` (comparação de área), `61010700` (APF / produtividade), `61019900` (vértices / coordenadas), `61010900`/`61011000`/`61011100`/`10020300` (embargos), `61011200` (terras indígenas), `10050100`/`10050300`/`10050600` (PRODES), `10060300` (quilombos) e `61011500` (unidades de conservação).
- **Base de Validação (`validacion.db` — leitura e escrita):** Gerenciada via `backend/utils/database/db_validacion.py` com `WAL` e `foreign_keys=ON`. Armazena `pesquisas_calculos_distancia`, `pesquisas_trabalho_escravo`, `trabalho_escravo`, `sessoes_pesquisa_modulo` e registros de auditoria.

---

## 2. Contratos de Autenticação e Rotas (`routes.py`)
Blueprint `boi_na_linha_bp` (`modulo = "boi_na_linha"`), protegido por `@login_required`:

- `GET /pendencias` -> Retorna itens salvos ainda não limpos para `(user_id, modulo)` (CPFs/CNPJs, cálculos de distância e contexto de CAR).
- `POST /consultar` -> Recebe CAR estadual/federal, `cnpjcpf` e fazendas de destino (`fazendas_destino` ou campos individuais); executa consulta e registra auditoria (`COM_REGISTROS`, `SEM_REGISTROS`, `ERRO_VALIDACAO` ou `ERRO_CONSULTA`).
- `GET /historico` -> Busca últimas consultas na auditoria, filtra por `("COM_REGISTROS", "SEM_REGISTROS")` e deduplica por `(car_estadual, car_federal)` até o `limite` (padrão `8`, máximo `50`).
- `DELETE /distancia/<calculo_id>` -> Exclui cálculo de distância do usuário no módulo e audita (`EXCLUIR_CALCULO_DISTANCIA`).
- `DELETE /trabalho-escravo/<cnpjcpf>` -> Remove pesquisa de CPF/CNPJ do usuário no módulo e audita (`EXCLUIR_TRABALHO_ESCRAVO`).
- `DELETE /limpar` e `POST /limpar` -> Limpa cálculos de distância, pesquisas de trabalho escravo e contexto do usuário no módulo e audita (`LIMPAR_BOI_NA_LINHA`).
- `GET /relatorio/pdf` -> Monta dados do imóvel e validações, renderiza HTML, gera PDF via `pdfkit`/`wkhtmltopdf` (com rodapé nativo quando há Qt patched ou rodapé HTML fixo como alternativa), audita (`GERAR_RELATORIO_PDF_BOI_NA_LINHA`) e retorna `application/pdf`.

---

## 3. Fluxo de Consulta (`POST /consultar` -> `service.py`)
1. **Validação de entrada (`validators.py`):** Normaliza códigos CAR (sem espaços, maiúsculas) e CPF/CNPJ (11 ou 14 dígitos). Exige ao menos um CAR, valida tamanho mínimo/máximo e caracteres permitidos, bloqueia origem igual a destino, deduplica destinos e limita a `3` fazendas de destino.
2. **Correspondência de CAR (`queries.py`):** Quando CAR estadual e federal são informados juntos, valida se pertencem ao mesmo registro em `61010100`.
3. **Conjuntos e prévia (`configs.py`, `queries.py`, `formatters.py`):**
   - Conta registros e busca prévia aplicando whitelist de colunas por tabela e validação de identificadores SQL.
   - Na `61010100`, trata versão (`VIGENTE` / `ATUALIZAÇÃO` / `INICIAL`) com base em `REQUERIMEN`.
   - Traduz códigos de município via dicionário de municípios e aplica colunas extras configuradas.
   - Calcula produtividade estimada (`61010700`) dividindo área por `HECTARES_POR_CABECA = 3.0`.
4. **Validações de conformidade (`validacoes/` e `relatorio/validacoes_camadas.py`):**
   - **Redução de área (`area_ha.py`):** Compara `AREA_HA` em `61010100` com `61010101` contra `REDUCAO_MAXIMA_AREA_PCT` (`0.10` / 10%).
   - **Camadas do CAR (`validacoes_camadas.py`):** Avalia base cadastral (`61010100`, situação impeditiva ou `CODIGO_CAR` vazio), redução de área, embargos, terras indígenas, PRODES (`area_km >= 0.0625` e `image_date >= "2008-07-22"`), quilombos e unidades de conservação de proteção integral.
   - **Distância entre fazendas (`distancia.py`):** Calcula menor distância entre vértices (`61019900`) via Haversine. Se `distancia_km < LIMITE_DISTANCIA_KM` (`10.0` km), verifica pendências do CAR destino (sem validação de redução de área do destino); se `>= 10.0` km, aprova pela distância. Salva/atualiza em `pesquisas_calculos_distancia` sem duplicar e gera aviso quando já existia.
   - **Trabalho escravo (`trabalho_escravo.py`):** Registra pesquisa em `pesquisas_trabalho_escravo`, emite aviso se já estava salvo e consulta ocorrências em `trabalho_escravo`. Em caso de falha/indisponibilidade do banco, retorna `aprovado=None` e `indisponivel=True` (não marca `True`).
5. **Persistência de contexto e consolidação:** Salva o último CAR pesquisado em `sessoes_pesquisa_modulo` para `(user_id, modulo)` e calcula `aprovado_geral`.

---

## 4. Fluxo do Relatório PDF (`relatorio/`)
- `dados_imovel.py` lê o imóvel em `61010100`, coordenadas em `61019900`, avalia camadas do CAR, consulta distâncias marcadas com `incluir_no_relatorio = 1`, consolida CNPJs/CPFs e ocorrências de trabalho escravo e calcula `status_geral`.
- O gerador de PDF injeta `metadados_gpkg()` no rodapé e na auditoria, limpa arquivo temporário de rodapé no bloco `finally` e retorna resposta HTTP com headers sem cache.

---

## 5. Pontos de Atenção / Próximas Refatorações
- Unificar a montagem de dados compartilhada entre `dados_imovel.py` e o gerador de PDF para eliminar duplicação de lógica e evitar mutação de `data_pesquisa` durante a geração do PDF.
- Evitar recalcular Haversine/pendências no `.gpkg` para destinos antigos ao apenas listar cálculos salvos quando não houve nova avaliação.
- Padronizar a normalização de CPF/CNPJ (`REPLACE` em SQL vs. coluna normalizada) e centralizar helpers comuns entre `db_gpkg.py` e `db_validacion.py`.