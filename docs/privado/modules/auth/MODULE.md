<!-- docs/privado/modules/auth/MODULE.md -->
# Módulo: Autenticação (auth)

## Estado atual
- **Resumo:** Login, logout e consulta de sessão. A tela de login valida Login ID e senha, mostra o `LoadingModal` durante a autenticação e, se passar, pré-carrega as páginas.
- **Caminho do doc:** `docs/privado/modules/auth/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/auth/pages/LoginPage.tsx`
  - `frontend/src/features/auth/api.ts`
  - `frontend/src/features/auth/types.ts`
  - `frontend/src/contexts/AuthContext.tsx`
- **Rotas backend (`backend/routes/auth/routes.py`):**
  - `[POST] /api/auth/login`
  - `[POST] /api/auth/logout`
  - `[GET] /api/auth/sessao`
- **Persistência:** sessão Flask com `session["user"]`. Usuário inativo recebe 403.

## O que pode ser ajustado com segurança
- Visual da tela de login, textos e ordem de foco dos campos.
- Mensagens de erro, desde que o contrato JSON de `/login` e `/sessao` permaneça.

## O que NÃO quebrar / armadilhas
- Login envia `login_id` e `password_hash`.
- Sessão usa cookie (`credentials: "include"` / Axios `withCredentials`).
- Usuário inativo não pode autenticar.
- Após login ok, `AuthContext` pré-carrega as páginas antes de liberar o sistema.

## Dívida técnica e pendências
- Documentar política de expiração da sessão e flags de cookie por ambiente.
