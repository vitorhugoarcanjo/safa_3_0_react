# UI compartilhada do SAFA

Catálogo do que **já existe e deve ser reutilizado**. Não recrie botão, input, modal,
toast, tabela ou badge dentro da feature.

Pastas e contratos de módulo: `PADRAO-MODULO-SAFA.md`.
Regras visuais: `PADRAO-UI-SAFA.md` e `CONVENCOES-CSS.md`.

A tela de banco **já tem lugar no menu**:

| Item | Valor atual |
|---|---|
| Rota | `config_importar_banco` |
| Menu | Configurações → **Importar Banco de Dados** |
| Quem vê | `master` e `gerente` (`podeAcessarConfig` em `App.tsx` / `Sidebar.tsx`) |
| Título no header | `🗄️ Configurações · Importar Banco de Dados` |
| Página hoje | ainda cai no fallback de `App.tsx` (título + descrição, sem tela) |

Não invente outra aba. Ligue a página nova nessa rota.

---

## 1. Onde está cada coisa

```
frontend/src/
├── App.tsx                          # liga a rota na página
├── components/
│   ├── layout/Sidebar.tsx           # menu, AbaSistema, permissão
│   ├── layout/AppHeader.tsx         # título/descrição da tela (não repetir na página)
│   └── ui/                          # componentes compartilhados
├── contexts/
│   ├── ToastContext.tsx             # useToastContext
│   └── AuthContext.tsx              # useAuth (usuário da sessão)
├── hooks/useToast.ts                # atalho do toast
├── styles/                          # CSS compartilhado (composes)
│   ├── theme.css                    # tokens
│   ├── tela-consulta.module.css     # casca da tela (filtros + card + barra)
│   ├── tabela-dados.module.css      # tabela de gestão (Usuários, CAR)
│   ├── tabela-responsiva.module.css # tabela vira cartão (Auditoria)
│   ├── badge.module.css
│   ├── scroll.module.css
│   └── historico-consultas.module.css
├── utils/preloadPages.ts
└── features/<modulo>/               # só o que é daquela tela
```

---

## 2. Componentes React compartilhados

Importe pelo caminho do arquivo. Não existe barrel `components/ui/index.ts`.

| Peça | Arquivo | Import típico (a partir de `features/<modulo>/pages`) |
|---|---|---|
| `Button` | `components/ui/button/Button.tsx` | `../../../components/ui/button/Button` |
| `Input` | `components/ui/input/Input.tsx` | `../../../components/ui/input/Input` |
| `Select` | `components/ui/select/Select.tsx` | `../../../components/ui/select/Select` |
| `Modal` | `components/ui/modal/Modal.tsx` | `../../../components/ui/modal/Modal` |
| `LoadingModal` | `components/ui/loading/LoadingModal.tsx` | `../../../components/ui/loading/LoadingModal` |
| `AcoesLinha` | `components/ui/acoes-linha/AcoesLinha.tsx` | `../../../components/ui/acoes-linha/AcoesLinha` |
| Toast | `contexts/ToastContext.tsx` | `../../../contexts/ToastContext` → `useToastContext` |
| Auth | `contexts/AuthContext.tsx` | `useAuth` se precisar do usuário logado |

Ícones: `lucide-react`, `strokeWidth={1.75}`, tamanho 14 na linha e 16–18 em botão com texto.

### Button

```tsx
<Button type="button" variant="primary" size="sm">Importar</Button>
<Button type="button" variant="secondary" size="sm">Limpar filtros</Button>
<Button type="button" variant="danger" size="sm">Substituir base</Button>
```

| `variant` | Uso |
|---|---|
| `primary` | ação principal |
| `secondary` | ação secundária |
| `danger` | confirmação destrutiva |
| `dangerSoft` | destrutiva em destaque na barra |
| `ghost` / `ghostDanger` | só dentro de `AcoesLinha` (o componente já aplica) |

`size="sm"` em tabela, filtro e barra. `isLoading` + `loadingText` no envio.
Botão só de ícone: `iconOnly` + `aria-label` + `title`.

### Input e Select

Sempre com `label` e `id`. Filtro de listagem: `size="sm"`.
Busca: `onClear` quando houver valor. Erro: `error="mensagem"`.

### Modal

Use o `Modal` compartilhado para formulário, detalhe e confirmação.
Tamanhos: `sm` 440px, `md` 640px, `lg` 920px, `xl`.
`footer` recebe os `Button`. `closeDisabled` enquanto salva.

Confirmação destrutiva: `Modal` `size="sm"` + `Button variant="danger"`.
Não copie o backdrop artesanal de `InativarUsuarioModal` / `CarImportarLoteModal`.

### LoadingModal

Carga inicial da tela e operação bloqueante (upload, validação, troca de base).
Passe `chave` estável, ex.: `"banco:importar"`.

### AcoesLinha

Coluna Ações da tabela. Ícones no PC largo; 3 pontinhos quando a tabela rola
ou a tela aperta. Não monte `Button ghost` na mão.

```tsx
<td className={styles.colActions}>
  <AcoesLinha
    rotulo={`Ações de ${item.nome}`}
    acoes={[
      {
        chave: "detalhe",
        rotulo: "Ver detalhe",
        icone: <Eye size={14} strokeWidth={1.75} />,
        ariaLabel: `Ver detalhe de ${item.nome}`,
        title: "Ver detalhe",
        onClick: () => abrirDetalhe(item),
      },
    ]}
  />
</td>
```

### Toast

O `ToastProvider` já envolve o `App`. Na página:

```tsx
const { toastSuccess, toastError, toastWarning, toastInfo } = useToastContext();
```

Erro de API → `toastError`. Sucesso de importação → `toastSuccess`.
Não crie faixa de alerta própria na tela.

---

## 3. CSS compartilhado (`composes`)

A página **não redesenha** casca, tabela nem badge. Compõe:

```css
/* features/<modulo>/pages/<Modulo>Page.module.css */
.telaShell { composes: telaShell from "../../../styles/tela-consulta.module.css"; }
.conteudoPrincipal { composes: conteudoPrincipal from "../../../styles/tela-consulta.module.css"; }
.blocoBase { composes: blocoBase from "../../../styles/tela-consulta.module.css"; }
.blocoResultadoTabela { composes: blocoResultadoTabela from "../../../styles/tela-consulta.module.css"; }
.estadoGuia { composes: estadoGuia from "../../../styles/tela-consulta.module.css"; }
.barraAcoesTela { composes: barraAcoesTela from "../../../styles/tela-consulta.module.css"; }
.botoesAcao { composes: botoesAcao from "../../../styles/tela-consulta.module.css"; }
.dicaBarraPilula { composes: dicaBarraPilula from "../../../styles/tela-consulta.module.css"; }
.rotuloCompleto { composes: rotuloCompleto from "../../../styles/tela-consulta.module.css"; }
.rotuloCurto { composes: rotuloCurto from "../../../styles/tela-consulta.module.css"; }

.tabelaWrap { composes: tabelaWrap from "../../../styles/tabela-dados.module.css"; }
.tabela { composes: tabela from "../../../styles/tabela-dados.module.css"; }
.colActions { composes: colActions from "../../../styles/tabela-dados.module.css"; }
.linhaInativa { composes: linhaInativa from "../../../styles/tabela-dados.module.css"; }
.mono { composes: mono from "../../../styles/tabela-dados.module.css"; }
.textoTruncado { composes: textoTruncado from "../../../styles/tabela-dados.module.css"; }

.badge { composes: badge from "../../../styles/badge.module.css"; }
.badgeComPonto { composes: comPonto from "../../../styles/badge.module.css"; }
.badgeOk { composes: tomPrimario from "../../../styles/badge.module.css"; }
.badgeErro { composes: tomPerigo from "../../../styles/badge.module.css"; }
.badgeNeutro { composes: tomNeutro from "../../../styles/badge.module.css"; }
```

| Arquivo | Quando usar |
|---|---|
| `tela-consulta.module.css` | casca de qualquer tela interna |
| `tabela-dados.module.css` | histórico/listagem com coluna Ações (igual Usuários/CAR) |
| `tabela-responsiva.module.css` | se a tabela precisar virar cartão no tablet (igual Auditoria). Cada `<td>` leva `data-label` |
| `badge.module.css` | status da base, validação, envio |
| `scroll.module.css` | área que precisa rolar (`rolagemFina`, `rolagemFinaLista`) |
| `theme.css` | tokens; a página não importa este arquivo, ele já é global |

Tokens: só `var(--...)`. Tom derivado: `color-mix()`. Sem `#hex` no CSS da tela.

O `AppHeader` já mostra título e descrição. A página **não** repete `h1`.

---

## 4. Peças que existem, mas não são desta tela

| Peça | Uso real | Tela de banco |
|---|---|---|
| `ConjuntosAccordion` | resultado de consulta CAR/PRIMI/Boi | não usar |
| `HistoricoConsultasModal` | últimas consultas de um módulo de busca | não usar; histórico da base é tabela |
| `PendenciasConsultaModal` | pendências de Boi/PRIMI | não usar |
| `historico-consultas.module.css` | cards daquele modal | não usar |

---

## 5. Telas para copiar o layout

| Precisa de | Olhar |
|---|---|
| Filtros + tabela + barra inferior + Ações | `features/usuarios/pages/UsuariosPage.tsx` + `.module.css` |
| Upload de arquivo + instruções | `features/car_automatico/components/CarImportarLoteModal.tsx` (fluxo; o visual novo deve usar `Modal`) |
| Confirmação antes de gravar | `Modal` + botões; referência de texto em `InativarUsuarioModal.tsx` |
| Tabela que vira cartão | `features/auditoria/pages/AuditoriaPage.tsx` + `.module.css` |
| Cards de status / métrica | `features/master_mapa/pages/MasterMapaPage.tsx` (métricas no topo; badges dessa tela ainda têm cor solta — na tela nova use `badge.module.css`) |
| `api.ts` com cookie de sessão | `features/usuarios/api.ts` (`credentials: "include"`) |

---

## 6. Como ligar a tela de banco

A rota e o menu **já existem**. Falta a página.

1. Criar `frontend/src/features/importar_banco/` (ou `banco_dados/`) com `types.ts`, `api.ts`, `hooks.ts`, `pages/`, `components/`.
2. Em `App.tsx`, renderizar a página quando `rotaAtiva === "config_importar_banco"` e `podeAcessarConfig`.
3. Tirar essa rota do fallback “ainda não implementada”.
4. Incluir o `import()` em `frontend/src/utils/preloadPages.ts`.
5. Sidebar: o item já está em `SUBITENS_CONFIG_SAFA`. Não criar outro.
6. Permissão de verdade no Flask (`master`/`gerente`). Esconder no front não basta.

`api.ts`: `fetch` com `credentials: "include"`. Upload: `FormData`, sem `Content-Type` manual.

---

## 7. O que mandar para outra IA

Mínimo para gerar a tela no padrão:

1. Este arquivo (`PADRAO-UI-COMPARTILHADOS.md`)
2. `PADRAO-UI-SAFA.md`
3. `CONVENCOES-CSS.md`
4. `PADRAO-MODULO-SAFA.md`
5. `frontend/src/App.tsx`
6. `frontend/src/components/layout/Sidebar.tsx`
7. `frontend/src/utils/preloadPages.ts`
8. `frontend/src/features/usuarios/pages/UsuariosPage.tsx`
9. `frontend/src/features/usuarios/pages/UsuariosPage.module.css`
10. `frontend/src/contexts/ToastContext.tsx`

Se for gerar upload: `CarImportarLoteModal.tsx`.
Se o histórico for longo no tablet: `AuditoriaPage.tsx` + `AuditoriaPage.module.css`.
Se for gerar o `api.ts`: `frontend/src/features/usuarios/api.ts`.

Não precisa mandar `theme.css` inteiro se este catálogo e o `PADRAO-UI-SAFA.md` forem juntos: os tokens já estão listados lá.

---

## 8. Checklist da tela nova

- [ ] Página em `features/`, sem `fetch` no `.tsx` da página
- [ ] `Button`, `Input`, `Select`, `Modal`, `LoadingModal`, `AcoesLinha`, `useToastContext`
- [ ] CSS da página só com `composes` + o que for exclusivo da tela
- [ ] Sem título repetido; `h1` só no `AppHeader`
- [ ] Rota `config_importar_banco` ligada em `App.tsx` e `preloadPages.ts`
- [ ] Só `master` e `gerente`
- [ ] Confirmação antes de substituir/importar base
- [ ] Loading bloqueante no upload/validação
