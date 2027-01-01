# Catálogo de Métricas — PosturaLab v2.0 (`docs/metric-catalog.md`)

> **Versão do catálogo:** `1.0.0` (referente ao protocolo `static-1.0` e contrato `assessment-view.v1`)  
> **Estado:** especificação normativa pré-implementação (`PL-02`).  
> **Finalidade:** definir de forma inequívoca o sistema de coordenadas, as fórmulas, as convenções de sinal, o mapeamento de landmarks, os critérios de qualidade e as limitações científicas de todas as **10 métricas do MVP**.

> **Aviso de escopo:** nenhuma métrica deste catálogo realiza diagnóstico clínico, classifica postura como "normal/alterada" ou substitui palpação anatômica, goniometria clínica ou captura 3D baseada em marcadores.

---

## 1. Sistema de coordenadas e normalização obrigatória

### 1.1 Da imagem ao espaço cartesiano de cálculo

Os detectores de pose entregam coordenadas normalizadas $(x, y) \in [0, 1]^2$ com origem no canto **superior esquerdo** da imagem ($+x$ para a direita, $+y$ para baixo). **Nunca** calcule ângulos diretamente sobre $(x, y)$ normalizados, pois imagens não quadradas (ex.: `1280×720`) distorcem severamente inclinações e ângulos internos.

Dada uma imagem de largura $W$ (`width_px > 0`) e altura $H$ (`height_px > 0`), converta cada ponto válido para coordenadas cartesianas em pixels com eixo vertical positivo para cima:

$$u = x \cdot W, \qquad v = y \cdot H, \qquad \mathbf{p} = \begin{pmatrix} p_x \\ p_y \end{pmatrix} = \begin{pmatrix} u \\ -v \end{pmatrix}$$

- Se houve *crop*, *resize* ou *letterbox* antes da inferência, desfaça a transformação geométrica **antes** de calcular $(u, v)$.
- Se `image.mirrored == true`, o espelhamento de visualização **não** pode trocar os rótulos anatômicos esquerdo/direito nem inverter o sinal final das métricas. A conversão para coordenadas de cálculo deve restaurar a imagem não espelhada: `u = (1 - x) * W`.

### 1.2 Convenção de lados anatômicos e direção anterior

- **`left` / `right`** referem-se sempre à **anatomia da pessoa avaliada**, nunca ao lado esquerdo/direito da tela.
- **Vista `frontal`:** a pessoa olha para a câmera. Em imagem não espelhada, o lado **direito anatômico** da pessoa aparece à **esquerda da imagem** ($p_{x,R} < p_{x,L}$).
- **Vista `lateral_right`:** o lado direito anatômico da pessoa está voltado para a câmera. A direção **anterior** (frente do corpo) aponta para a **direita da imagem** ($\text{anterior\_sign} = +1$).
- **Vista `lateral_left`:** o lado esquerdo anatômico da pessoa está voltado para a câmera. A direção **anterior** (frente do corpo) aponta para a **esquerda da imagem** ($\text{anterior\_sign} = -1$).

> **Regra de validação de orientação:** nas vistas laterais, a direção anterior efetiva $s_{\text{ant}} \in \{+1, -1\}$ deve ser confirmada pelos metadados da vista **e** checada heuristicamente quando `nose`/`ear` estiverem visíveis (ex.: `p_x(nose) > p_x(ear)` implica $s_{\text{ant}} = +1$). Em caso de divergência, marcar a captura como `retry` com aviso `VIEW_ORIENTATION_MISMATCH`.

### 1.3 Operadores geométricos base

- **Ponto médio:** $\mathbf{M}(A, B) = \frac{\mathbf{A} + \mathbf{B}}{2}$
- **Vetor e norma:** $\mathbf{u} = \mathbf{B} - \mathbf{A}$, $\|\mathbf{u}\| = \sqrt{u_x^2 + u_y^2}$
- **Limiar de degeneração:** vetor considerado inválido se $\|\mathbf{u}\| < \varepsilon_{\text{px}}$, com valor inicial $\varepsilon_{\text{px}} = 5{,}0\text{ px}$ (ajustável em validação `V1`).
- **Ângulo interno em `B` (0° a 180°):**

$$\alpha(\mathbf{A}, \mathbf{B}, \mathbf{C}) = \operatorname{atan2}\!\left(|u_x v_y - u_y v_x|,\; \mathbf{u} \cdot \mathbf{v}\right) \cdot \frac{180}{\pi}, \quad \mathbf{u}=\mathbf{A}-\mathbf{B},\; \mathbf{v}=\mathbf{C}-\mathbf{B}$$

- **Escala física (calibração):** quando `calibration.method != "none"` e `scale_cm_per_px` ($s > 0$) for válido:

$$d_{\text{cm}} = s \cdot d_{\text{px}}$$

Quando `calibration.method == "none"` (ou falha de calibração), qualquer métrica em `cm` deve retornar obrigatoriamente `value: null`, `status: "unavailable"` e `reason: "UNCALIBRATED"`.

---

## 2. Mapeamento de landmarks (MediaPipe ↔ COCO-17)

Este mapeamento prepara o motor biomecânico (`MetricEngine`) para permanecer agnóstico ao detector e facilita o benchmark futuro `PL-21` (YOLO-Pose / RTMPose).

| Nome canônico (`landmarks`) | MediaPipe Pose (33 pts) | COCO-17 (YOLO-Pose / RTMPose) | Uso nas métricas MVP |
|---|---:|---:|---|
| `left_ear` | 7 | 3 | `head_shoulder_angle`, `head_shoulder_offset` (`lateral_left`) |
| `right_ear` | 8 | 4 | `head_shoulder_angle`, `head_shoulder_offset` (`lateral_right`) |
| `left_shoulder` | 11 | 5 | Ombros, tronco, cabeça-ombro (`lateral_left`) |
| `right_shoulder` | 12 | 6 | Ombros, tronco, cabeça-ombro (`lateral_right`) |
| `left_hip` | 23 | 11 | Quadril, tronco, joelho (`left`) |
| `right_hip` | 24 | 12 | Quadril, tronco, joelho (`right`) |
| `left_knee` | 25 | 13 | `knee_projected_angle` (`left`) |
| `right_knee` | 26 | 14 | `knee_projected_angle` (`right`) |
| `left_ankle` | 27 | 15 | `shoulder_ankle_offset`, `knee_projected_angle` (`left`) |
| `right_ankle` | 28 | 16 | `shoulder_ankle_offset`, `knee_projected_angle` (`right`) |

> **Observação anatômica:** nenhum dos detectores acima fornece `C7`, `ASIS` (espinha ilíaca ântero-superior), centro patelar ou tuberosidade tibial. Todos os nomes e descrições na interface devem refletir essa natureza de landmark estimado superficialmente (Needham et al., 2021; Severijns et al., 2021).

---

## 3. Resumo do catálogo MVP (`static-1.0`)

| ID estável | Vista | `side` | Unidade | Calibração | Landmarks obrigatórios |
|---|---|---|---|---|---|
| `shoulder_tilt` | `frontal` | `none` | `deg` | Não | `left_shoulder`, `right_shoulder` |
| `shoulder_height_difference` | `frontal` | `none` | `cm` | **Sim** | `left_shoulder`, `right_shoulder` |
| `hip_line_tilt` | `frontal` | `none` | `deg` | Não | `left_hip`, `right_hip` |
| `hip_height_difference` | `frontal` | `none` | `cm` | **Sim** | `left_hip`, `right_hip` |
| `trunk_lateral_tilt` | `frontal` | `none` | `deg` | Não | `left_shoulder`, `right_shoulder`, `left_hip`, `right_hip` |
| `shoulder_ankle_offset` | `frontal` | `none` | `cm` | **Sim** | `left_shoulder`, `right_shoulder`, `left_ankle`, `right_ankle` |
| `knee_projected_angle` | `frontal` | `left` / `right` | `deg` | Não | `hip`, `knee`, `ankle` do mesmo lado |
| `head_shoulder_angle` | `lateral_left` / `lateral_right` | `left` / `right` | `deg` | Não | `ear`, `shoulder` do lado da câmera |
| `head_shoulder_offset` | `lateral_left` / `lateral_right` | `left` / `right` | `cm` | **Sim** | `ear`, `shoulder` do lado da câmera |
| `trunk_sagittal_tilt` | `lateral_left` / `lateral_right` | `left` / `right` | `deg` | Não | `shoulder`, `hip` do lado da câmera |

---

## 4. Especificação detalhada das 10 métricas

### 4.1 `shoulder_tilt` — Inclinação da linha dos ombros (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `deg` · Calibração: não exigida.
- **Vetor:** $\mathbf{d} = \mathbf{p}_{L,\text{sh}} - \mathbf{p}_{R,\text{sh}}$ (do ombro direito anatômico para o esquerdo anatômico).
- **Fórmula:**
$$\theta_{\text{sh}} = \operatorname{atan2}(d_y, d_x) \cdot \frac{180}{\pi}$$
  (com `d_x > 0` esperado em postura frontal normal; se `|d_x|` for muito pequeno ou `d_x <= 0`, marcar `INVALID_GEOMETRY` / possível troca de lado ou rotação severa).
- **Convenção de sinal:**
  - `> 0°`: ombro **esquerdo anatômico mais alto** que o direito.
  - `< 0°`: ombro **direito anatômico mais alto** que o esquerdo.
  - `0°`: linha dos ombros horizontal na imagem.
- **Faixa esperada de validação:** `[-30°, +30°]` (fora dessa faixa, emitir aviso `EXTREME_VALUE`, não mascarar).
- **Limitação / base científica:** Landmark de ombro não equivale ao acrômio palpado. Fundamentação: Ferreira et al. (2010, `ICC = 0,83`), Ferraris et al. (2025).

### 4.2 `shoulder_height_difference` — Desnível vertical entre ombros (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `cm` · Calibração: **obrigatória**.
- **Fórmula:**
$$\Delta y_{\text{sh}} = s \cdot (p_{y,L,\text{sh}} - p_{y,R,\text{sh}})$$
- **Convenção de sinal:**
  - `> 0 cm`: ombro **esquerdo anatômico mais alto**.
  - `< 0 cm`: ombro **direito anatômico mais alto**.
- **Limitação / base científica:** Sujeito a erro de escala/paralaxe caso a referência não esteja no mesmo plano dos ombros (Puig-Diví et al., 2019; Brewin & Kerwin, 2003). Sem calibração → `value: null`, `reason: "UNCALIBRATED"`.

### 4.3 `hip_line_tilt` — Inclinação da linha dos quadris (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `deg` · Calibração: não exigida.
- **Vetor:** $\mathbf{d} = \mathbf{p}_{L,\text{hip}} - \mathbf{p}_{R,\text{hip}}$.
- **Fórmula:**
$$\theta_{\text{hip}} = \operatorname{atan2}(d_y, d_x) \cdot \frac{180}{\pi}$$
- **Convenção de sinal:**
  - `> 0°`: quadril **esquerdo anatômico mais alto** que o direito.
  - `< 0°`: quadril **direito anatômico mais alto** que o esquerdo.
- **Limitação / base científica:** O quadril do MediaPipe **não** é a espinha ilíaca ântero-superior (`ASIS`). Estudos *markerless* reportam viés sistemático de **`~30–50 mm`** no centro articular do quadril (Needham et al., 2021).

### 4.4 `hip_height_difference` — Desnível vertical entre quadris (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `cm` · Calibração: **obrigatória**.
- **Fórmula:**
$$\Delta y_{\text{hip}} = s \cdot (p_{y,L,\text{hip}} - p_{y,R,\text{hip}})$$
- **Convenção de sinal:**
  - `> 0 cm`: quadril **esquerdo anatômico mais alto**.
  - `< 0 cm`: quadril **direito anatômico mais alto**.
- **Limitação / base científica:** Não usar para diagnosticar dismetria de membros inferiores ou obliquidade pélvica clínica; carrega o erro sistemático de quadril (~30–50 mm) somado à incerteza da escala.

### 4.5 `trunk_lateral_tilt` — Inclinação lateral do tronco (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `deg` · Calibração: não exigida.
- **Pontos médios:** $\mathbf{M}_{\text{hip}} = \mathbf{M}(\mathbf{p}_{L,\text{hip}}, \mathbf{p}_{R,\text{hip}})$ e $\mathbf{M}_{\text{sh}} = \mathbf{M}(\mathbf{p}_{L,\text{sh}}, \mathbf{p}_{R,\text{sh}})$.
- **Vetor:** $\mathbf{d} = \mathbf{M}_{\text{sh}} - \mathbf{M}_{\text{hip}}$ (da pelve para os ombros; $d_y > 0$ esperado).
- **Fórmula (ângulo em relação à vertical para cima $(0, 1)$):**
$$\theta_{\text{trunk,lat}} = \operatorname{atan2}(d_x, d_y) \cdot \frac{180}{\pi}$$
- **Convenção de sinal:**
  - `> 0°`: tronco inclinado para a **esquerda anatômica** da pessoa (ombros deslocados para $+x$ da imagem).
  - `< 0°`: tronco inclinado para a **direita anatômica** da pessoa (ombros deslocados para $-x$ da imagem).
  - `0°`: segmento $\mathbf{M}_{\text{hip}} \to \mathbf{M}_{\text{sh}}$ perfeitamente vertical.
- **Limitação / base científica:** Não representa ângulo de Cobb nem curvatura escoliótica segmentar (Furlanetto et al., 2016; Severijns et al., 2021).

### 4.6 `shoulder_ankle_offset` — Desvio horizontal ombros–tornozelos (frontal)
- **Vista / `side` / Unidade:** `frontal` · `none` · `cm` · Calibração: **obrigatória**.
- **Pontos médios:** $\mathbf{M}_{\text{sh}} = \mathbf{M}(\mathbf{p}_{L,\text{sh}}, \mathbf{p}_{R,\text{sh}})$ e $\mathbf{M}_{\text{ank}} = \mathbf{M}(\mathbf{p}_{L,\text{ank}}, \mathbf{p}_{R,\text{ank}})$.
- **Fórmula:**
$$\Delta x_{\text{sh-ank}} = s \cdot (M_{x,\text{sh}} - M_{x,\text{ank}})$$
- **Convenção de sinal:**
  - `> 0 cm`: ponto médio dos ombros deslocado para a **esquerda anatômica** em relação ao ponto médio dos tornozelos.
  - `< 0 cm`: ponto médio dos ombros deslocado para a **direita anatômica**.
- **Limitação / base científica:** **Não** é centro de massa (CoM) nem linha gravitacional real (Barra-López, 2024: mesmo em adultos saudáveis, os segmentos não se alinham em prumo perfeito).

### 4.7 `knee_projected_angle` — Ângulo interno projetado quadril–joelho–tornozelo (frontal)
- **Vista / `side` / Unidade:** `frontal` · duas entradas separadas: `left` e `right` · `deg` · Calibração: não exigida.
- **Fórmula:** para o lado $k \in \{\text{left}, \text{right}\}$:
$$\alpha_{\text{knee},k} = \alpha(\mathbf{p}_{k,\text{hip}},\; \mathbf{p}_{k,\text{knee}},\; \mathbf{p}_{k,\text{ankle}}) \in [0^\circ, 180^\circ]$$
- **Convenção de valor:**
  - `180°`: alinhamento colinear perfeito entre quadril, joelho e tornozelo no plano frontal projetado.
  - Valores menores que `180°`: desvio angular projetado (não assinado na v1.0; se uma versão futura adicionar sinal medial/lateral, deverá alterar a versão menor/maior do método e documentar).
- **Limitação / base científica:** **Não** é ângulo Q clínico (não identifica patela nem tuberosidade tibial) nem valgo dinâmico 3D (Skouras et al., 2022: 2D capta apenas ~1/3 dos componentes; Gwynne & Curran, 2014: estático `r = 0,64`, LoA `±5°`). Altamente dependente de *quality gate* (Yue et al., 2026).

### 4.8 `head_shoulder_angle` — Ângulo orelha–ombro projetado (lateral)
- **Vista / `side` / Unidade:** `lateral_right` (`side: "right"`) ou `lateral_left` (`side: "left"`) · `deg` · Calibração: não exigida.
- **Vetor:** $\mathbf{d} = \mathbf{p}_{k,\text{ear}} - \mathbf{p}_{k,\text{sh}}$, onde $k$ é **estritamente o lado voltado para a câmera**.
- **Fórmula (com normalização da direção anterior $s_{\text{ant}}$):**
$$\theta_{\text{hs}} = \operatorname{atan2}\!\left(d_y,\; s_{\text{ant}} \cdot d_x\right) \cdot \frac{180}{\pi}$$
  onde $s_{\text{ant}} = +1$ para `lateral_right` e $s_{\text{ant}} = -1$ para `lateral_left`.
- **Convenção de sinal / interpretação:**
  - `90°`: orelha diretamente acima do landmark do ombro.
  - `< 90°` (ex.: `61,4°`): orelha posicionada **anteriormente** ao ombro.
  - `> 90°`: orelha posicionada **posteriormente** ao ombro.
- **Exemplo numérico verificado (fixture da Seção 6 da especificação):**
  - Imagem `1280×720`, `view_type = "lateral_right"` ($s_{\text{ant}} = +1$), `mirrored = false`:
  - `right_ear = (0.512, 0.184)` → $\mathbf{p}_{\text{ear}} = (655{,}36,\; -132{,}48)\text{ px}$
  - `right_shoulder = (0.478, 0.295)` → $\mathbf{p}_{\text{sh}} = (611{,}84,\; -212{,}40)\text{ px}$
  - $\mathbf{d} = (43{,}52,\; 79{,}92)\text{ px}$ → $\theta_{\text{hs}} = \operatorname{atan2}(79{,}92,\; 43{,}52) \cdot 180/\pi = \mathbf{61{,}43^\circ}$ (`61.4` arredondado a 1 casa decimal).
- **Limitação / base científica:** **Não** é o ângulo craniovertebral (`CVA`) clássico, pois não identifica `C7`. Ruivo et al. (2014) demonstraram ausência de correlação significativa entre `CVA` e protrusão de ombro (`r = 0,057`, `p = 0,293`). Mesmo o CVA clássico deixa `47%–70%` da variância radiográfica sem explicação (Kawasaki et al., 2022; Oakley et al., 2024).

### 4.9 `head_shoulder_offset` — Deslocamento horizontal orelha–ombro (lateral)
- **Vista / `side` / Unidade:** `lateral_right` (`side: "right"`) ou `lateral_left` (`side: "left"`) · `cm` · Calibração: **obrigatória**.
- **Fórmula:**
$$\Delta x_{\text{hs}} = s \cdot s_{\text{ant}} \cdot (p_{x,k,\text{ear}} - p_{x,k,\text{sh}})$$
- **Convenção de sinal:**
  - `> 0 cm`: orelha **anterior** ao ombro (após normalização de vista).
  - `< 0 cm`: orelha **posterior** ao ombro.
- **Limitação / base científica:** Não substitui `C2–C7 SVA` radiográfico nem mede braço de alavanca biomecânico para cálculo direto de torque cervical (Nevins et al., 2014).

### 4.10 `trunk_sagittal_tilt` — Inclinação sagital do tronco (lateral)
- **Vista / `side` / Unidade:** `lateral_right` (`side: "right"`) ou `lateral_left` (`side: "left"`) · `deg` · Calibração: não exigida.
- **Vetor:** $\mathbf{d} = \mathbf{p}_{k,\text{sh}} - \mathbf{p}_{k,\text{hip}}$ (do quadril para o ombro do lado voltado para a câmera; $d_y > 0$ esperado).
- **Fórmula (ângulo em relação à vertical para cima, normalizado pela direção anterior $s_{\text{ant}}$):**
$$\theta_{\text{trunk,sag}} = \operatorname{atan2}\!\left(s_{\text{ant}} \cdot d_x,\; d_y\right) \cdot \frac{180}{\pi}$$
- **Convenção de sinal:**
  - `> 0°`: tronco inclinado **anteriormente** (ombro à frente do quadril).
  - `< 0°`: tronco inclinado **posteriormente** (ombro atrás do quadril).
  - `0°`: segmento quadril–ombro perfeitamente vertical na projeção 2D.
- **Limitação / base científica:** Medir sempre o lado próximo à câmera; o lado oposto/ocluído pode ter LoA até `2×` maior (Wade et al., 2023) e erro sistemático adicional de `~1°` (Ino et al., 2023).

---

## 5. Regras de qualidade, `status` e códigos de `reason`

| Campo `status` | Quando atribuir | `value` permitido |
|---|---|---|
| `valid` | Todos os landmarks obrigatórios dentro de `[0, 1]`, visibilidade `≥ 0,70`, geometria não degenerada, frames válidos suficientes (`≥ 15` e `≥ 80%` em webcam), dispersão temporal `≤ 2,0°` (quando aplicável) e calibração válida (para métricas em `cm`). | Número finito |
| `low_quality` | Métrica computável, mas com dispersão temporal elevada (`> 2,0°`), visibilidade marginal (`0,50 ≤ v < 0,70`), ou aviso não fatal de orientação/escala. | Número finito (com aviso explícito) |
| `unavailable` | Dependência ausente ou inválida (sem calibração para `cm`, ponto fora do quadro, visibilidade `< 0,50`, vetor degenerado ou vista incompatível). | **Obrigatório `null`** |

Códigos fechados recomendados para `reason` (em métricas) e `quality.warnings` (na captura):

| Código | Significado | Ação esperada na UI |
|---|---|---|
| `UNCALIBRATED` | Sem calibração válida (`method == "none"`) | Ocultar valor em `cm`; exibir aviso para calibrar |
| `CALIBRATION_FAILED` | Falha ao medir referência física/altura | Retornar `null` em `cm`; manter ângulos válidos |
| `LOW_VISIBILITY` | Visibilidade abaixo do limiar (`< 0,70` aviso / `< 0,50` bloqueio) | Sinalizar ponto de baixa confiança no esqueleto |
| `OUT_OF_FRAME` | Coordenada fora de `[0, 1]` | Marcar métricas dependentes como `unavailable` |
| `DEGENERATE_VECTOR` | Comprimento do segmento `< ε_px` (5 px) | Marcar como `unavailable` (evitar divisão/ângulo instável) |
| `HIGH_TEMPORAL_DISPERSION` | `temporal_sd > 2,0°` na janela estática | Marcar `low_quality`; sugerir recaptura |
| `INSUFFICIENT_FRAMES` | `< 15` frames válidos ou `< 80%` na webcam | Classificar captura como `retry` ou `rejected` |
| `VIEW_ORIENTATION_MISMATCH` | Heurística de nariz/orelha contradiz `view_type` | Solicitar revisão ou recaptura |
| `INVALID_GEOMETRY` | Ex.: `p_x(left_shoulder) <= p_x(right_shoulder)` em vista frontal | Alertar possível troca L/R ou rotação severa |
| `EXTREME_VALUE` | Resultado fora da faixa operacional esperada | Exibir sem ocultar, destacando para conferência |

**Mais de uma pessoa:** frames com mais de uma pessoa não entram nas medidas. Acima de 20% da janela (ou em imagem única), a captura é rejeitada e nenhum JSON é gerado. A contagem usa um detector de pessoas separado, pois o Pose Landmarker não detecta a segunda pessoa de forma confiável.

**`temporal_sd`:** desvio-padrão amostral da métrica calculada em cada frame válido. O `value` continua vindo da mediana das coordenadas.

---

## 6. Regras de compatibilidade para comparação (`PL-15`)

Duas capturas `A` e `B` só podem ser comparadas automaticamente quando **todos** os campos abaixo forem iguais:
1. `metric.id`
2. `metric.side`
3. `metric.unit`
4. `metric.method_version` (mesma versão principal; ex.: `1.x`)
5. `view_type` (ex.: `lateral_right` só compara com `lateral_right` — não misturar com `lateral_left` sem aviso explícito de assimetria anatômica)
6. `protocol_version` (ex.: `static-1.0`)
7. Para métricas em **`cm`**: ambas devem possuir calibração válida (`calibration.method != "none"`), com alerta se os métodos ou distâncias de calibração diferirem.

Cálculo: `delta = valor_B - valor_A` na unidade original (`deg` ou `cm`). Não exibir percentuais quando `|valor_A|` for próximo de zero, não classificar redução angular como "melhora clínica" e, após a validação `PL-18`, sinalizar diferenças onde $|\Delta| < \text{MDC}_{95}$ como compatíveis com o ruído de medição.

---

## 7. Casos de teste determinísticos obrigatórios (`V1 — PL-06`)

Todos os testes unitários em `analyzer-local/tests/` devem atingir erro angular **`≤ 0,01°`** nos casos não degenerados:

1. **Inclinação `0°`, `+30°`, `−30°`, `+45°`** em imagens quadradas (`1000×1000`) e retangulares (`1280×720`, `1920×1080`).
2. **Invariância a espelhamento:** `mirrored=true` com `x' = 1 - x` deve gerar exatamente o mesmo valor e sinal que `mirrored=false`.
3. **Simetria `lateral_right` vs `lateral_left`:** duas poses anatomicamente idênticas espelhadas horizontalmente devem produzir o **mesmo** `head_shoulder_angle`, `head_shoulder_offset` e `trunk_sagittal_tilt`.
4. **Fixture `61.4°` da Seção 6:** validar `right_ear=(0.512, 0.184)`, `right_shoulder=(0.478, 0.295)` em `1280×720` → `61.430° ± 0.01°`.
5. **Ângulo interno de joelho:** `180°` (colinear), `90°`, `170°` em ambos os lados.
6. **Degenerações:** vetor nulo (`A == B`), ponto fora de `[0, 1]`, ausência de calibração em métrica `cm`, `NaN`/`Infinity` → retorno seguro `value: null` + código `reason` correto.
