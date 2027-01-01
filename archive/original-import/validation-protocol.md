# Protocolo de Validação Experimental e Benchmarks — PosturaLab v2.0 (`docs/validation-protocol.md`)

> **Versão:** `1.0.0` (alinhado ao protocolo `static-1.0`, `docs/metric-catalog.md` e `docs/references.md`)\
> **Estado:** plano experimental pré-registro (`PL-18` / `PL-21`). **Nenhum resultado experimental foi coletado ainda.**\
> **Padrão de relato:** estruturado segundo o checklist internacional **GRRAS** (Kottner et al., 2011) para estudos de confiabilidade e concordância.

---

## 1. Objetivos e escopo

Este protocolo define como verificar, de forma reproduzível e auditável, a exatidão geométrica, a calibração dimensional, a repetibilidade entre capturas, a concordância contra referência e a robustez operacional do **PosturaLab v2.0**, **sem** fazer alegações clínicas nem diagnósticas.

**Princípios obrigatórios:**

1. **Separar *reliability* de *agreement*:** nunca relatar apenas ICC ou correlação de Pearson ($r$); sempre reportar erro absoluto na unidade física (`°` ou `cm`).
2. **Separar dispersão intra-janela de repetibilidade entre capturas:** o desvio-padrão dos frames dentro de 1–3 s mede *jitter* do detector, **não** erro de reposicionamento ou viés sistemático.
3. **Reportar falhas e denominadores:** capturas rejeitadas, métricas `unavailable` e casos extremos entram na taxa de falha — proibido selecionar apenas os melhores ensaios.
4. **Privacidade e ética:** não publicar fotos, vídeos ou coordenadas identificáveis no GitHub. Coleta formal com terceiros ou menores exige avaliação ética e base legal aplicável (LGPD).

---

## 2. Desenho experimental em quatro etapas (`V1` a `V4`)

### 2.1 `V1` — Verificação matemática determinística (sem câmera)

* **Alvo:** módulo `geometry/` e `metrics/` isolados, sem OpenCV UI, MediaPipe ou rede.
* **Casos obrigatórios:**
  * Ângulos conhecidos: `0°`, `+30°`, `−30°`, `+45°`, `90°`, `180°` em imagens quadradas (`1000×1000`) e retangulares (`1280×720`, `1920×1080`).
  * Invariância a espelhamento (`mirrored=true` com `x' = 1 - x` produz exatamente o mesmo valor e sinal).
  * Simetria `lateral_right` vs `lateral_left` (mesmo `head_shoulder_angle`, `head_shoulder_offset` e `trunk_sagittal_tilt`).
  * Fixture sintética da Seção 6 (`1280×720`, `right_ear=(0.512, 0.184)`, `right_shoulder=(0.478, 0.295)`) → **`61,43° ± 0,01°`**.
  * Degenerações: vetor nulo (`< 5 px`), coordenadas fora de `[0, 1]`, `NaN`/`Infinity`, ausência de calibração em métrica `cm` → retorno obrigatório `value: null` + `reason` válido.
* **Critério de aprovação:** erro angular `≤ 0,01°` em todos os casos não degenerados e 100% de aderência ao `assessment-view.v1.schema.json`.

### 2.2 `V2` — Validação de calibração dimensional e perspectiva

* **Objetivo:** medir erro relativo da escala física (Modo B) e quantificar o efeito de distância, posição no quadro e inclinação da câmera.
* **Montagem:**
  * Objeto rígido planar de dimensão conhecida (ex.: régua/haste ou retângulo com comprimento $L_{\text{cm}}$ medido com trena/paquímetro, mínimo `40–50 cm`, referência em Ferreira et al., 2010: `45 cm` e `90°`).
  * Câmera fixa em tripé, nivelada (nível de bolha), sem zoom variável, distância padronizada de **`3,0 m`** (baseada em Ruivo et al., 2014; Kawasaki et al., 2022; Furlanetto et al., 2012).
* **Condições testadas (3 repetições cada):**
  1. Referência **no mesmo plano** do segmento medido (centro do quadro, 90°).
  2. Referência deslocada para as **bordas** do quadro (avalia distorção radial).
  3. Referência **na parede atrás** do plano (quantifica erro de **paralaxe**).
  4. Câmera rotacionada obliquamente (ex.: `15°`, `30°` e `45°` fora da ortogonal — compara com Puig-Diví et al., 2019).
  5. Teste opcional comparando escala simples vs calibração intrínseca (**Zhang, 2000**) / **2D-DLT** (**Brewin & Kerwin, 2003**).
* **Métricas:** erro relativo `|medido - real| / real × 100%`, viés médio (`cm`) e erro absoluto (`mm`).
* **Critério preliminar:** erro relativo `≤ 5%` na condição padrão (centro, mesmo plano, 90°).

### 2.3 `V3` — Validade e repetibilidade em pose estática

* **Amostra do piloto exploratório:** **`5–10` adultos voluntários** (ou imagens privadas dos próprios desenvolvedores + dataset licenciado), com **`3` capturas independentes** por vista (`frontal`, `lateral_right`, `lateral_left`), saindo da posição entre cada captura.
  * *Nota amostral (Koo & Li, 2016; Hopkins, 2000):* `n = 5–10` serve para depurar falhas e estimar variabilidade inicial, **não** para generalização populacional (que exige `n ≈ 30–50`).
* **Protocolo de aquisição padronizado:**

| Parâmetro | Especificação | Base científica |
| --- | --- | --- |
| Distância câmera–sujeito | `2,5–3,0 m` fixos (marcar piso com fita) | Ruivo et al. (2014); Kawasaki et al. (2022); evitar `75 cm` (Oakley et al., 2024) |
| Altura da câmera | Nivelada com o tronco médio / linha da pelve (\~`1,10–1,30 m`) | Ruivo et al. (2014); Ferreira et al. (2010) |
| Margem de borda | `~0,5 m` livres acima da cabeça e abaixo dos pés | Ferreira et al. (2010) — reduz distorção radial |
| Orientação | `90°` ortogonal ao plano de medição | Puig-Diví et al. (2019) |
| Janela temporal | `3–5 s` contínuos (descartar `1 s` inicial se houver acomodação; meta ≥ `15` frames válidos e `≥ 80%`) | Ferraris et al. (2025) |
| Suavização nativa | `smooth_landmarks = False` no MediaPipe | Shrestha et al. (2026) — auditoria de filtragem |
| Agregação estática | Mediana das coordenadas **vs** mediana dos ângulos por frame (comparar as duas) | Seção 4.5 da especificação |
| Gate de visibilidade | `≥ 0,70` (`valid`); `0,50–0,69` (`low_quality`); `< 0,50` (`unavailable`) | Ferraris et al. (2025); Yue et al. (2026) |
| Lado na vista lateral | Avaliar **apenas** o lado voltado para a câmera | Wade et al. (2023); Ino et al. (2023) |

* **Referência (*ground truth* exploratório):** anotação manual cegada de pontos equivalentes em imagem (2 avaliadores independentes quando possível, registrando concordância inter-avaliador para saber a incerteza da própria referência).
* **Lembrete:** anotação manual em imagem 2D **não** é padrão-ouro ósseo/3D (como Vicon ou EOS); documentar sempre como concordância contra referência manual 2D.

### 2.4 `V4` — Testes de robustez e rejeição segura

Testar sistematicamente a taxa de rejeição e degradação de erro variando **uma condição por vez** em relação ao baseline:

1. **Iluminação:** boa/uniforme vs contraluz vs ambiente escuro.
2. **Vestimenta:** roupa ajustada vs larga/com dobras (evita oclusão do quadril/C7, como visto em Vasavada et al., 2015).
3. **Oclusão:** braços cruzados, objeto na frente das pernas, segunda pessoa no quadro.
4. **Resolução e aspecto:** `640×480`, `1280×720`, `1920×1080` e vertical `720×1280`.
5. **Distância / rotação:** sujeito rotacionado `~15°` e `~30°` fora do plano.

* **Critério:** falhas críticas (ex.: pessoa cortada, segunda pessoa, oclusão severa) devem disparar `retry`/`rejected` ou `unavailable` — **nunca** gerar número silenciosamente plausível.

---

## 3. Pipeline estatístico (implementar em `benchmarks/scripts/`)

### 3.1 Concordância contra referência (*agreement*)

1. **Erro absoluto médio (MAE)**, **RMSE** e **viés médio** ($\bar{d} = \frac{1}{N}\sum (\hat{y}_i - y_i)$) na unidade original (`°` ou `cm`).
2. **Bland–Altman para medições repetidas** (**Bland & Altman, 2007** — *não* usar a fórmula de 1999 com erro algébrico):
   * Decompor a variância via ANOVA de uma via para respeitar a dependência das múltiplas capturas da mesma pessoa.
   * Reportar viés + limites de concordância de 95% (**LoA**).
3. **IC 95% dos LoA:** calcular pelo método de forma fechada de **Zou (2013)**, que aceita número desbalanceado de réplicas (caso uma captura de um voluntário seja rejeitada pelo *quality gate*).

### 3.2 Repetibilidade entre capturas independentes (*reliability* + erro absoluto)

1. **`ICC(2,1)`** (*two-way mixed/random, absolute agreement, single measurement*) reportando obrigatoriamente **software/versão, modelo, tipo (`single`), definição e IC 95%**. Interpretar pelo **limite inferior do IC 95%** (**Koo & Li, 2016**):
   * `< 0,50`: pobre · `0,50–0,75`: moderada · `0,75–0,90`: boa · `> 0,90`: excelente.
2. **Erro Típico de Medida (TEM / SEM)** (**Hopkins, 2000**; **Weir, 2005**; **Bartlett & Frost, 2008**):
   * Para pares de tentativas sem viés sistemático: $\text{TEM} = \text{SEM} = s_{\text{diff}} / \sqrt{2}$.
   * Checar antes se há viés sistemático entre tentativas 1, 2 e 3 (aprendizagem/fadiga).
3. **Coeficiente de Repetibilidade / Mudança Mínima Detectável (`MDC₉₅`):**
   * Amostras grandes ($n \ge 30$): $\text{MDC}_{95} = 1{,}96 \cdot \sqrt{2} \cdot \text{SEM} \approx 2{,}77 \cdot \text{SEM}$.
   * Piloto pequeno (ex.: $n = 5$, $\nu = 4$): usar $t_{0{,}975,\nu}$ (**Hopkins, 2000**; para $n=5$, $t \approx 2{,}8 \implies \text{MDC}_{95} \approx 3{,}9 \cdot \text{SEM}$).
4. **Uso no produto (`PL-15`):** registrar o `MDC₉₅` empírico por métrica para que o comparador web sinalize $|\Delta| < \text{MDC}_{95}$ como diferença compatível com o ruído do protocolo.

---

## 4. Benchmark comparativo de detectores (`PL-21` — P1)

Executar sobre **exatamente as mesmas entradas, resolução e hardware** (com 1 rodada de *warm-up* descartada antes de cronometrar, separando tempo de carregamento do tempo de inferência):

| Configuração | Pontos avaliados | Licença a verificar antes de distribuir |
| --- | --- | --- |
| MediaPipe Pose **Lite** | 10 landmarks MVP | Apache-2.0 (conferir artefato fixado) |
| MediaPipe Pose **Full** (baseline) | 10 landmarks MVP | Apache-2.0 (conferir artefato fixado) |
| MediaPipe Pose **Heavy** | 10 landmarks MVP | Apache-2.0 (conferir artefato fixado) |
| **YOLO-Pose** (ex.: v8n / v11n) | Apenas os 10 pontos COCO-17 equivalentes | **AGPL-3.0 / Enterprise (Ultralytics) — exige ADR** |
| **RTMPose** (ex.: `RTMPose-s`) | Apenas os 10 pontos COCO-17 equivalentes | Conferir licença MMPose/ONNX (alternativa permissiva) |

Métricas registradas por hardware especificado (CPU, RAM, SO, versão Python/biblioteca): `MAE`, `RMSE`, `viés`, `taxa de falha/cobertura`, `dispersão temporal (SD)`, **`FPS` médio/p50/p95**, latência por frame (`ms`) e pico de RAM (`MB`).

---

## 5. Checklist GRRAS de relato (antes de publicar resultados em `benchmarks/results/`)

* \[ \] Título/resumo identifica se o estudo avalia *reliability*, *agreement* ou ambos.
* \[ \] Dispositivo, versão exata do modelo, flags (`smooth_landmarks`), câmera e resolução descritos.
* \[ \] População de voluntários (ou fonte do dataset) e critérios de inclusão/exclusão descritos.
* \[ \] Número real de sujeitos, avaliadores e réplicas incluídos (e excluídos, com motivo).
* \[ \] Intervalo entre capturas independentes e cegamento da anotação manual documentados.
* \[ \] Independência das réplicas verificada (não tratar frames como sujeitos independentes).
* \[ \] Modelo estatístico definido *a priori* (`ICC(2,1)`, Bland–Altman 2007, Zou 2013, `TEM`/`MDC₉₅`).
* \[ \] **Todos** os resultados incluem medidas de incerteza (**IC 95%**), na unidade física (`°` ou `cm`).
* \[ \] Falhas, taxas de rejeição e desvios do protocolo relatados integralmente.
* \[ \] Zero dados brutos pessoais (fotos, vídeos, coordenadas identificáveis) commitados no repositório.

---

## 6. Metas internas preliminares (critério de release v1.0)

| Critério | Meta preliminar | Comportamento se falhar |
| --- | --- | --- |
| `V1` — Geometria sintética | Erro `≤ 0,01°` | Bloqueia merge (bug matemático) |
| `V2` — Calibração física (plano central, 90°) | Erro relativo `≤ 5%` | Documentar limite ou exigir 2D-DLT/homografia |
| `V3` — Ângulos em protocolo controlado | `MAE ≤ 5°` vs referência manual | Rotular métrica como experimental e exibir erro |
| `V3` — Repetibilidade estática | `SD ≤ 2°` entre capturas independentes | Revisar protocolo de captura / agregação |
| `V4` — Taxa de rejeição segura | Sem saída silenciosamente falsa em oclusão/corte | Ajustar gates de visibilidade/enquadramento |
| Desempenho CPU | `≥ 10 FPS` na máquina de referência | Adotar `Lite` como padrão para CPU limitada |
| Contrato & segurança | 100% fixtures + zero acesso cruzado RLS | Bloqueia release v1.0 |