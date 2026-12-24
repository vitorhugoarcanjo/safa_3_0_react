# Padrão de UI do SAFA (React + TypeScript + CSS Modules)

Guia completo para refatorar o visual de qualquer tela do sistema no mesmo nível das telas
**CAR Automático**, **Gestão de Usuários** e **Início**, que são as referências.

Serve para duas coisas:
1. **Você** ajustar as próximas telas seguindo sempre o mesmo caminho.
2. **Outra IA** (Gemini, Claude etc.) entregar o mesmo resultado: cole a seção 14 no início da conversa.

> Regra de ouro: **só visual.** Lógica de negócio, chamadas de API, filtros, paginação, payloads e
> backend ficam intactos. Se uma melhoria exigir mexer na lógica (ex.: ordenação, paginação), ela
> é listada à parte e só entra com aprovação.

---

## 1. Contexto do projeto

| Item | Valor |
|---|---|
| Frontend | React + TypeScript (Vite), CSS Modules |
| Backend | Flask (não se mexe) |
| Ícones | `lucide-react` (ícones próprios, como o `IconeBoi`, seguem o mesmo traço de linha) |
| Tema global | `frontend/src/styles/theme.css` |
| Rolagem fina compartilhada | `frontend/src/styles/scroll.module.css` (classe `rolagemFina`) |
| Componentes base | `Button`, `Input`, `Select`, `LoadingModal` (em `components/ui/`) |
| Layout | `Sidebar` (68px recolhida, 288px expandida) + `AppHeader` fixo de 30px no topo |

O **AppHeader** já mostra o nome da tela e a descrição. Por isso **a tela não repete título nem descrição**.
O `h1` da página é o do header; dentro da tela use `h2`/`h3`.

---

## 2. Tokens do tema (use só estes)

Nunca escreva `#hex`, `rgb()` ou `rgba()` no CSS de tela. Para tons derivados use `color-mix()`.

```css
/* Superfícies e texto */
--superficie-fundo  --superficie-card  --superficie-sutil
--texto-principal   --texto-secundario --texto-claro  --texto-claro-muted
--borda-suave       --border-color     --border-strong

/* Marca e estados */
--primary  --primary-hover  --primary-active  --primary-ring  --primary-text
--danger   --danger-soft    --danger-border   --danger-ring
--warning  --info
--folha-400  --folha-500  --floresta-700  --floresta-800  --floresta-900  --floresta-950

/* Forma, sombra, movimento */
--raio-card  --raio-item  --radius-sm  --radius-md
--sombra-card  --sombra-modal  --overlay
--transicao-padrao        /* 0.22s cubic-bezier(0.22, 1, 0.36, 1) */
--z-modal  --z-modal-confirmacao
```

**Não existe** token de "sucesso" separado. Use `--primary` para sucesso (ativo, enviado, marcado).
Aviso = `--warning`. Erro = `--danger`. Neutro/inativo = `--texto-secundario`.

---

## 3. Regras (inegociáveis)

1. **Só tokens.** Sem cor solta, nem como fallback (`var(--x, #fff)` também não).
2. **Estado vem de classe semântica aplicada no TSX**, calculada a partir do estado real
   (`linhaInativa`, `linhaSelecionada`, `chipAtivo`). Proibido deduzir estado por
   `:has()`, `nth-child`, posição da coluna ou `!important`.
3. **Sem `:global()` para estilizar componente filho** (`Button`, `Input`, `Select`).
   O ajuste certo é na **variante/propriedade do próprio componente**. A tela só posiciona o contêiner
   (`gap`, `flex`, `justify-content`). Para filhos diretos use `.contêiner > *`.
4. **Cada componente tem o seu `.module.css`.** Componente nunca importa CSS de página.
5. **Uma variável por decisão.** Ex.: o fundo da linha é só `--linha-fundo`; cada estado troca a
   variável em vez de repetir `background`.
6. **Truncar texto em tabela** com `<span>` interno (não com `max-width` no `td`).
7. **Itens lado a lado têm a mesma altura** (input, select, botão).
8. **Acessibilidade em tudo:** `:focus-visible`, `aria-pressed` em toggle, `aria-label` + `title`
   em botão só de ícone, `prefers-reduced-motion` em animação.
9. **Responsivo em 3 pontos:** desktop (> 1024px), tablet (<= 1024px), mobile (<= 768px e <= 640px).
10. **Preferir CSS que se adapta sozinho** (`auto-fill`/`minmax`, `clamp`) a empilhar media queries.

---

## 4. Anatomia de uma tela de listagem

```
telaShell                 (coluna, altura total, overflow hidden)
├─ conteudoPrincipal      (coluna, flex:1)
│  ├─ blocoBase           card dos filtros
│  └─ blocoBase.blocoResultado   card da tabela (ou estadoGuia quando vazio)
└─ barraAcoesTela         barra inferior: ações + contador (ou ações em lote)
```

```css
.telaShell {
  display: flex; flex-direction: column; flex: 1;
  min-height: 0; min-width: 0; width: 100%; gap: 12px; overflow: hidden;
}
.conteudoPrincipal {
  flex: 1; display: flex; flex-direction: column; gap: 12px;
  min-height: 0; min-width: 0; overflow: hidden;
}
.blocoBase {
  min-width: 0;
  background: var(--superficie-card);
  border: 1px solid var(--borda-suave);
  border-radius: var(--raio-card);
  padding: 16px 20px;
  box-shadow: var(--sombra-card);
}
.blocoResultado { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: 0; overflow: hidden; }
```

**Decisões já tomadas com o cliente (não reverter):**
- Sem faixa/linha verde decorativa no topo dos cards da tela.
- Sem título/descrição repetidos dentro da tela (o AppHeader já tem).
- Colunas da tabela com texto centralizado.

### Filtros

```css
.filtersRow { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 12px; }
.fieldGroup { flex: 0 1 190px; min-width: 160px; }
.grow       { flex: 1 1 260px; min-width: 240px; }
```

Botão de ação secundária da tela (ex.: "Configurações") vai **no fim da linha de filtros**.
No mobile a linha vira coluna e tudo ocupa 100%.

### Barra inferior

```css
.barraAcoesTela {
  flex-shrink: 0; display: flex; align-items: center; justify-content: space-between;
  gap: 16px; min-height: 58px; padding: 11px 20px;
  background: var(--superficie-card);
  border: 1px solid var(--borda-suave); border-bottom: none;
  border-radius: var(--raio-card) var(--raio-card) 0 0;
  box-shadow: 0 -8px 24px color-mix(in srgb, var(--floresta-900) 7%, transparent);
}
.botoesAcao { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; min-width: 0; }
.dicaBarra  { /* contador em pílula: "3 registros exibidos" */
  padding: 4px 10px; border-radius: 999px; background: var(--superficie-sutil);
  color: var(--texto-secundario); font-size: 0.78rem; font-weight: 600; white-space: nowrap;
}
```

No mobile: barra em coluna e botões em 2 colunas com `min-height: 40px`
(`.botoesAcao > * { flex: 1 1 calc(50% - 8px); min-height: 40px; }`).

---

## 5. Tabela padrão

### CSS

```css
.tabelaWrap { width: 100%; flex: 1; min-height: 0; overflow: auto; transition: opacity var(--transicao-padrao); }
.tabelaAtualizando { opacity: 0.72; }

/* separate (não collapse): a borda do cabeçalho sticky não some ao rolar */
.tabela { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.82rem; font-variant-numeric: tabular-nums; }
.tabela th, .tabela td { padding: 10px 12px; text-align: center; vertical-align: middle; white-space: nowrap; }
.tabela td { border-bottom: 1px solid var(--borda-suave); }
.tabela tbody tr:last-child td { border-bottom: none; }

.tabela th {
  position: sticky; top: 0; z-index: 2; height: 40px;
  background: var(--superficie-sutil);
  box-shadow: inset 0 -1px 0 var(--borda-suave);
  color: var(--texto-secundario);
  font-size: 0.7rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase;
}

/* O fundo da linha é decidido por UMA variável; cada estado só troca a variável */
.tabela tbody tr { --linha-fundo: var(--linha-fundo-base); }
.tabela tbody tr:hover { --linha-fundo: var(--linha-fundo-hover); }
.tabela tbody tr.linhaInativa { --linha-fundo: var(--linha-fundo-inativa); color: var(--texto-secundario); }
.tabela tbody tr.linhaSelecionada { --linha-fundo: var(--linha-fundo-selecionada); }
.tabela tbody td { background: var(--linha-fundo); transition: background-color var(--transicao-padrao); }
```

As variáveis `--linha-fundo-*` são definidas no `.telaShell` com `color-mix()` sobre `--superficie-card`
(base), `--superficie-sutil` (hover/inativa) e `--primary` (selecionada, 8% e 13% no hover).

> **Nunca** deixe `scrollbar-gutter: stable` na `.tabelaWrap`: ele reserva ~8px vazios à direita e
> o cabeçalho parece cortado no canto da coluna de Ações.

### Truncamento de texto longo

```css
.textoTruncado { --largura-max: 220px; display: block; max-width: var(--largura-max);
  margin-inline: auto; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.textoTruncadoLargo { --largura-max: 260px; }
```

```tsx
<td>
  <span className={styles.textoTruncado} title={car.nome_proprietario || undefined}>
    {car.nome_proprietario || "—"}
  </span>
</td>
```

### Estado da linha no TSX

```tsx
<tr
  key={item.id}
  className={
    [!ativo ? styles.linhaInativa : "", selecionado ? styles.linhaSelecionada : ""]
      .filter(Boolean).join(" ") || undefined
  }
>
```

### Coluna de ações

```css
.tabela .colActions { width: 1%; }
.rowActions { display: inline-flex; align-items: center; justify-content: center; gap: 4px; }
```

No tablet a tabela ganha `min-width` (ex.: 920–960px), rola na horizontal dentro do card e a
coluna de Ações fica `position: sticky; right: 0` (th com `z-index: 3`, td com `z-index: 1` e
sombra lateral por `color-mix`).

---

## 6. Badges (situação, status, perfil)

Um molde único. A cor vem de **uma variável `--tom`**; o resto é derivado dela.

```css
.badge {
  --tom: var(--texto-secundario);
  display: inline-flex; align-items: center; gap: 6px;
  padding: 3px 9px; border-radius: 999px;
  border: 1px solid color-mix(in srgb, var(--tom) 26%, transparent);
  background: color-mix(in srgb, var(--tom) 11%, var(--superficie-card));
  color: var(--tom);
  font-size: 0.68rem; font-weight: 700; line-height: 1.2; letter-spacing: 0.04em; text-transform: uppercase;
}
.badgeComPonto::before { content: ""; flex-shrink: 0; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }

.badgeAtivo, .badgeEnviado { --tom: var(--primary); }
.badgePendente             { --tom: var(--warning); }
.badgeErro                 { --tom: var(--danger); }
.badgeInativo              { --tom: var(--texto-secundario); }  /* ou --danger em tela de usuários */
```

Regra de uso: **bolinha só em badge de situação/status** (ativo, enviado, pendente). Badge de
categoria (perfil) fica sem bolinha.

---

## 7. Botões

Sempre o componente `Button`. Nunca `<button>` com estilo próprio para ação comum.

| `variant` | Quando usar |
|---|---|
| `primary` | Ação principal da tela (Novo CAR, Novo usuário, Entrar) |
| `secondary` | Ações secundárias (Importar, Limpar filtros, Configurações) |
| `danger` | Confirmação destrutiva em modal |
| `dangerSoft` | Ação destrutiva em destaque (ex.: "Excluir" na barra em lote) |
| `ghost` | Ações repetidas em linha de tabela (editar, auditoria, enviar) |
| `ghostDanger` | Excluir/inativar em linha de tabela (vermelho só no hover) |

| `size` | Altura |
|---|---|
| `sm` | 36px (tabelas, barras, filtros) |
| `md` | 44px (padrão, formulários) |
| `lg` | 48px |

Botão só de ícone: `iconOnly` (quadrado, acompanha a altura) **sempre com `aria-label` e `title`**:

```tsx
<Button type="button" variant="ghost" size="sm" iconOnly
  title="Editar CAR" aria-label={`Editar ${car.car_estadual}`} onClick={...}>
  <Pencil size={14} strokeWidth={1.75} />
</Button>
```

O `Button` já traz `white-space: nowrap`, `font-family: inherit`, `flex-shrink: 0`, foco visível e
spinner quando `isLoading`. Se um botão aparecer torto, **corrija no `Button`, não na tela**.

Gatilho bloqueado que precisa continuar clicável (para mostrar um aviso): `span role="button"
tabIndex={0} aria-disabled="true"`, com o mesmo tamanho (36×36) dos botões ghost ao lado.

---

## 8. Chips de alternância (toggle)

Ex.: consultas `BNL`, `PRIMI`, `MON`. Componente com **CSS próprio**.

- **Todos com a mesma cor.** Marcado x desmarcado é a única diferença.
- Grid de 3 colunas iguais, para alinhar de linha para linha com ou sem o ícone de check:

```css
.grupo { --largura-chip: 64px; display: inline-grid; grid-template-columns: repeat(3, var(--largura-chip)); gap: 6px; }
.chip  { display: inline-flex; align-items: center; justify-content: center; gap: 4px; width: 100%; height: 26px; padding: 0 6px;
         border-radius: 6px; border: 1px solid var(--borda-suave); font: inherit; font-size: 0.69rem; font-weight: 700; white-space: nowrap; }
.chipInativo { background: transparent; color: var(--texto-secundario); border-style: dashed; border-color: var(--border-strong); }
.chipAtivo   { background: color-mix(in srgb, var(--primary) 13%, var(--superficie-card)); color: var(--primary);
               border-style: solid; border-color: color-mix(in srgb, var(--primary) 55%, transparent); }
```

```tsx
<button type="button" aria-pressed={ativa} disabled={disabled}
  title={`${nome}: ${ativa ? "marcado (clique para desmarcar)" : "desmarcado (clique para marcar)"}`}
  className={`${styles.chip} ${styles.chipBotao} ${ativa ? styles.chipAtivo : styles.chipInativo}`}>
  {ativa ? <Check size={11} strokeWidth={2.5} aria-hidden="true" /> : null}
  <span>{sigla}</span>
</button>
```

---

## 9. Modal de confirmação (submodal)

```css
.submodalBackdrop { position: fixed; inset: 0; z-index: var(--z-modal-confirmacao); display: flex; align-items: center;
  justify-content: center; padding: 16px; background: var(--overlay); backdrop-filter: blur(2px); }
.submodalCard { display: flex; flex-direction: column; gap: 12px; width: 100%; max-width: 420px; padding: 20px 22px;
  border-radius: var(--raio-card); border: 1px solid var(--borda-suave); background: var(--superficie-card);
  box-shadow: inset 0 3px 0 var(--danger), var(--sombra-modal); }   /* faixa vermelha só em confirmação destrutiva */
.submodalFooter { display: flex; justify-content: flex-end; flex-wrap: wrap; gap: 8px; }
```

Entrada com animação curta (`translateY(10px) scale(0.98)` → normal, 0.22s) e `prefers-reduced-motion`.

---

## 10. Tela inicial / cards de módulo

- **Hero:** gradiente `--floresta-900` → `--floresta-800`, brilho radial decorativo no canto
  (`color-mix` de `--folha-400`), selo com bolinha de status, saudação por horário
  ("Bom dia/Boa tarde/Boa noite, {nome}").
- **Grade:** `grid-template-columns: repeat(auto-fill, minmax(min(100%, 290px), 1fr))`
  (sem media query).
- **Card:** ícone opcional em quadrado de 40px (`--primary` a 12%), título `h3`, descrição, botão
  `Button secondary sm` com seta. Hover: sobe 2px, borda e sombra mais fortes.
- **Rolagem:** a página precisa ter rolagem própria (`composes: rolagemFina from
  "../../../styles/scroll.module.css"; flex: 1; min-height: 0;`), porque o layout principal tem
  `overflow: hidden`.
- **Estado vazio** quando o perfil não tem módulos.

---

## 11. Responsividade

| Faixa | O que muda |
|---|---|
| `> 1024px` | Tabela espaçada, cabeçalho fixo, barra inferior em linha única |
| `<= 1024px` | Padding menor, tabela com `min-width` e rolagem horizontal dentro do card, coluna Ações sticky à direita, textos truncados mais curtos |
| `<= 768px` | Filtros em coluna 100%, barra inferior em coluna, botões em 2 colunas (`min-height: 40px`), `safe-area-inset-bottom` |
| `<= 640px` | Ajustes finos de chips (58px) e modais (botões esticados) |

A página inteira **nunca** rola na horizontal; só a tabela, dentro do card.

---

## 12. Acessibilidade (mínimo)

- `:focus-visible` em todo clicável (`outline: 2px solid var(--primary); outline-offset: 2px`).
- Botão só de ícone: `aria-label` + `title`.
- Toggle: `<button type="button" aria-pressed>`.
- Checkbox de seleção: `aria-label` com o identificador da linha.
- Modal: `role="dialog"` e `aria-modal="true"`.
- Animação: sempre com `@media (prefers-reduced-motion: reduce)`.
- Contraste: texto secundário sobre fundo de card/sutil (não use `--texto-claro-muted` em fundo claro).

---

## 13. Gambiarras comuns (errado → certo)

| Errado | Certo |
|---|---|
| `td:nth-child(3) { max-width: 220px }` | `<span className={styles.textoTruncado}>` dentro do `td` |
| `tr:has(input:checked) { ... }` | classe `linhaSelecionada` aplicada no TSX |
| `.botoes :global(button) { white-space: nowrap }` | corrigir no `Button.module.css` (`.btn`) |
| `background: #e3efe8` / `rgba(...)` | `var(--superficie-sutil)` / `color-mix(...)` |
| 3 cores diferentes para 3 chips iguais | uma cor; o estado muda marcado x desmarcado |
| Botão de ícone retangular (padding de botão com texto) | `iconOnly` |
| `scrollbar-gutter: stable` na tabela | remover (corta o canto das Ações) |
| Faixa verde decorativa no topo do card | não usar |
| Título/descrição repetidos na tela | o `AppHeader` já mostra |
| CSS do componente dentro do CSS da página | `.module.css` próprio do componente |
| Três `h1` na página | `h1` só no `AppHeader`; na tela use `h2`/`h3` |
| Repetir 200 linhas de tabela/badge em cada tela | extrair para `styles/` compartilhado (ver seção 16) |

---

## 14. Prompt pronto para colar em outra IA

Cole o texto abaixo no início da conversa e depois mande **um arquivo por vez** (`.tsx` e `.module.css` da tela).

```text
Você é um engenheiro front-end sênior de SaaS. Vou te enviar telas de um sistema React + TypeScript
com CSS Modules (frontend Vite, backend Flask). Sua tarefa é SÓ VISUAL: refatorar o CSS e a marcação
das telas para um nível de produto SaaS profissional, mantendo 100% da lógica, chamadas de API,
filtros, paginação e payloads. Não mexa no backend.

REGRAS (inegociáveis):
1. Use apenas variáveis do tema (theme.css): --superficie-card, --superficie-sutil, --borda-suave,
   --raio-card, --sombra-card, --texto-principal, --texto-secundario, --primary, --danger, --warning,
   --transicao-padrao etc. Nada de #hex ou rgba() soltos. Tons derivados: color-mix().
2. Estado visual vem de classe semântica aplicada no TSX (linhaInativa, linhaSelecionada,
   chipAtivo). Proibido :has(), nth-child, !important e :global() para estilizar componente filho.
3. Use sempre os componentes base (Button, Input, Select, LoadingModal). Ações de linha em tabela:
   Button variant="ghost" (excluir: "ghostDanger") com size="sm" e iconOnly, sempre com aria-label
   e title. Se um botão estiver torto, corrija no componente Button, não na tela.
4. Cada componente tem o seu .module.css. Componente nunca importa CSS de página.
5. Tabela: colunas centralizadas, cabeçalho sticky em caixa alta e pequeno, border-collapse:
   separate, fundo da linha controlado por uma única variável (--linha-fundo), texto longo truncado
   com <span> interno + title, coluna Ações com width:1%. Sem scrollbar-gutter: stable.
6. Badges: um molde único com a cor vinda de --tom; bolinha só em badge de situação/status.
7. Chips toggle: todos da mesma cor, grid de colunas iguais, aria-pressed.
8. Não repita título/descrição dentro da tela (o AppHeader do topo já mostra). h1 só no header.
9. Sem faixa verde decorativa no topo dos cards.
10. Responsivo: desktop >1024, tablet <=1024 (tabela rola na horizontal dentro do card, Ações
    sticky à direita), mobile <=768 e <=640 (filtros em coluna, botões em 2 colunas).
11. Acessibilidade: :focus-visible, prefers-reduced-motion, aria-label em botão só de ícone.

ENTREGA:
- Devolva arquivos COMPLETOS, prontos para substituir os meus (nada de trechos soltos), um por vez,
  com o caminho no topo (comentário). Avise quando precisar de outro arquivo (ex.: Button.module.css).
- Mantenha os mesmos nomes de classe quando possível; se renomear, atualize TSX e CSS juntos.
- No fim, liste em poucas linhas o que mudou e o que NÃO foi feito por exigir mexer na lógica.
```

---

## 15. Passo a passo de trabalho (por tela)

1. **Receber os arquivos** da tela (`.tsx` + `.module.css`) e, quando a tela usa, o do componente filho.
2. **Ler o `.tsx` inteiro** e anotar as classes usadas e o estado que cada uma representa.
3. **Listar o que está fora do padrão** (cores soltas, `nth-child`, `:global`, título repetido, botões com borda em linha de tabela, etc.).
4. **Se o problema está num componente base** (altura, nowrap, fonte), corrigir no componente.
5. **Reescrever o `.module.css` completo**, mantendo todas as classes que o TSX usa.
6. **Ajustar o TSX só na marcação** (classes, `span` de truncamento, `title`, `aria-*`). Nunca nos handlers.
7. **Rodar o verificador** (seção 17) e corrigir tudo que ele apontar.
8. **Testar no navegador** em desktop, tablet (<= 1024px) e mobile (<= 768px), com poucos e com muitos registros.
9. **Entregar os arquivos completos** e uma lista curta do que mudou e do que ficou pendente.

---

## 16. Pendências conhecidas e próximos passos

- **Altura de `Input` e `Select`:** hoje 40px, contra 36px dos botões `sm`. Para alinhar de verdade é
  preciso ajustar `Input.module.css` e `Select.module.css` (enviar os arquivos).
- **CSS compartilhado de tabela:** telas diferentes repetem tabela, badge e barra inferior.
  Extrair para `frontend/src/styles/tabela-dados.module.css` e usar `composes`, como já é feito com
  `scroll.module.css`. Fazer depois de 3 ou 4 telas ajustadas, para não abstrair cedo demais.
- **Ordenação por coluna e paginação:** mexem na lógica; só com aprovação.
- **Skeleton de carregamento** e destaque na linha recém-alterada: melhorias de percepção, opcionais.
- **Alteração global no `Button`:** `font-family: inherit` e spinner no `isLoading` valem para o
  sistema todo; passe os olhos no login e nos modais ao aplicar.

---

## 17. Verificação automática

O arquivo `verificar_css.py` confere cada tela contra as regras mecânicas:

```bash
python3 verificar_css.py \
  src/features/car_automatico/pages/CarAutomaticoPage.tsx \
  src/features/car_automatico/pages/CarAutomaticoPage.module.css
```

- **Erro** (sai com código 1): classe usada no TSX e ausente no CSS; `nth-child`, `:global`, `:has(`,
  `!important`; cor solta; chaves desbalanceadas.
- **Aviso:** classe no CSS que o TSX não usa (pode ser uso dinâmico).

Pode ser rodado com vários pares de uma vez (`tsx css tsx css ...`).

---

## 18. Checklist final (antes de mostrar ao cliente)

- [ ] `verificar_css.py` sem erros em todas as telas alteradas
- [ ] Nenhum handler, hook, endpoint ou payload alterado (diff do `.tsx` só em marcação)
- [ ] Sem título/descrição repetidos; `h1` só no AppHeader
- [ ] Colunas centralizadas, cabeçalho sticky, canto das Ações sem corte
- [ ] Ações de linha em `ghost` + `iconOnly` com `aria-label` e `title`
- [ ] Badges no molde único; chips todos da mesma cor e alinhados
- [ ] Linha inativa/selecionada com fundo próprio, hover funcionando
- [ ] Testado em desktop, tablet e mobile, sem rolagem horizontal da página
- [ ] Tela com poucos registros, com muitos e vazia (estado vazio)
- [ ] Foco por teclado visível em tudo que é clicável
