# Manual de Identidade Visual — AXIORA (`v1.0`)

> **Intelligence in every movement.**  
> Estética de instrumentação biomédica e design industrial suíço: **fosca, geométrica, precisa e sem estética genérica de IA**.

## 1. Estrutura deste pacote
- `brand/logo/axiora-wordmark-dark.jpg` — Conceito raster principal (16:9, fundo `#0E1012`).
- `brand/logo/axiora-app-icon-light.jpg` — Conceito raster ícone quadrado (1:1, fundo `#F2EFE9`).
- `brand/logo/axiora-wordmark-dark.svg` — Assinatura horizontal vetorial (header web / README).
- `brand/logo/axiora-mark-dark.svg` — Símbolo isolado vetorial (fundo escuro).
- `brand/logo/axiora-mark-light.svg` — Símbolo isolado vetorial (fundo claro `#F2EFE9`).
- `brand/logo/axiora-favicon.svg` — Favicon otimizado para 16–32 px.
- `brand/tokens/tokens.css` — Variáveis CSS prontas para importar em `web/app/src/styles.css`.
- `brand/tokens/tokens.json` — Tokens estruturados para Figma, mobile ou documentação.

## 2. Paleta Oficial (100% fosca, sem gradientes)
| Token | Hex | Uso |
|---|---|---|
| Carbono Fosco | `#0E1012` | Fundo principal (modo escuro) |
| Grafite | `#16191D` | Superfície de cards e painéis |
| Borda Técnica | `#262A30` | Divisórias `1px` |
| Papel Lab | `#F2EFE9` | Fundo claro/editorial, PDF e texto principal no modo escuro |
| Vermelho-Sinal | `#E6482E` | Pivô articular ativo, referência selecionada e foco |
| Cinza Neutro | `#9AA0A6` | Rótulos secundários e metadados |
| Baixa Visibilidade | `#6B7280` | Landmarks com confiança `< 0.70` |

## 3. Regra de ouro (não diagnóstica)
- **O vermelho-sinal `#E6482E` nunca representa "erro clínico", "doença" ou "postura ruim".** Ele é exclusivamente um marcador de instrumentação (pivô, seleção, eixo de calibração).
- Não usar semáforo verde/vermelho nem gradientes neon/roxo.

## 4. Tipografia
- **Display / Wordmark:** `Space Grotesk` (alternativa: `Barlow Semi Condensed`).
- **Interface (Web/App):** `Inter` (`400`, `500`, `600`).
- **Telemetria (ângulos, `cm`, `ICC`, `MDC₉₅`, `FPS`):** `JetBrains Mono` com `font-variant-numeric: tabular-nums`.

## 5. Como aplicar no `web/app/`
1. Copie `brand/tokens/tokens.css` para `web/app/src/tokens.css` e importe em `main.tsx`.
2. Copie `brand/logo/axiora-favicon.svg` para `web/app/public/favicon.svg` e referencie em `index.html`.
3. Use `brand/logo/axiora-wordmark-dark.svg` no cabeçalho do app e no topo do `README.md`.
