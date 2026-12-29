<!-- docs/privado/modules/auth/MODULE.md -->
# Módulo: Autenticação (auth)

## Estado atual
- **Resumo:** Login, logout, consulta de sessão e presença em tempo real (`heartbeat`). A tela de login valida Login ID e senha, mostra o `LoadingModal` durante a autenticação e, se passar, pré-carrega as páginas. O logout também abre o `LoadingModal` (`Saindo...`) antes de voltar à tela de acesso. Enquanto a sessão estiver ativa, o `AuthContext` envia heartbeat a cada 60s com a aba visível.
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
  - `[POST] /api/auth/heartbeat`
- **Persistência:** sessão Flask com `session["user"]`. Usuário inativo recebe 403.
- **Presença:** login grava `esta_online`, `ultimo_login` e `ultimo_acesso`; logout zera `esta_online` e mantém o horário de saída; heartbeat renova `ultimo_acesso`. Janela online: 180s. Timestamps em horário local, no mesmo formato da auditoria.

## O que pode ser ajustado com segurança
- Visual da tela de login, textos e ordem de foco dos campos.
- Mensagens de erro, desde que o contrato JSON de `/login` e `/sessao` permaneça.

## O que NÃO quebrar / armadilhas
- Login envia `login_id` e `password_hash`.
- Sessão usa cookie (`credentials: "include"` / Axios `withCredentials`).
- Usuário inativo não pode autenticar.
- Após login ok, `AuthContext` pré-carrega as páginas antes de liberar o sistema.
- Logout mostra `LoadingModal` bloqueante; o toast `Saiu do sistema.` continua depois.
- Heartbeat com 401/403 encerra a sessão no front, sem loop de novas tentativas.
- Logout precisa gravar offline **antes** de `session.clear()`.

## Dívida técnica e pendências
- Documentar política de expiração da sessão e flags de cookie por ambiente.
