# SAFA — Arquitetura, Organização de Pastas e Padrões

> Documento único de referência para o projeto **SAFA – Sistema de Análise de Fornecedores** (React + TypeScript + Vite no frontend, Flask no backend).
> **Para qualquer IA ou dev novo:** leia este arquivo inteiro antes de criar ou alterar qualquer coisa. Ele diz *onde* cada arquivo mora, *o que* pode ser compartilhado e *como* escrever telas novas sem quebrar o padrão.

---

## 0. Comece aqui (leitura obrigatória para IA)

**Tela de referência:** a **Análise Ambiental de Imóvel Rural** é a implementação-modelo. Para criar uma tela de consulta nova, **copie a estrutura dela** e troque só os campos e o resultado:

| Camada | Arquivos de referência |
|---|---|
| Página | `features/analise_imovel_rural/pages/AnaliseImovelRuralPage.tsx` + `.module.css` |
| Estado | `features/analise_imovel_rural/hooks.ts` (`consultar(codigos?)`, `consultaSeqRef`, histórico) |
| API / tipos | `features/analise_imovel_rural/api.ts`, `types.ts` |
| Histórico | `features/analise_imovel_rural/components/HistoricoConsultasModal.tsx` + `.module.css` |
| Resultado | `components/ui/conjuntos/ConjuntosAccordion.tsx` (+ `.module.css`, `.types.ts`) |
| Backend | `backend/routes/analise_imovel_rural/` (`routes.py`, `service.py`, `validators.py`) e `backend/routes/auditoria/` |

**Ordem para criar uma tela nova:** (1) ler as seções 4, 6 e 11 → (2) backend: validators → service → routes (com auditoria nos dois caminhos + `/historico`) → (3) frontend: types → api → hooks → página → modal de histórico → (4) rota no `App.tsx`, Sidebar e `preloadPages.ts` → (5) atualizar este MD.

**Não negociável:** componentes de `components/ui/`, tokens do `theme.css`, `Modal` compartilhado, nada de `overflow:auto` extra em volta de resultado, auditoria em toda consulta.

---

## 1. Princípios (resumo de 30 segundos)

1. **Uma responsabilidade por camada.** Rota fala HTTP, service tem regra de negócio, db fala com banco (backend). Page monta tela, hook guarda estado, api chama o servidor (frontend).
2. **Compartilhou em 2+ telas → vai para `components/ui`.** Só uma tela usa → fica dentro da feature.
3. **Nada de cor, sombra, raio ou z-index "solto" no CSS.** Tudo vem de tokens em `styles/theme.css`.
4. **Nunca recriar botão, input, select ou modal por tela.** Usar os componentes compartilhados.
5. **Segurança é do backend.** Esconder botão no front não é permissão; toda rota valida perfil/flag no servidor.
6. **Sem regressão visual:** antes de criar uma classe CSS nova, verificar se já existe componente/token que resolve.

---

## 2. Estrutura geral do repositório

```
projeto_safa_react/
├── backend/
│   ├── app.py                    # Entrada Flask: CORS, sessão, registro de blueprints
│   ├── config.py                 # Variáveis de ambiente, caminhos, configurações
│   ├── db/                       # Conexão e acesso a dados (SQLite / PostgreSQL / Firebird)
│   ├── services/                 # Regras de negócio, consultas externas, importações, auditoria
│   ├── routes/                   # Blueprints HTTP (auth, usuarios, auditoria, trabalho_escravo…)
│   └── utils/                    # Helpers (CPF/CNPJ, datas, validação, serialização, segurança)
│
└── frontend/
    └── src/
        ├── components/           # Componentes COMPARTILHADOS (ver seção 4)
        ├── contexts/             # AuthContext, ToastContext
        ├── features/             # Um módulo de negócio por pasta (ver seção 5)
        ├── hooks/                # Hooks usados por mais de uma feature
        ├── styles/               # theme.css (tokens + base global)
        ├── utils/                # Utilitários globais (preloadPages.ts, formatadores)
        └── App.tsx               # Sessão, rota ativa, layout principal
```

---

## 3. Backend (Flask)

### 3.1 Camadas e responsabilidades

| Camada | Pode | Não pode |
|---|---|---|
| `routes/` | Ler `request`, validar entrada básica, checar sessão/perfil, chamar service, devolver JSON + status HTTP correto (200/400/401/403/404/500) | SQL direto, regra de negócio pesada |
| `services/` | Regras de negócio, filtros, permissões de domínio, processamento de planilhas/bases, **registrar auditoria** | Conhecer `request`/`response` do Flask |
| `db/` | Conexões, transações, queries | Regra de negócio |
| `utils/` | Funções puras reutilizáveis (normalizar CPF/CNPJ, datas, erros padronizados) | Acessar banco ou sessão |

### 3.2 Convenções

- **Prefixo de rotas:** `/api/<modulo>/` e **barra final padronizada** nas chamadas do front (evita redirect 308).
- **Nome dos arquivos por módulo:** `routes/<modulo>.py` + `services/<modulo>_service.py`.
- **Resposta de erro padronizada:** `{"erro": "mensagem legível"}` com status adequado — o front exibe isso no toast.
- **Autenticação e perfil:** proteger toda rota com decorator/verificação de sessão e validar perfil (`master`, `gerente`, `usuario`) ou flag (`acesso_car_automatico`) **no servidor**.
- **Listas/históricos:** aceitar filtros e `limite/pagina` via query string, com valores máximos seguros.
- **Auditoria:** consultas, criação/edição/inativação, importações e eventos críticos geram registro com detalhes úteis no payload.
- **Validação de códigos/documentos (padrão):** em `validators.py`. Normalizar sempre (sem espaços, maiúsculas), validar **tamanho máximo** e **caracteres permitidos**, e **não bloquear por formato exato** quando o código varia (ex.: CAR). Formato esperado só gera **dica** (`car_federal_fora_do_padrao`), não erro. Os limites (`MAX_*`) existem **iguais** no backend (`validators.py`) e no front (`hooks.ts`, aplicados em `maxLength` e na normalização ao digitar). Mensagens ao usuário em português claro, sem nomes de coluna do banco.
- **Auditoria de consulta (padrão):** toda rota `/consultar` chama `registrar_auditoria(user_id, modulo, acao, status_geral, detalhes={...})` **nos dois caminhos** (sucesso e erro). `detalhes` leva sempre os termos pesquisados e o total (ex.: `car_estadual`, `car_federal`, `total_registros`). Sem sessão (401) não audita.
- **Status de auditoria por módulo:** Análise Imóvel Rural → `COM_REGISTROS`, `SEM_REGISTROS`, `ERRO_VALIDACAO`, `ERRO_CONSULTA`; Trabalho Escravo → `RESTRICAO_ENCONTRADA`, `SEM_RESTRICAO`, `ERRO_VALIDACAO`. Módulo novo segue o mesmo desenho (um status "com dados", um "sem dados" e erros `ERRO_*`).
- **Leitura da auditoria:** `queries.buscar_ultimas_consultas_modulo(modulo, user_id, limite, status_geral_in=None)`; `service.listar_ultimas_consultas_modulo` limita a 50. Histórico por módulo usa `status_geral_in` para ignorar erros.
- **Novo módulo:** criar `routes/x.py` + `services/x_service.py` e **registrar o blueprint em `app.py`**.

---

## 4. Frontend — componentes compartilhados (`src/components/`)

```
components/
├── layout/                       # (ou na raiz, conforme o projeto)
│   ├── Sidebar.tsx + Sidebar.module.css
│   └── AppHeader.tsx + AppHeader.module.css
└── ui/                           # Blocos reutilizáveis, sem regra de negócio
    ├── button/   Button.tsx   + Button.module.css
    ├── input/    Input.tsx    + Input.module.css
    ├── select/   Select.tsx   + Select.module.css   # reaproveita Input.module.css
    ├── loading/  LoadingModal (carga inicial / salvamento)
    ├── modal/    Modal.tsx   (props: isOpen, title, subtitle, size "md"|..., onClose, footer)
    ├── conjuntos/ ConjuntosAccordion.tsx + .module.css + .types.ts   (ver 4.5)
    └── (planejados) confirm-modal/, badge/, consulta-layout/
```

**Regra de ouro:** componente em `ui/` **não importa nada de `features/`**, não chama API e não conhece regra de negócio. Recebe props, devolve JSX.

### 4.1 `Button`

- `variant`: `primary | secondary | danger | dangerSoft`
- `size`: `sm (36px) | md (44px, padrão) | lg (48px)`
- `isLoading` + `loadingText`: mostra spinner e bloqueia clique duplo.
- Foco de teclado visível (`:focus-visible`) já incluso.
- `dangerSoft` é para ação destrutiva repetida em tabela ("Inativar" em cada linha); o vermelho cheio aparece só no hover.

### 4.2 `Input`

- Props principais: `label`, `id`, `icon`, `type`, `allowPasswordToggle`, `size ("md" | "sm")`, `error (boolean | string)`, `hint`, `onClear`, `clearLabel`, `shakeSignal`, `groupClassName`.
- Altura: **md = 44px**, **sm = 40px** (sm é o padrão de telas de consulta e filtros).
- Acessibilidade pronta: `aria-invalid`, `aria-describedby` (`${id}-error` / `${id}-hint`), mensagem de erro com `role="alert"`.
- **Botão limpar (X):** passe `onClear`; ele some sozinho se o campo estiver vazio, desabilitado ou com toggle de senha.
- **Tremida de erro:** incremente `shakeSignal` (número). **Não usar `key` para remontar o campo** — isso faz o input perder o foco.

### 4.3 `Select`

- `<select>` nativo com seta customizada, mesmas props visuais do `Input` (`label`, `id`, `size`, `error`, `hint`, `groupClassName`).
- Usar sempre no lugar de `<select>` solto, para que filtros fiquem com a mesma altura dos inputs.

### 4.4 Componentes planejados (ainda não existem — não inventar versão local)

> `Modal` **já existe** (`components/ui/modal/Modal`). Sempre usar ele; nunca criar overlay próprio.
> Pendente de conferência: Esc fecha, foco preso e trava de rolagem do body.

| Componente | Para quê |
|---|---|
| `ConfirmModal` | Confirmações (inativar, limpar, excluir), `--z-modal-confirmacao` |
| `Badge` | Status/perfil (Ativo, Inativo, Master, Gerente…) com variantes por token |
| `ConsultaLayout` | Esqueleto das telas de consulta (seção 6) |

Enquanto não existirem, a tela usa o que já tem e **anota a pendência** na seção 10 deste arquivo.

### 4.5 `ConjuntosAccordion` (resultado em conjuntos → tabelas → prévia)

Usado na Análise Ambiental de Imóvel Rural e **deve ser reaproveitado** em qualquer tela cujo resultado seja "grupos com tabelas dentro".

- **Props:** `conjuntos`, `onAbrirDescricao?`, `textoSemDadosTabela?`, `tituloPrevia?`, `className?`. Tipos em `ConjuntosAccordion.types.ts` (`ConjuntoAccordionItem`: `nome, descricao?, possui_dados?, total_registros, tabelas[{codigo?, tabela, total, colunas, preview, erro_tabela?}]`).
- **Comportamento:** clique na linha toda abre/fecha; botão `i` à esquerda abre a descrição (via `onAbrirDescricao`, normalmente num `Modal`); título centralizado; conjunto sem dados fica desabilitado.
- **Abrir:** animação suave de altura (`grid-template-rows 0fr → 1fr`, 0,28s). Se o conjunto tem **só 1 tabela com dados**, ela abre junto. Depois da animação o bloco "sobe" até o topo da área visível (só se estiver cortado).
- **Quem rola é o próprio componente.** Ele deve ser filho direto de um container `display:flex; flex-direction:column; min-height:0` (ex.: `.blocoResultado`). **Nunca** envolver em outro `div` com `overflow:auto`.
- **Scrollbar:** fina (8px), "no cantinho": vem da classe compartilhada `rolagemFina` (`styles/scroll.module.css`, ver seção 7): o container invade o padding do card (`--scroll-sangria`, padrão 14px) e o gutter é sempre reservado, então o conteúdo nunca muda de largura. Se o card pai não tiver padding lateral de 20px, ajustar `--scroll-sangria` (= padding do card − ~6px).
- **Sincronia obrigatória:** `DURACAO_ANIMACAO_MS` (no `.tsx`) = `transition` de `.colapsavel` (no `.css`).
- **Cores:** hover/aberto usam tons locais `--acc-tom-*` (verde translúcido). Nunca usar `--bg-surface` como hover (fica branco estourado).
- **Candidatos a extração:** `Colapsavel` (interno ao arquivo) vira `ui/colapsavel/` quando outra tela precisar de abrir/fechar animado.

### 4.6 Padrão "Últimas consultas" (telas de consulta)

Toda tela de consulta tem, na barra de ações: **Consultar · Limpar · Últimas consultas**. O botão abre um modal com os itens recentes e, em cada item, **Consultar novamente**.

**Frontend (por feature):**
- `components/HistoricoConsultasModal.tsx` + `.module.css` — usa `Modal` + `Button`; estados carregando / vazio / lista; mobile empilha item e botão (≤ 600px).
- `types.ts`: `ItemHistorico<Modulo>` (`id`, campos da consulta, `total`/`qtd`, `timestamp`).
- `api.ts`: `buscarHistorico<Modulo>(limite = 8)` → `GET /api/<modulo>/historico?limite=N`, aceita `{registros}` ou `{data:{registros}}`.
- `hooks.ts`: `historicoAberto`, `historicoItens`, `carregandoHistorico`, `abrirHistorico`, `fecharHistorico`, `reconsultarItem`, com `historicoSeqRef` (ignora resposta atrasada). O `consultar` **aceita os valores como argumento** (o estado do React ainda não atualizou ao reconsultar).
- Botão "Últimas consultas" fica `disabled` enquanto `carregando || carregandoHistorico`.
- Quando uma 3ª tela repetir o modal, extrair um `HistoricoModal` genérico para `components/ui/`.

**Backend (por módulo):**
- Rota `GET /historico` em `routes/<modulo>/routes.py`: exige sessão (401), usa `listar_ultimas_consultas_modulo(modulo, user_id, limite, status_geral_in=...)`, extrai os campos de `detalhes_json`, **deduplica** a mesma consulta (fica a mais recente) e devolve `api_ok(data={"registros": [...]})`.
- Só entram consultas **concluídas**; tentativas com erro (`ERRO_*`) ficam de fora.
- `limite` entre 1 e 50 (padrão 8). A rota busca 50 linhas e corta no limite depois de deduplicar.
- Formatar `timestamp` com `formatar_data_hora_auditoria` (`DD/MM/AAAA HH:MM:SS`).

---

## 5. Frontend — features (`src/features/<modulo>/`)

```
features/<modulo>/
├── api.ts                  # Chamadas HTTP (fetch), tratamento de erro/JSON
├── types.ts                # Interfaces TypeScript da feature
├── hooks.ts                # Estado da tela: filtros, debounce, paginação, concorrência
├── pages/
│   ├── <Modulo>Page.tsx            # Só composição: filtros + resultado + rodapé de ações
│   └── <Modulo>Page.module.css     # Estilos exclusivos da página
└── components/             # Modais, cards, badges EXCLUSIVOS desta feature
    └── <Nome>.tsx + <Nome>.module.css
```

### 5.1 Quem faz o quê

- **Page:** monta a tela. Não tem `fetch`, não tem regra de validação longa.
- **hooks.ts:** estado, efeitos, debounce, controle de concorrência. É onde mora a lógica.
- **api.ts:** a única camada que conhece URLs e `fetch`.
- **types.ts:** contratos com o backend; nome em PT-BR para entidades de domínio, como já usado.

### 5.2 Padrões obrigatórios nos hooks

- **Debounce** de 300–350 ms em campos de busca; Enter chama busca imediata (`buscarAgora`).
- **Não abrir `LoadingModal` de tela cheia** ao filtrar/digitar. Use estado leve (`atualizandoLista`). `LoadingModal` só em carga inicial e salvamento.
- **`requestSeqRef`** (e `montadoRef` se necessário) para ignorar respostas atrasadas e não atualizar estado após desmontar.
- **Evitar clique duplo:** bloquear ação enquanto `carregando`/`salvando`.

### 5.3 Feedback ao usuário

- Avisos rápidos: `useToastContext()` → `toastSuccess`, `toastWarning`, `toastError`, `toastInfo`.
- Modal largo (XL) só para inspeção rica (JSON, relatórios, tabelas extensas), com `table-layout: fixed` e truncamento seguro.

---

## 6. Esqueleto padrão das telas de consulta

Auditoria, Usuários, Trabalho Escravo e as próximas (Protocolo Primi, Boi na Linha, Análise de Imóvel Rural…) seguem **o mesmo layout**; muda só o conjunto de campos.

```
<div telaShell>
  <div conteudoPrincipal>
    <section blocoBase>        ← filtros / campos de consulta (Input/Select size="sm")
    <section blocoResultado>   ← tabela ou cartões de resultado (rolagem interna)
  </div>
  <footer barraAcoesTela>      ← ações: primária à esquerda/direita conforme tela
</div>
```

Regras:

- Ações do rodapé usam `Button size="sm"`; ação principal `primary`, demais `secondary`.
- No mobile a barra de ações vira coluna/linha cheia (`.botoesAcao > * { flex: 1 }`).
- Resultado com rolagem **dentro do bloco** (a janela não rola — `html/body/#root` têm `overflow: hidden`).
- Estados obrigatórios: **carregando, vazio, erro, com dados**.
- Se o resultado for em conjuntos/tabelas, usar `ConjuntosAccordion` direto dentro do `.blocoResultado` (seção 4.5), sem wrapper rolável.
- Toda tela de consulta inclui o botão **Últimas consultas** (seção 4.6).
- Quando 2+ telas repetirem esse esqueleto de forma idêntica, ele vira `ConsultaLayout` em `components/ui/`.

---

## 7. CSS e tokens

- **Fonte única:** `src/styles/theme.css`. Sempre usar `var(--token)`; o fallback entre vírgula é aceito só dentro de componentes `ui/`.
- **Tokens principais:**
  - Cores: `--primary`, `--primary-hover`, `--primary-active`, `--primary-ring`, `--danger`, `--danger-soft`, `--danger-border`, `--danger-ring`, `--warning`, `--info`
  - Superfícies/texto: `--bg-surface`, `--bg-surface-elevated`, `--bg-subtle`, `--text-primary`, `--text-secondary`, `--text-muted`, `--border-color`, `--border-strong`
  - Forma: `--radius-sm` (8px), `--radius-md` (12px)
  - Modal: `--overlay`, `--sombra-modal`, `--z-modal` (900), `--z-modal-confirmacao` (950)
  - Layout: `--sidebar-largura`, `--sidebar-recolhida`, `--topbar-mobile-altura`
  - Aliases em português (`--texto-principal`, `--superficie-card`, `--borda-suave`…) existem por compatibilidade; **em código novo prefira os tokens em inglês**.
- **CSS Modules:** um `.module.css` por componente/página. Para sobrescrever estado, aumente especificidade com composição (`.input.inputError`), nunca com `!important`.
- **Rolagem (padrão único):** toda área rolável dentro de um card usa `composes: rolagemFina from "../../../styles/scroll.module.css";` (barra fina de 8px no cantinho, sem empurrar o conteúdo). Não escrever `overflow-y:auto`, `::-webkit-scrollbar` nem `scrollbar-width` por tela. Exemplos: `AuditoriaPage.module.css` (`.tabelaWrap`) e `ConjuntosAccordion.module.css` (`.areaConjuntosScroll`). A área rolável deve ser filha de um flex column com `min-height:0` e **sem `width:100%`** (senão a sangria negativa não alarga a caixa).
- **Proibido:** hex solto (`#1f6f43`), sombras azuladas, `z-index` numérico no meio de arquivo, fundo de modal diferente do `--overlay`.
- **Animações:** durações e curvas ficam no próprio componente; não adicionar bloco `prefers-reduced-motion` na Sidebar (decisão deliberada do projeto — anulava as transições).
- **Altura da viewport:** usar `100dvh` (não `100vh`) para não estourar no mobile.

---

## 8. Layout, navegação e Sidebar

- `App.tsx` controla `rotaAtiva` (persistida em `localStorage` na chave `safa_rota_ativa`) e renderiza a página correspondente. Perfis sem permissão não veem os itens de Configurações (somente `master`/`gerente`).
- **Sidebar (desktop):** recolhida (76px), expande no hover/foco; submenu "Configurações" (Usuários, Auditoria, Importar Banco) abre com atraso de 180 ms para evitar "piscadas"; fecha com 150 ms de tolerância.
- **Sidebar (mobile):** vira gaveta (drawer) com topbar e backdrop.
- **Acessibilidade:** `aria-current`, `aria-expanded`, `aria-controls`; foco de teclado por `:focus-visible`.
- **Ícones:** `lucide-react` (exceção: `IconeBoi` SVG próprio).
- **Rolagem:** `.mainContent` tem `overflow: hidden`. Cada página que precisa rolar (ex.: `InicioPage`) **rola por conta própria**.
- **Pré-carregamento:** toda página nova entra em `PAGE_LOADERS` (`utils/preloadPages.ts`) com `Promise.allSettled`.

---

## 9. Onde colocar cada coisa (tabela de decisão)

| Eu preciso de… | Vai para |
|---|---|
| Botão, campo de texto, select | `components/ui/` (usar o existente) |
| Modal usado em 2+ telas | `components/ui/modal/` |
| Modal usado só em Usuários | `features/usuarios/components/` |
| Estado/filtros/debounce de uma tela | `features/<modulo>/hooks.ts` |
| Chamada HTTP | `features/<modulo>/api.ts` |
| Hook usado por várias features (ex.: `useDebounce`) | `src/hooks/` |
| Formatador/validador global (CPF/CNPJ) | `src/utils/` |
| Dados de sessão / usuário logado | `contexts/AuthContext` |
| Toast | `contexts/ToastContext` |
| Cor, espaçamento, raio, z-index | `styles/theme.css` |
| Regra de negócio no servidor | `backend/services/` |
| Endpoint | `backend/routes/` |
| Query / conexão | `backend/db/` |

---

## 10. Telas já implementadas

### 10.1 Auditoria (`config_auditoria`) — perfis `master` e `gerente`
- Filtros: módulo, usuário, busca (CPF/CNPJ, nome, status) com debounce + limpar.
- Tabela paginada (50/página), anterior/próximo; `scrollTop = 0` ao paginar.
- Formatação especial para eventos de usuário (`USUARIO_CRIADO/EDITADO/INATIVADO/REATIVADO`).
- Detalhes em `AuditoriaDetalheModal` (JSON/campos).
- Hook: `useAuditoria` (`atualizandoLista`, `requestSeqRef`).

### 10.2 Usuários (`config_usuarios`) — perfis `master` e `gerente`
- Filtros: Perfil, CAR Automático (todos/Sim/Não), Situação (ativo/inativo/todos), busca por login/nome/e-mail.
- Regras na UI: não inativar a própria conta; sem permissão ampla de master, só gerencia perfil `usuario`; ações bloqueadas durante `carregandoInicial`/`salvando`.
- Por linha: Editar, Ver auditoria, Inativar (ativos, exceto o próprio) ou Reativar (inativos, com `podeExcluir`).
- Rodapé: Novo usuário (`podeCriar`), Limpar filtros, Últimas auditorias.
- Componentes: `UsuarioFormModal`, `InativarUsuarioModal`, `AuditoriaUsuariosModal`.

### 10.3 Trabalho Escravo (`trabalho_escravo`) — qualquer usuário autenticado
- Campo CPF/CNPJ com máscara automática (CPF até 11 dígitos, CNPJ acima), limite de 14 dígitos (aviso `toastInfo`).
- Valida vazio, incompleto e dígitos verificadores **antes** de chamar a API; envia só dígitos.
- Consulta, histórico recente (modal, `buscarHistoricoTrabalhoEscravo(8)`) e reconsulta a partir do histórico.
- Concorrência: `consultaSeqRef`, `historicoSeqRef`, `montadoRef`.
- Botão Limpar só atua sem consulta em andamento.

### 10.4 Análise Ambiental de Imóvel Rural (`analise_imovel_rural`) — qualquer usuário autenticado
- Consulta por **CAR Estadual** (`NUMEROESTA`) e/ou **CAR Federal** (`CODIGO_CAR`); se informar os dois, devem ser do mesmo imóvel (validado no backend). Códigos são convertidos para maiúsculas.
- Resultado em `ConjuntosAccordion` (conjuntos → tabelas → prévia) com modal de descrição (`i`) e total geral de registros.
- Barra inferior: **Consultar · Limpar · Últimas consultas** (modal com **Consultar novamente**).
- Backend: `POST /consultar` (audita sucesso e erro) e `GET /historico` (só consultas concluídas do usuário logado, sem repetição). Base de dados: `.gpkg` via `get_gpkg_connection`.
- Hook `useAnaliseImovelRural`: `consultar(codigos?)`, `consultaSeqRef`, `historicoSeqRef`, `montadoRef`.

---

## 11. Checklist para criar uma nova tela

**Backend**
1. `routes/<modulo>.py` + `services/<modulo>_service.py`.
2. Validar sessão e perfil no servidor.
3. Registrar auditoria nas ações relevantes.
4. Registrar o blueprint em `app.py`.

**Frontend**
1. Criar `features/<modulo>/` com `types.ts`, `api.ts`, `hooks.ts`, `pages/<Modulo>Page.tsx` e `.module.css`.
2. Montar a tela com o esqueleto da seção 6 e componentes de `ui/` (**sem** botão/input/select próprios).
3. Hook com debounce, `requestSeqRef` e `atualizandoLista`.
4. Adicionar a rota em `AbaSistema`, `TITULOS_ROTA`, renderização condicional em `App.tsx` (e `ATALHOS_INICIO` se for módulo principal) e item na Sidebar.
5. Adicionar o `import()` em `utils/preloadPages.ts`.
6. Testar: carga inicial, filtros com debounce, estados vazio/erro, permissões por perfil, mobile (≤ 768px), navegação por teclado, fechamento suave da Sidebar.

### Módulos previstos
| Módulo | Pasta frontend | Backend |
|---|---|---|
| Protocolo Primi | `features/protocolo_primi/` | `routes/protocolo_primi.py` + `services/protocolo_primi_service.py` |
| Boi na Linha | `features/boi_na_linha/` | `routes/boi_na_linha.py` + service |
| Análise de Imóvel Rural | `features/analise_imovel_rural/` | `routes/analise_imovel_rural.py` + service |
| Gestão CAR Automático | `features/gestao_car_automatico/` (respeita `acesso_car_automatico`) | `routes/car_automatico.py` + service |
| Importar Banco | `features/importar_banco/` (pré-validação, progresso, confirmação antes de escrever) | `routes/importar_banco.py` + service (transação + auditoria) |

---

## 12. Regras para IAs (Gemini, Claude, etc.)

1. **Leia este arquivo primeiro.** Se algo aqui conflita com sua sugestão, siga o arquivo.
2. Entregue **arquivos completos** (`.tsx` + `.module.css`), prontos para substituir — não trechos soltos.
3. Nunca crie `<button>`, `<input>` ou `<select>` com CSS próprio quando houver `Button`, `Input` ou `Select`.
4. Nunca use cores/sombras fixas; use tokens. Se faltar token, proponha adicionar em `theme.css` explicitamente.
5. Não remonte campo com `key` para animar erro; use `shakeSignal`.
6. Não abra modal de loading ao digitar/filtrar.
7. Não mexa na Sidebar sem pedido explícito (transições foram calibradas à mão).
8. Não faça regra de segurança só no front.
9. Mudou padrão? **Atualize este arquivo** (seção 4, 7 ou 13) na mesma entrega.
10. Resultado em conjuntos/tabelas → `ConjuntosAccordion`; **não** criar accordion novo nem colocar outro `overflow:auto` em volta.
11. Tela de consulta nova → botão "Últimas consultas" + modal + rota `/historico` (seção 4.6) e auditoria nos dois caminhos do `/consultar`.
12. Informe quais arquivos foram alterados e quais pastas novas precisam ser criadas.

---

## 13. Pendências conhecidas (atualizar ao concluir)

- [ ] `Modal` já existe: conferir Esc, foco preso, trava de rolagem e `--overlay`; migrar `UsuarioFormModal`, `InativarUsuarioModal`, `AuditoriaUsuariosModal`, `AuditoriaDetalheModal` para ele.
- [ ] Análise Ambiental: diferenciar "código não encontrado na base" de "imóvel encontrado, sem registros ambientais" (hoje as duas situações mostram "Nenhum registro encontrado"; exige checar existência do CAR em `queries.py`).
- [ ] Dropdown de pesquisas anteriores ao focar os campos de CAR (usa o endpoint `/historico`).
- [ ] Rota `/consultar` da Análise Ambiental: capturar qualquer exceção (`except Exception`) e auditar como `ERRO_CONSULTA` (hoje só alguns erros do service são tratados).
- [ ] Transformar os verdes translúcidos (`rgba(31,111,67,…)`) em tokens no `theme.css` (`--primary-soft`, `--primary-soft-hover`).
- [ ] Trocar as setas `▼` do accordion por `ChevronDown` (lucide).
- [ ] Extrair `Colapsavel` e um `HistoricoModal` genérico para `components/ui/` quando houver a 3ª tela usando.
- [ ] Criar `ConfirmModal`.
- [ ] Criar `Badge` (diferenciar visualmente Master / Gerente / Usuário e Ativo / Inativo).
- [ ] Criar `ConsultaLayout` (CSS compartilhado: `telaShell`, `conteudoPrincipal`, `blocoBase`, `blocoResultado`, `cabecalhoTela`, `estadoGuia`, `resultadoTopo`, `barraAcoesTela`, `botoesAcao`, `dicaBarra` e o mobile) e aplicar nas 4 telas de consulta — hoje esses blocos estão copiados em cada `.module.css`.
- [ ] Corrigir no `UsuarioFormModal` o campo de telefone que perde o foco (trocar `key` por `shakeSignal`).
- [ ] Conferir que a `LoginPage` não é cortada por `overflow: hidden` em `html/body/#root`.
- [ ] Conferir que `InicioPage` rola sozinha.
- [ ] Remover do `theme.css` tokens/classes sem uso (`--footer-height`, `.session-shell`, `.session-card`, tokens antigos de largura da sidebar) após buscar no projeto.
- [ ] Remover CSS antigo duplicado de botão/input/select dos `.module.css` das telas já migradas.

---

## 14. Histórico

| Versão | Mudança |
|---|---|
| v1 | Documento de arquitetura inicial e telas implementadas |
| v2 | Sidebar finalizada, `Button`/`Input`/`Select`, tokens de modal/erro, esqueleto de telas de consulta |
| v4.2 | Rolagem fina compartilhada (`styles/scroll.module.css`, classe `rolagemFina`) aplicada na Auditoria e no `ConjuntosAccordion`; regra no padrão de CSS |
| v4.1 | Seção 0 "Comece aqui" com tela de referência e ordem de criação; padrão de validação de códigos (limites iguais no front e no back, dica em vez de bloqueio) |
| v4 | `ConjuntosAccordion` (animação, rolagem, scrollbar sem empurrar layout), padrão "Últimas consultas" (front + backend), convenções de auditoria por módulo, `Modal` registrado como existente |
| v3 | Estrutura backend/frontend: estrutura backend/frontend consolidada, tabela de decisão, regras para IAs, pendências |