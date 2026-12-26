<!-- docs/privado/modules/usuarios/MODULE.md -->
# Módulo: Usuários (usuarios)

## Estado atual
- **Resumo:** Gestão de contas, perfis (`master`, `gerente`, `usuario`), situação ativo/inativo, acesso a CAR Automático e auditoria por usuário.
- **Caminho do doc:** `docs/privado/modules/usuarios/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/usuarios/pages/UsuariosPage.tsx`
  - `frontend/src/features/usuarios/hooks.ts`
  - `frontend/src/features/usuarios/api.ts`
  - `frontend/src/features/usuarios/types.ts`
  - `frontend/src/features/usuarios/components/UsuarioFormModal.tsx`
  - `frontend/src/features/usuarios/components/InativarUsuarioModal.tsx`
  - `frontend/src/features/usuarios/components/AuditoriaUsuariosModal.tsx`
- **Rotas backend (`backend/routes/usuarios/routes.py`):**
  - `[GET] /api/usuarios/`
  - `[POST] /api/usuarios/`
  - `[PUT] /api/usuarios/<id>`
  - `[DELETE] /api/usuarios/<id>` (inativa)
  - `[PATCH] /api/usuarios/<id>/reativar`
- **Permissões (`backend/routes/usuarios/permissions.py`):**
  - Master gerencia todos os perfis.
  - Gerente edita só `usuario`.
  - Só master inativa/reativa.
  - Ninguém inativa a própria conta.
- **Auditoria da tela:** o modal reusa `GET /api/auditoria/`.

## O que pode ser ajustado com segurança
- Layout da tabela, filtros e menu de ações no mobile.
- Textos de confirmação, mantendo as mesmas regras de permissão.

## O que NÃO quebrar / armadilhas
- Inativar não apaga histórico.
- Gerente não edita master nem outro gerente.
- A própria conta logada não pode ser inativada.
- No mobile, as ações da linha ficam no menu de 3 pontinhos (`AcoesLinha`).

## Dívida técnica e pendências
- Completar o inventário de campos persistidos na tabela de usuários.
