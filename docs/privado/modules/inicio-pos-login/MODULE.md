<!-- docs/privado/modules/inicio-pos-login/MODULE.md -->
# Módulo: Início Pós-Login (inicio_pos_login)

## Estado atual
- **Resumo:** Hub inicial depois da autenticação, com saudação e atalhos para os módulos liberados ao usuário.
- **Caminho do doc:** `docs/privado/modules/inicio-pos-login/MODULE.md`
- **Arquivos front:**
  - `frontend/src/features/inicio_pos_login/pages/InicioPage.tsx`
  - `frontend/src/features/inicio_pos_login/pages/InicioPage.module.css`
- **Rotas backend:** nenhuma. A tela só navega para outras features.
- **Origem dos atalhos:** `frontend/src/App.tsx` monta a lista conforme o perfil (`master`, `gerente`, `usuario`) e o acesso a CAR Automático.

## O que pode ser ajustado com segurança
- Visual dos cards, saudação e textos dos atalhos.
- Ordem visual dos atalhos, desde que a navegação continue usando as rotas de `AbaSistema`.

## O que NÃO quebrar / armadilhas
- Atalhos de módulos restritos não devem aparecer para quem não tem permissão.
- `onAbrirRota` precisa continuar batendo com as abas da Sidebar.

## Dívida técnica e pendências
- Não há API própria; o controle de acesso vive no `App.tsx` e na sessão.
