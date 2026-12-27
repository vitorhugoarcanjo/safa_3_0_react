# Padrão de módulo SAFA (front, back e banco)

Guia para criar ou ajustar um módulo novo **no mesmo desenho dos que já existem**.
O visual das telas continua em `PADRAO-UI-SAFA.md`, `CONVENCOES-CSS.md` e `PADRAO-UI-COMPARTILHADOS.md`.

Referências reais:

| Tipo de tela | Copiar de |
|---|---|
| Consulta (CAR, CPF, conjuntos) | `analise_imovel_rural` |
| Listagem / cadastro | `usuarios` ou `car_automatico` |
| Tabelas SQLite do sistema | `backend/models/car_automatico/` |

> `frontend/PADRAO_FRONTEND_SAFA.md` está desatualizado em caminhos de backend
> (`routes/x.py`, `backend/db/`). Para pasta e arquivo, vale **este** documento.

---

## 1. Nomes

| Onde | Forma | Exemplo |
|---|---|---|
| Pasta frontend e backend | `snake_case` | `analise_imovel_rural` |
| Prefixo da API | `kebab-case` | `/api/analise-imovel-rural` |
| Doc do módulo | `kebab-case` | `docs/privado/modules/analise-imovel-rural/MODULE.md` |
| Slug de auditoria / sessão | igual à pasta | `analise_imovel_rural` |

Não misturar: pasta `analise-imovel-rural` no front, ou API `/api/analise_imovel_rural`.

---

## 2. Mapa de pastas

```
projeto_safa_react/
├── PADRAO-UI-SAFA.md              # visual das telas
├── PADRAO-UI-COMPARTILHADOS.md    # componentes e CSS reutilizáveis
├── PADRAO-MODULO-SAFA.md          # este arquivo
├── CONVENCOES-CSS.md
│
├── backend/
│   ├── app.py                     # factory Flask
│   ├── instance/                  # validacion.db, car.db, *.gpkg
│   ├── config/
│   │   ├── settings.py            # caminhos dos bancos
│   │   ├── imports_rotas.py       # registra blueprints
│   │   ├── imports_tabelas.py     # cria/atualiza tabelas
│   │   └── criar_indices.py
│   ├── models/<modulo>/           # CREATE TABLE / ALTER incremental
│   ├── routes/<modulo>/           # HTTP + regra + SQL do módulo
│   ├── middlewares/auth_middleware.py
│   └── utils/
│       ├── responses.py           # api_ok / api_erro
│       └── database/
│           ├── db_validacion.py   # SQLite do sistema
│           └── db_gpkg.py         # base geoespacial
│
├── frontend/src/
│   ├── features/<modulo>/         # um módulo = uma pasta
│   ├── components/ui/             # Button, Input, Select, Modal, AcoesLinha…
│   ├── styles/                    # theme.css, tabela-dados, tela-consulta
│   ├── App.tsx
│   └── utils/preloadPages.ts
│
└── docs/privado/
    ├── modules/<modulo-kebab>/MODULE.md
    └── architecture/module-map.json
```

---

## 3. Banco de dados

Há **dois bancos**. Não misturar responsabilidade.

| Banco | Arquivo | Uso |
|---|---|---|
| Sistema | `backend/instance/validacion.db` | usuários, auditoria, cadastros, CAR automático |
| Geoespacial | `backend/instance/*.gpkg` | consultas de imóvel, CAR, camadas |

Caminhos só em `backend/config/settings.py` (`VALIDACION_DB_PATH`, `GPKG_DB_PATH`).
Conexão só por:

- `backend/utils/database/db_validacion.py` → `get_db_connection()`
- `backend/utils/database/db_gpkg.py` → conexão GPKG

### 3.1 Tabela nova

1. Criar `backend/models/<modulo>/`.
2. Um arquivo por tabela: `<nome_tabela>_table.py` (ou `<nome>.py` se o domínio for simples).
3. Função `criar_tabela_*()` idempotente:
   - se a tabela não existe → `CREATE TABLE`
   - se existe → `PRAGMA table_info` e `ALTER TABLE` só da coluna que falta
4. Exportar no `__init__.py` do domínio (`inicializar_tabelas_<modulo>()` se houver várias).
5. Chamar em `backend/config/imports_tabelas.py` → `criar_tabelas()`.
6. Índice novo entra em `backend/config/criar_indices.py`.

Não criar tabela dentro de `routes/` nem no frontend.
Não apagar coluna/tabela em produção sem plano de migração.

### 3.2 Quem fala com o banco

| Camada | Pode |
|---|---|
| `models/` | criar/alterar schema |
| `routes/<modulo>/queries.py` | `SELECT` / `INSERT` / `UPDATE` |
| `routes/<modulo>/service.py` | regra de negócio; chama queries |
| `routes/<modulo>/routes.py` | **não** abre conexão |

---

## 4. Backend de um módulo novo

```
backend/routes/<modulo>/
├── __init__.py
├── routes.py          # Blueprint, sessão, status HTTP
├── service.py         # regra de negócio, auditoria
├── queries.py         # SQL
├── validators.py      # entrada, limites, normalização
├── formatters.py      # linha do banco → JSON
└── permissions.py     # só se o módulo tiver perfil/flag
```

Consulta geoespacial grande pode ganhar subpastas (`validacoes/`, `relatorio/`), como Boi na Linha e Protocolo PRIMI.

### 4.1 Responsabilidade

| Arquivo | Faz | Não faz |
|---|---|---|
| `routes.py` | lê `request`/`session`, chama service, devolve JSON | SQL, regra longa |
| `service.py` | valida, orquestra, audita | `request` do Flask |
| `queries.py` | SQL parametrizado | decidir permissão de tela |
| `validators.py` | normalizar e recusar entrada inválida | gravar no banco |
| `formatters.py` | montar o JSON de saída | consultar |

### 4.2 Registro da API

Em `backend/config/imports_rotas.py`:

```python
from backend.routes.<modulo>.routes import <modulo>_bp
app.register_blueprint(<modulo>_bp, url_prefix="/api/<modulo-kebab>")
```

Não registrar blueprint direto em `app.py`.

### 4.3 Contrato HTTP

- Prefixo: `/api/<modulo-kebab>/...`
- Sessão obrigatória. Sem login → `401`.
- Sem permissão → `403`.
- Preferir `api_ok` / `api_erro` de `backend/utils/responses.py`.
- Erro para o usuário: mensagem em português, sem nome de coluna.
- Permissão de verdade fica no **servidor**. Esconder botão no front não basta.
- Ação relevante grava auditoria (`registrar_auditoria`) no sucesso e no erro de consulta.
- Tela de consulta: `POST /consultar` + `GET /historico`.

---

## 5. Frontend de um módulo novo

```
frontend/src/features/<modulo>/
├── types.ts
├── api.ts                 # único lugar com URL e fetch
├── hooks.ts               # estado da tela
├── pages/
│   ├── <Modulo>Page.tsx
│   └── <Modulo>Page.module.css
└── components/            # modal/badge só desta feature
    ├── <Nome>.tsx
    └── <Nome>.module.css
```

Módulo grande pode ter `hooks/` e `api/` em pasta, como `car_automatico`. O contrato continua o mesmo: página não faz `fetch`.

### 5.1 Quem faz o quê

| Arquivo | Faz |
|---|---|
| `pages/` | monta a tela com `Button`, `Input`, `Select`, `LoadingModal` |
| `hooks.ts` | filtro, debounce, paginação, `requestSeqRef` |
| `api.ts` | chama `/api/<modulo-kebab>/...` |
| `types.ts` | contrato com o backend |
| `components/` | modal exclusivo da feature |

Componente usado em 2+ telas sobe para `frontend/src/components/ui/`.

### 5.2 Ligar a tela no sistema

1. Tipo de rota em `Sidebar.tsx` (`AbaSistema`) e item de menu.
2. Título/descrição em `TITULOS_ROTA` e render em `App.tsx`.
3. Atalho em `ATALHOS_INICIO` se for módulo da tela inicial.
4. `import()` em `frontend/src/utils/preloadPages.ts`.
5. Permissão de menu no front **e** na rota Flask.

Visual: seguir `PADRAO-UI-SAFA.md`. Ações de linha usam `AcoesLinha` (ícones no PC largo; 3 pontinhos quando a tabela rola ou a tela aperta).

---

## 6. Documentação do módulo

Todo módulo novo ganha:

```
docs/privado/modules/<modulo-kebab>/MODULE.md
```

Com: resumo, arquivos front, rotas, tabelas, o que pode ajustar, o que não quebrar.

Depois de criar pasta, rota ou `MODULE.md`:

```bash
py scripts\gerar_mapa_modulos.py
```

A tela **Mapa de Módulos** lê `docs/privado/architecture/module-map.json`.

---

## 7. Checklist de módulo novo

**Banco**
- [ ] Tabela em `backend/models/<modulo>/`
- [ ] `criar_tabelas()` atualizado
- [ ] Índice em `criar_indices.py` se a consulta filtrar/ordenar
- [ ] Queries só em `queries.py`, via `get_db_connection()` ou GPKG

**Backend**
- [ ] Pasta `backend/routes/<modulo>/` com routes / service / queries / validators
- [ ] Blueprint em `imports_rotas.py` com prefixo `/api/<modulo-kebab>`
- [ ] Sessão + permissão no servidor
- [ ] Auditoria nas ações relevantes

**Frontend**
- [ ] Pasta `frontend/src/features/<modulo>/` com types, api, hooks, page
- [ ] `App.tsx`, Sidebar, `preloadPages.ts`
- [ ] Visual no padrão SAFA (`Button` / `Input` / `Select`, tokens, CSS Module)

**Doc**
- [ ] `MODULE.md`
- [ ] Mapa de módulos regenerado
