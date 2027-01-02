# Manual de Identidade Visual — AXIORA (`v4.0 · Goniometer Editorial`)

> **Intelligence in every movement.**  
> Estética de instrumentação biomédica e design industrial suíço: **fosca, geométrica, precisa e sem estética genérica de IA**.

## 1. Estrutura deste pacote
- `brand/logo/axiora-wordmark-dark.jpg` — **Logomarca oficial do site** (original).
- `brand/logo/axiora-app-icon-light.jpg` — **Ícone oficial do app** (original).
- `brand/logo/axiora-wordmark-dark.svg` / `-light.svg` — Logomarca vetorizada do original, para fundo escuro e claro.
- `brand/logo/axiora-mark-dark.svg` — Só o símbolo da logomarca.
- `brand/logo/axiora-app-icon-light.svg` — Ícone do app vetorizado do original.

Os SVGs são traçados das duas imagens oficiais. Não redesenhar, simplificar nem trocar proporções.

- `brand/tokens/tokens.css` — Variáveis CSS prontas para importar em `web/app/src/styles.css`.
- `brand/tokens/tokens.json` — Tokens estruturados para Figma, mobile ou documentação.

## 2. Paleta Oficial (100% fosca, sem gradientes)
| Token | Hex | Uso |
|---|---|---|
| Obsidian | `#090A0C` | Fundo principal |
| Surface 0 | `#0D0F13` | Superfície entre o fundo e os painéis |
| Panel | `#12151A` | Painéis |
| Panel raised / hover | `#181C23` / `#1E232C` | Painel elevado e estado de foco do mouse |
| Hairline | `#1E2228` | Divisórias `1px` e grade |
| Hairline forte | `#2E343E` | Contorno de painéis |
| Lab Paper | `#F2EFE9` | Texto, PDF e fundo claro |
| Lab Paper alt / linha | `#EAE5DC` / `#D4CEC2` | Variação e divisórias nas faixas claras |
| Paper ink / muted | `#0E1012` / `#525760` | Texto nas faixas claras |
| Texto secundário | `#B8BEC8` | Texto de apoio no fundo escuro |
| Neutral | `#8A919C` | Rótulos secundários |
| Signal | `#E6482E` | Pivô, medida desenhada, curva ativa, seleção e foco |

## 3. Regra de ouro (não diagnóstica)
- **O vermelho-sinal `#E6482E` nunca representa "erro clínico", "doença" ou "postura ruim".** Ele é exclusivamente um marcador de instrumentação (pivô, seleção, eixo de calibração).
- Não usar semáforo verde/vermelho nem gradientes neon/roxo.

## 4. Tipografia
- **Display / Wordmark:** `Space Grotesk` (alternativa: `Barlow Semi Condensed`).
- **Interface (Web/App):** `Inter` (`400`, `500`, `600`).
- **Telemetria (ângulos, `cm`, `ICC`, `MDC₉₅`, `FPS`):** `JetBrains Mono` com `font-variant-numeric: tabular-nums`.

## 5. Como aplicar no `web/app/`
1. Copie `brand/tokens/tokens.css` para `web/app/src/tokens.css` e importe em `main.tsx`.
2. O favicon e os ícones de `web/app/public/` saem de `brand/logo/axiora-app-icon-light`.
3. O site importa `brand/logo/axiora-wordmark-*.svg` direto desta pasta.
