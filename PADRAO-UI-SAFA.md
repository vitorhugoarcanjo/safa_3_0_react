# Padrão de UI do SAFA (React + TypeScript + CSS Modules)

Guia completo para o visual de qualquer tela do sistema no mesmo nível das telas
**CAR Automático**, **Gestão de Usuários** e **Início**, que são as referências.

Serve para duas coisas:
1. **Você** ajustar as próximas telas seguindo sempre o mesmo caminho.
2. **Outra IA** (Gemini, Claude etc.) entregar o mesmo resultado: cole a seção 14 no início da conversa.

Catálogo do que já é compartilhado (imports, `composes`, toast, modal): `PADRAO-UI-COMPARTILHADOS.md`.
Pastas de módulo novo: `PADRAO-MODULO-SAFA.md`.

> Regra de ouro: **só visual.** Lógica de negócio, chamadas de API, filtros, paginação, payloads e
> backend ficam intactos. Se uma melhoria exigir mexer na lógica (ex.: ordenação, paginação), ela
> é listada à parte e só entra com aprovação.

---

## 1. Contexto do projeto

| Item | Valor |
|---|---|
| Frontend | React + TypeScript (Vite), CSS Modules |
| Backend | Flask (não se mexe neste guia visual) |
| Ícones | `lucide-react` (ícones próprios, como o `IconeBoi`, seguem o mesmo traço de linha) |
| Tema global | `frontend/src/styles/theme.css` |
| CSS compartilhado | `tela-consulta`, `tabela-dados`, `tabela-responsiva`, `badge`, `scroll` em `frontend/src/styles/` |
| Componentes base | `Button`, `Input`, `Select`, `Modal`, `LoadingModal`, `AcoesLinha` (em `components/ui/`) |
| Feedback | `useToastContext` em `contexts/ToastContext.tsx` |
| Layout | `Sidebar` + `AppHeader` fixo no topo |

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
11. **Não redesenhar o que já é compartilhado.** Tabela, badge, casca e rolagem entram por `composes`.

---

## 4. Anatomia de uma tela de listagem

```
telaShell                 (coluna, altura total, overflow hidden)
├─ conteudoPrincipal      (coluna, flex:1)
│  ├─ blocoBase           card dos filtros
│  └─ blocoBase.blocoResultado   card da tabela (ou estadoGuia quando vazio)
└─ barraAcoesTela         barra inferior: ações + contador (ou ações em lote)
```

Na página, essas classes vêm de `composes` em `styles/tela-consulta.module.css`
(ver `UsuariosPage.module.css`). Não copie o bloco CSS de novo.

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
No mobile a linha vira grade e os campos ocupam a largura.

### Barra inferior

Use `composes: barraAcoesTela` / `botoesAcao` / `dicaBarraPilula`.
No celular (`<= 640px`) os botões ficam em linha, com rótulo curto (`rotuloCurto`).

---

## 5. Tabela padrão

CSS compartilhado: `frontend/src/styles/tabela-dados.module.css`.
A página faz `composes` de `tabelaWrap`, `tabela`, `colActions`, `linhaInativa`, `mono`, `textoTruncado`.

As variáveis `--linha-fundo-*` já vêm da base. Estado extra (ex.: `linhaSelecionada`) só troca `--linha-fundo`.

> **Nunca** deixe `scrollbar-gutter: stable` na `.tabelaWrap`: ele reserva ~8px vazios à direita e
> o cabeçalho parece cortado no canto da coluna de Ações.

### Truncamento de texto longo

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

Use o componente `AcoesLinha`. Ícones no PC largo; 3 pontinhos quando a tabela
rola na horizontal ou a tela aperta. Não monte `.rowActions` na página.

No tablet a tabela ganha `min-width`, rola na horizontal dentro do card e a
coluna de Ações fica sticky à direita (já está em `tabela-dados.module.css`).

Tabela que vira cartão no tablet: `tabela-responsiva.module.css` (Auditoria).

---

## 6. Badges (situação, status, perfil)

CSS compartilhado: `frontend/src/styles/badge.module.css`.
A página faz `composes` de `badge`, `comPonto`, `tomPrimario`, `tomPerigo`, `tomNeutro`, `tomForte`.

Regra de uso: **bolinha só em badge de situação/status** (ativo, enviado, pendente). Badge de
categoria (perfil) fica sem bolinha.

---

## 7. Botões

Sempre o componente `Button`. Nunca `<button>` com estilo próprio para ação comum.

| `variant` | Quando usar |
|---|---|
| `primary` | Ação principal da tela (Novo CAR, Novo usuário, Entrar, Importar) |
| `secondary` | Ações secundárias (Importar modelo, Limpar filtros, Configurações) |
| `danger` | Confirmação destrutiva em modal |
| `dangerSoft` | Ação destrutiva em destaque (ex.: "Excluir" na barra em lote) |
| `ghost` | Ações repetidas em linha de tabela (via `AcoesLinha`) |
| `ghostDanger` | Excluir/inativar em linha de tabela (via `AcoesLinha`) |

| `size` | Altura |
|---|---|
| `sm` | 36px (tabelas, barras, filtros) |
| `md` | 44px (padrão, formulários) |
| `lg` | 48px |

Botão só de ícone: `iconOnly` (quadrado, acompanha a altura) **sempre com `aria-label` e `title`**.

O `Button` já traz `white-space: nowrap`, `font-family: inherit`, `flex-shrink: 0`, foco visível e
spinner quando `isLoading`. Se um botão aparecer torto, **corrija no `Button`, não na tela**.

Gatilho bloqueado que precisa continuar clicável (para mostrar um aviso): use `bloqueado` no
`AcoesLinha`.

---

## 8. Chips de alternância (toggle)

Ex.: consultas `BNL`, `PRIMI`, `MON`. Componente com **CSS próprio**.

- **Todos com a mesma cor.** Marcado x desmarcado é a única diferença.
- Grid de 3 colunas iguais, para alinhar de linha para linha com ou sem o ícone de check.

```tsx
<button type="button" aria-pressed={ativa} disabled={disabled}
  title={`${nome}: ${ativa ? "marcado (clique para desmarcar)" : "desmarcado (clique para marcar)"}`}
  className={`${styles.chip} ${styles.chipBotao} ${ativa ? styles.chipAtivo : styles.chipInativo}`}>
  {ativa ? <Check size={11} strokeWidth={2.5} aria-hidden="true" /> : null}
  <span>{sigla}</span>
</button>
```

---

## 9. Modal

Formulário, detalhe e confirmação usam o `Modal` compartilhado
(`components/ui/modal/Modal.tsx`): overlay, foco, Escape, tamanhos `sm`/`md`/`lg`/`xl`, `footer`.

Confirmação destrutiva: `Modal` `size="sm"` + `Button variant="danger"`.
Carga bloqueante: `LoadingModal`, não um spinner solto na página.

Não recrie backdrop/card de modal na feature, salvo um fluxo antigo ainda não migrado.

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

Cards de status numa tela de gestão seguem o mesmo card (`blocoBase`), com badge de `badge.module.css`.

---

## 11. Responsividade

| Faixa | O que muda |
|---|---|
| `> 1024px` | Tabela espaçada, cabeçalho fixo, barra inferior em linha única |
| `<= 1024px` | Padding menor, tabela com `min-width` e rolagem horizontal dentro do card, coluna Ações sticky à direita, textos truncados mais curtos |
| `<= 768px` | Filtros em grade, `AcoesLinha` em 3 pontinhos, `safe-area-inset-bottom` |
| `<= 640px` | Barra inferior compacta, rótulo curto nos botões |

A página inteira **nunca** rola na horizontal; só a tabela, dentro do card.
`AcoesLinha` também vira 3 pontinhos quando a tabela começa a rolar, mesmo acima de 768px.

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
| Repetir 200 linhas de tabela/badge em cada tela | `composes` dos arquivos em `styles/` |
| Montar ícones de ação na mão | `AcoesLinha` |
| Toast/alerta próprio na página | `useToastContext` |
| Modal com backdrop copiado | `Modal` compartilhado |

---

## 14. Prompt pronto para colar em outra IA

Cole o texto abaixo no início da conversa e depois mande **um arquivo por vez**.

```text
Você é um engenheiro front-end sênior de SaaS. Vou te enviar telas de um sistema React + TypeScript
com CSS Modules (frontend Vite, backend Flask). Siga o padrão SAFA. Não invente componente que já
existe em frontend/src/components/ui/ nem CSS que já existe em frontend/src/styles/.

REGRAS (inegociáveis):
1. Use apenas variáveis do tema (theme.css): --superficie-card, --superficie-sutil, --borda-suave,
   --raio-card, --sombra-card, --texto-principal, --texto-secundario, --primary, --danger, --warning,
   --transicao-padrao etc. Nada de #hex ou rgba() soltos. Tons derivados: color-mix().
2. Estado visual vem de classe semântica aplicada no TSX (linhaInativa, linhaSelecionada,
   chipAtivo). Proibido :has(), nth-child, !important e :global() para estilizar componente filho.
3. Use sempre Button, Input, Select, Modal, LoadingModal, AcoesLinha e useToastContext.
   Ações de linha: AcoesLinha (ícones no PC largo; 3 pontinhos quando a tabela rola ou a tela aperta).
4. Cada componente tem o seu .module.css. Componente nunca importa CSS de página.
5. Casca, tabela e badge entram por composes de tela-consulta, tabela-dados (ou tabela-responsiva)
   e badge.module.css. Colunas centralizadas, cabeçalho sticky, texto longo truncado com <span> + title.
6. Badges: badge.module.css; bolinha só em badge de situação/status.
7. Não repita título/descrição dentro da tela (o AppHeader do topo já mostra). h1 só no header.
8. Sem faixa verde decorativa no topo dos cards.
9. Responsivo: desktop >1024, tablet <=1024 (tabela rola na horizontal, Ações sticky),
   mobile <=768 e <=640.
10. Acessibilidade: :focus-visible, prefers-reduced-motion, aria-label em botão só de ícone.
11. fetch só em api.ts, com credentials: "include". Página não chama a API direto.

ENTREGA:
- Devolva arquivos COMPLETOS, prontos para substituir, com o caminho no topo (comentário).
- Mantenha os mesmos nomes de classe quando possível; se renomear, atualize TSX e CSS juntos.
```

---

## 15. Passo a passo de trabalho (por tela)

1. **Receber os arquivos** da tela (`.tsx` + `.module.css`) e, quando a tela usa, o do componente filho.
2. **Ler o `.tsx` inteiro** e anotar as classes usadas e o estado que cada uma representa.
3. **Listar o que está fora do padrão** (cores soltas, `nth-child`, `:global`, título repetido, ações montadas na mão).
4. **Se o problema está num componente base**, corrigir no componente.
5. **Reescrever o `.module.css`**, compondo o CSS compartilhado e mantendo as classes que o TSX usa.
6. **Ajustar o TSX só na marcação** (classes, `span` de truncamento, `title`, `aria-*`). Nunca nos handlers, salvo troca explícita para componente compartilhado.
7. **Testar no navegador** em desktop, tablet (<= 1024px) e mobile (<= 768px), com poucos e com muitos registros.
8. **Entregar os arquivos completos** e uma lista curta do que mudou.

---

## 16. O que já foi compartilhado

- Tabela, badge, casca da tela e rolagem já estão em `frontend/src/styles/`.
- Ações de linha: `AcoesLinha`.
- Modal, loading e toast: componentes/contexto globais.
- Tela nova de listagem copia `UsuariosPage` e só acrescenta o CSS exclusivo dela.

---

## 17. Checklist final (antes de mostrar ao cliente)

- [ ] Nenhum handler, hook, endpoint ou payload alterado sem necessidade
- [ ] Sem título/descrição repetidos; `h1` só no AppHeader
- [ ] Colunas centralizadas, cabeçalho sticky, canto das Ações sem corte
- [ ] Ações de linha em `AcoesLinha`
- [ ] Badges no molde compartilhado; chips todos da mesma cor e alinhados
- [ ] Linha inativa/selecionada com fundo próprio, hover funcionando
- [ ] Testado em desktop, tablet e mobile, sem rolagem horizontal da página
- [ ] Tela com poucos registros, com muitos e vazia (estado vazio)
- [ ] Foco por teclado visível em tudo que é clicável
- [ ] Toast para sucesso/erro; LoadingModal na carga bloqueante
