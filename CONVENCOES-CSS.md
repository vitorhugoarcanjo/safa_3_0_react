# Convenções de CSS (React + TypeScript + CSS Modules)

Guia curto para qualquer pessoa ou IA que mexer no visual do SAFA.
Exemplo de referência: `CarAutomaticoPage` + `CarConsultasBadges`.

## Regras

1. **Só tokens do tema.** Cores, raios, sombras e transições vêm do `theme.css`
   (`--superficie-card`, `--borda-suave`, `--primary`, `--danger`, `--transicao-padrao`...).
   Nada de `#hex` ou `rgba()` solto. Para tons derivados, use `color-mix()`.
2. **Estado vem de classe semântica**, aplicada no TSX a partir do estado real
   (`linhaInativa`, `linhaSelecionada`, `chipAtivo`). Proibido deduzir estado por
   `:has()`, `nth-child`, ordem das colunas ou `!important`.
3. **Sem `:global()` para estilizar componentes filhos** (`Button`, `Input`, `Select`).
   Quem ajusta o botão é o componente `Button` (variantes/tamanhos). Na tela, só
   posicionamento do contêiner (`gap`, `flex`, `justify-content`). Se precisar de
   filho direto, use `.contêiner > *`.
4. **Cada componente tem o seu `.module.css`.** Um componente nunca importa o CSS
   de uma página.
5. **Uma variável por decisão.** Ex.: a cor do fundo da linha é só `--linha-fundo`;
   cada estado troca a variável, não repete `background`.
6. **Truncar texto em tabela**: `<span>` interno com `max-width`, `overflow: hidden`,
   `text-overflow: ellipsis`, mais `title` com o texto completo. Não usar `max-width` em `td`.
7. **Elementos lado a lado têm a mesma altura** (input, select, botão `sm`).
8. **Acessibilidade:** `:focus-visible` em tudo que é clicável, `aria-pressed` em
   toggles, `prefers-reduced-motion` em toda animação.
9. **Responsivo em 3 pontos:** desktop (> 1024px), tablet (<= 1024px), mobile (<= 768px e <= 640px).
10. **Visual não toca em lógica:** chamadas de API, filtros, paginação e payloads ficam intactos.

## Checklist antes de entregar

- [ ] `grep -n "nth-child\|:global\|:has(\|!important"` no CSS retorna vazio
- [ ] Toda classe usada no TSX existe no CSS do próprio componente (e vice-versa)
- [ ] Nenhuma cor fora de `var(--...)`
- [ ] Testado em desktop, tablet e mobile, sem rolagem horizontal da página
