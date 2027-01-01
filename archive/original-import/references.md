# Base Científica e Referências — PosturaLab v2.0 (`docs/references.md`)

> **Documento de fundamentação científica** para o desenvolvimento, protocolo de aquisição, motor biomecânico, filtragem temporal, validação estatística e documentação de limitações do **PosturaLab v2.0**.\
> **Data de consolidação:** 1º de janeiro de 2027.\
> **Escopo:** 7 eixos temáticos (os 5 eixos da Seção 18 + *filtragem temporal* da Seção 4.5 + *benchmarks e diretrizes de relato* da Seção 9).\
> **Rigor e proveniência:** todos os autores, DOIs, PMIDs, PMCIDs, arXiv IDs, amostras, fórmulas e métricas numéricas abaixo foram verificados diretamente nas fontes consultadas. Campos não disponíveis em resumos/trechos públicos estão sinalizados explicitamente e consolidados na seção final de lacunas.

---

## 1. Matriz de fundamentação por métrica do MVP (Seção 5.2)

Esta tabela liga diretamente cada métrica da especificação v2.0 às evidências empíricas que definem sua nomenclatura, seus limites de validade e suas advertências na interface.

| ID estável (`metric-catalog.md`) | Vista | Evidência primária | Faixa de erro / evidência reportada | Ressalva obrigatória na UI / documentação |
| --- | --- | --- | --- | --- |
| `shoulder_tilt` | Frontal | Ferreira et al. (2010); Ferraris et al. (2025); Shrestha et al. (2026) | SAPO inter-avaliador `ICC(2,1) = 0,83`; MediaPipe 2D frontal bom vs Vicon; ombro abd. RMSE `9,00°–11,23°` | Landmarks são estimativas superficiais, não acrômio palpado; exige plano perpendicular (90°) |
| `shoulder_height_difference` | Frontal | Ferreira et al. (2010); Brewin & Kerwin (2003); Puig-Diví et al. (2019) | Erro de distância SAPO `1,8 ± 0,9 mm` em alvo rígido; erro horizontal triplica de 90° para 45° | Depende de calibração planar (Modo B); referência na parede gera paralaxe |
| `hip_line_tilt` | Frontal | Needham et al. (2021); Ferreira et al. (2010); Balci et al. (2026) | Viés sistemático do centro do quadril: **`~30–50 mm`** em *markerless*; SAPO ASIS `ICC = 0,84` | Não representa ASIS óssea real; herda viés sistemático de anotação dos datasets |
| `hip_height_difference` | Frontal | Needham et al. (2021); Ferreira et al. (2010) | Deslocamento sistemático `~30–50 mm` no quadril + propagação de erro da referência externa | Retornar `null` sem calibração; não inferir dismetria pélvica/membros |
| `trunk_lateral_tilt` | Frontal | Furlanetto et al. (2016); Barra-López (2024); Wade et al. (2023) | RoM frontal do tronco/quadril reduzida; no quadril frontal LoA chegou a 35–46% do RoM | Definir fórmula e eixo vertical explicitamente; não usar rótulo "normal/alterado" |
| `shoulder_ankle_offset` | Frontal | Barra-López (2024); Ferreira et al. (2010); Puig-Diví et al. (2019) | Pontos anatômicos **não** formam prumo vertical (Gangnet 2003: eixo **30 mm anterior** à linha gravitacional) | **Não** é centro de massa (CoM) nem linha gravitacional real |
| `knee_projected_angle` | Frontal | Gwynne & Curran (2014); Skouras et al. (2022); Yue et al. (2026) | 2D vs 3D estático: **`r = 0,64`**, LoA `±5°`; sem gate de qualidade no agachamento ICC cai de `0,773` para **`0,428`** | **Não** é ângulo Q clínico (2D perde rotação transversa e patela); requer *quality gate* |
| `head_shoulder_angle` | Lateral | Ruivo et al. (2014); Kawasaki et al. (2022); Oakley et al. (2024); Mylonas et al. (2022) | CVA vs ombro: **`r = 0,057` (*p* = 0,293)**; CVA vs radiografia: **`R² = 0,301–0,534`** | **Não** é CVA clássico (falta C7 palpado); não aplicar *cutoffs* clínicos universais |
| `head_shoulder_offset` | Lateral | Ruivo et al. (2014); Oakley et al. (2024); Severijns et al. (2021) | Palpação manual de C7/coluna tem erro alto (Robinson 2009: `κ = 0,18`; Severijns 2021: **32–37%** nível errado) | Métrica puramente geométrica projetada entre orelha e ombro; depende de calibração |
| `trunk_sagittal_tilt` | Lateral | Barra-López (2024); Wade et al. (2023); Ino et al. (2023) | Quadril `14 mm` ant., joelho `24 mm` post., tornozelo `48 mm` post. à gravidade; lado ocluído tem **LoA 2× maior** | Medir apenas o lado voltado para a câmera; reportar inclinação do segmento, não postura clínica |

---

## 2. Parâmetros de protocolo e arquitetura diretamente justificados

| Parâmetro do PosturaLab v2.0 | Valor / decisão adotada | Justificativa científica |
| --- | --- | --- |
| **Saída do MediaPipe** | Priorizar **2D (`x, y` → pixels)** em vez de `world_landmarks` 3D | Ferraris et al. (2025) e Balci et al. (2026): **2D superou 3D** (`ICC 0,848` vs `0,658`) e modelos mais pesados degradaram o *3D-uplifting* |
| **Distância câmera–sujeito** | **\~2,5–3,0 m** (evitar `< 1,5 m` / `75 cm`) | Ruivo et al. (2014), Kawasaki et al. (2022) e Furlanetto et al. (2012) usam `3,0 m`; Oakley et al. (2024) em `75 cm` agrava perspectiva |
| **Orientação da câmera** | **90° ortogonal e nivelada** (nível de bolha) | Puig-Diví et al. (2019): mesmo com grade homográfica, o erro típico em X **triplica** de `90° (TEE 1,042)` para `45° (TEE 3,043)` |
| **Margem no enquadramento** | **\~0,5 m** de margem livre acima/abaixo | Ferreira et al. (2010): reduz distorção radial de lente nas bordas da imagem |
| **Lado medido na vista lateral** | Apenas o **lado voltado para a câmera** | Wade et al. (2023): LoA do lado ocluído é **2× maior**; Ino et al. (2023): penalidade sistemática de **`~1°`** no lado oposto |
| **Suavização nativa do MediaPipe** | **`smooth_landmarks = False`** + filtro explícito auditável | Shrestha et al. (2026): desabilitar suavização opaca permite aplicar filtragem reproduzível e documentada |
| **Filtro em tempo real (webcam / Motion)** | **1€ Filter** (ex.: `fc_min = 1,0 Hz`, `β = 0,007`, `dcutoff = 1,0 Hz` a 60 Hz) | Casiez et al. (2012): lida com `dt` variável, custo O(1) e SEM **`0,004 mm`** vs `0,013–0,016 mm` (Butterworth fica para *offline*) |
| **Filtro offline (vídeo gravado / Motion)** | **Butterworth passa-baixa fase-zero** (`filtfilt`), corte adaptado ao FPS/ruído | Winter (2009) e Yu et al. (1999): corte ótimo correlaciona com FPS e nível de ruído (`R² = 0,96`), superando *residual analysis* fixa |
| **Janela estática** | Descartar extremos iniciais/finais; agregar por mediana | Ferraris et al. (2025): descartou 10 s iniciais e 5 s finais em coleta de 40 s para reduzir artefatos de acomodação |
| **Gate de visibilidade** | **`≥ 0,70`** (status explícito `valid` / `low_quality` / `unavailable`) | Ferraris et al. (2025) usou `0,7`; Yue et al. (2026) provou queda drástica de ICC (`0,773 → 0,428`) sem gate |
| **Baseline CPU vs modelo opcional** | **MediaPipe Pose** baseline; **YOLO-Pose / RTMPose** em `PL-21` | Hii et al. (2023): `Heavy` roda a **`~9 FPS`** em CPU i7-12700H; Cossin & Laforest (2026): MP `~45 FPS` vs YOLOv8 `~31 FPS`; RTMPose evita AGPL-3.0 |
| **Evolução da calibração (Seção 4.6)** | Modo B planar agora → **Zhang (2000) + 2D-DLT/homografia** depois | Brewin & Kerwin (2003): 2D-DLT supera escala simples sob *tilt*; Zhang (2000) corrige distorção radial (`k1, k2`); Ino et al. (2023) reduz MAE |

---

## 3. Análise de sensibilidade antropométrica — Torque cervical (Seção 5.3, pesquisa futura)

Antes de implementar qualquer estimativa de momento gravitacional externo $\tau = m \cdot g \cdot d$ em `N·m`, é obrigatório considerar a discrepância entre as tabelas antropométricas clássicas e a incerteza do braço de alavanca.

| Fonte antropométrica | Definição do segmento | Massa (% corporal) — Homens | Massa (% corporal) — Mulheres | Posição longitudinal do CoM |
| --- | --- | ---: | ---: | --- |
| **de Leva (1996)** | Cabeça (ajuste Zatsiorsky) | **6,94%** | **6,68%** | `59,76%` (H) / `58,94%` (M) vértex→gônios; `50,02%` / `48,41%` em equiv. cabeça+pescoço |
| **Dumas et al. (2007 — Corrigendum)** | Cabeça + Pescoço (`CJC → HV`) | **6,7%** | **6,7%** | `Y = 53,6%` (H, 149 mm de L=277 mm) / `57,5%` (M, 145 mm de L=253 mm) |
| **Clauser et al. (1969)** | Cabeça isolada (13 cadáveres H) | **7,3%** | — | `46,4%` abaixo do vértex (plano de Frankfurt) |
| **Dempster (1955) / Winter (2009)** | Cabeça + Pescoço | **7,3% (Clauser) / 8,1% (Winter)** | — | `46,40%` (vértex→gônios) na compilação Dempster/Clauser |
| **Plagenhoef et al. (1983)** | Cabeça + Pescoço (`topo → C7`) | **8,26%** | **8,20%** | Não confirmado no trecho primário consultado |

**Consequências quantitativas diretas para o PosturaLab:**

* **Spread de massa de \~23%:** entre `6,68%` (de Leva, M) e `8,26%` (Plagenhoef, H), apenas o coeficiente $m$ varia cerca de **23%**, inviabilizando adotar "7,5%" como constante universal.
* **Propagação pelo braço de alavanca:** segundo **Nevins, Zheng & Vasavada (2014)**, a variação interindividual na cinemática vertebral faz o coeficiente de variação (COV) da demanda gravitacional atingir **80–90%** (contra apenas 8–15% na força extensora).
* **Relação limitada com ângulo 2D externo:** segundo **Vasavada et al. (2015)**, ângulos externos explicam apenas **$0{,}48 < R^2 < 0{,}64$** da demanda gravitacional real em `C6–C7`.
* **Decisão de produto:** manter fora do MVP; nunca exibir "peso aparente em kgf/lbs" (estilo Hansraj 2014) nem inferir risco clínico de dor (**Damasceno et al. 2018**: `OR = 1,66`, `p = 0,29`).

---

## 4. Protocolo estatístico recomendado para `benchmarks/` (Seção 9)

Para que os experimentos do PosturaLab v2.0 (PL-18 e PL-21) atendam ao padrão **GRRAS (Kottner et al., 2011)**:

1. **Separar *reliability* de *agreement*** (Bartlett & Frost 2008; Kottner et al. 2011): nunca reportar apenas ICC ou correlação de Pearson ($r$). Reportar sempre erro absoluto na unidade original (`°` ou `cm`).
2. **Repetibilidade intra-protocolo (entre capturas independentes, nunca entre frames da mesma janela):**
   * Calcular `ICC(2,1)` (*two-way mixed/random, absolute agreement, single measurement*) reportando **modelo, tipo, definição, software e IC 95%**, interpretado pelo **limite inferior do IC 95%** (Koo & Li 2016: `<0,50` pobre, `0,50–0,75` moderada, `0,75–0,90` boa, `>0,90` excelente).
   * Calcular $\text{TEM} = s_{\text{diff}} / \sqrt{2}$ (Hopkins 2000) / $S_w$ (SEM; Weir 2005; Bartlett & Frost 2008).
   * Calcular o Coeficiente de Repetibilidade / Mudança Mínima Detectável: $\text{MDC}_{95} = \text{CR}_{95} = t_{0{,}975,\nu} \cdot \sqrt{2} \cdot \text{SEM}$ (usar `1,96` → `2,77 × SEM` apenas para amostras grandes; em piloto pequeno $n=5$, `t ≈ 2,8` → `3,9 × SEM` segundo Hopkins 2000).
3. **Concordância contra referência (*ground truth*) ou entre detectores:**
   * Usar **Bland–Altman para medições repetidas** (Bland & Altman 2007, **não** o de 1999 devido ao erro algébrico corrigido).
   * Calcular IC 95% dos LoA pelo método fechado de **Zou (2013)** (aceita número desbalanceado de réplicas após rejeições do *quality gate*).
4. **Tamanho amostral:** piloto de `5–10` voluntários serve para descobrir falhas e calibrar o protocolo; para precisão estatística sólida de confiabilidade, a referência é **\~30 sujeitos heterogêneos** (Koo & Li 2016) a **\~50 sujeitos × 3 tentativas** (Hopkins 2000).
5. **Comparador do produto (`PL-15`):** marcar diferenças $|\Delta| < \text{MDC}_{95}$ como compatíveis com o ruído de medição, nunca como "evolução clínica".

---

## 5. Catálogo completo de referências verificadas

### 5.1 Estimativa de pose sem marcadores (MediaPipe, YOLO, OpenPose, MoveNet, RTMPose)

#### 1. Bazarevsky et al. (2020) — BlazePose (MediaPipe Pose)

* **Título:** *BlazePose: On-device Real-time Body Pose tracking*
* **Autores:** Valentin Bazarevsky, Ivan Grishchenko, Karthik Raveendran, Tyler Zhu, Fan Zhang, Matthias Grundmann
* **Veículo:** *CVPR Workshop on Computer Vision for Augmented and Virtual Reality*, 2020 (4 pp.)
* **Links:** DOI `10.48550/arXiv.2006.10204` | [arXiv:2006.10204](https://arxiv.org/abs/2006.10204) | [PDF](https://arxiv.org/pdf/2006.10204)
* **Dados-chave:** 33 landmarks; treino com 60k imagens gerais + 25k fitness; baseline humano `PCK@0.2 = 97,2` (AR); Full (`6,9 MFlop`, `3,5M` params) e Lite (`2,7 MFlop`, `1,3M` params); **25–75× mais rápido** em CPU mobile que OpenPose em CPU desktop de 20 núcleos.
* **Uso / ressalva:** Baseline CPU; estritamente *single-person* e não projetado para acurácia clínica/anatômica (sem C7/ASIS). **Acesso:** Open Access.

#### 2. Ferraris et al. (2025) — MediaPipe Pose em postura estática

* **Título:** *A Deep Dive Into MediaPipe Pose for Postural Assessment: A Comparative Investigation*
* **Autores:** Claudia Ferraris, Gianluca Amprimo, Serena Cerfoglio, Luca Vismara, Veronica Cimolin
* **Veículo:** *IEEE Access*, 2025, vol. 13, pp. 211055–211074
* **Links:** DOI `10.1109/ACCESS.2025.3643126` | [ResearchGate](https://www.researchgate.net/publication/398607117_A_Deep_Dive_into_MediaPipe_Pose_for_Postural_Assessment_A_Comparative_Investigation)
* **Dados-chave:** *n* = 24 saudáveis, postura estática frontal 40 s (25 s centrais), confiança mínima `0,7`, vs **Vicon** (6 câm., 100 Hz, `<0,3 mm` RMS) e **Azure Kinect**. Aumento de complexidade degradou a saída **3D** (*3D-uplifting*), enquanto modelos **2D** tiveram excelente desempenho frontal.
* **Uso / ressalva:** Fundamenta priorizar 2D, descartar extremos da janela e gate `0,70`. Tabelas numéricas completas não acessadas nesta sessão. **Acesso:** Open Access (CC BY 4.0).

#### 3. Yue, Gu & Yu (2026) — BlazePose Heavy no ângulo de joelho

* **Título:** *Validation of Single-Camera MediaPipe BlazePose for Knee Joint Angle...* *(truncado no snippet)*
* **Autores:** Xiaotian Yue, YiXuan Gu, Bo Yu
* **Veículo:** *JMIR Rehabilitation and Assistive Technologies*, 2026 Nov 3; 13:e102399
* **Links:** DOI `10.2196/102399` | [PMC13730411](https://pmc.ncbi.nlm.nih.gov/articles/PMC13730411/) | [JMIR Rehab](https://rehab.jmir.org/2026/1/e102399)
* **Dados-chave:** *n* = 15 saudáveis, smartphone lateral vs goniômetro estático (`30°–120°`) e Kinovea dinâmico. Estático: `ICC(2,1) = 0,874`, `RMSE = 15,49°`, viés `+10,18°` (60°), `−4,64°` (90°), `−10,60°` (120°). Dinâmico com gate ≥ `0,3`: cobertura `84,3%` (177/210); agachamento `ICC = 0,773`, sentar-levantar `0,632`, unipodal `0,136`. **Sem gate no agachamento:** `ICC` caiu para **`0,428`**, `RMSE = 25,43°`.
* **Uso / ressalva:** Prova numérica da necessidade do *quality gate*. LoA amplos em flexões altas (`±30° a ±39°`). **Acesso:** Open Access.

#### 4. Shrestha et al. (2026) — MediaPipe Pose + Hands em membro superior vs Vicon

* **Título:** *Concurrent Validity and Agreement of Viewpoint-Dependent Markerless Motion Tracking in Upper-Limb Assessment: A Validation Against Optoelectronic Motion Capture*
* **Autores:** Suman Shrestha, Yuichiro Honda, Haruki Toda, Takaaki Chin, Mitsuru Irie
* **Veículo:** *Sensors (Basel)*, 2026 Oct 1; 26(19):6248
* **Links:** DOI `10.3390/s26196248` | [PMC13667498](https://pmc.ncbi.nlm.nih.gov/articles/PMC13667498/)
* **Dados-chave:** *n* = 10 homens saudáveis vs **Vicon 8 câm. (100 Hz)**; MediaPipe Pose (v0.8.10, Complexity 2), `smooth_landmarks = False`, Butterworth 4ª ordem fase-zero `3 Hz` + *virtual frontalization*. **Abdução de ombro 2D:** C1 `ICC = 0,82`, `RMSE = 11,12°`, viés `+6,75°`; C2 `ICC = 0,63`, `RMSE = 9,00°`; C3 `ICC = 0,77`, `RMSE = 11,23°`. **Rotação axial de ombro:** `RMSE = 17,68°–22,52°`. **Flexão de cotovelo 3D:** `ICC = 0,18–0,31`, `RMSE = 23,75°–30,92°`. **Pronação:** `RMSE = 30,11°–45,69°`.
* **Uso / ressalva:** Justifica bloquear rotações axiais em 2D monocular e usar *virtual frontalization* + `smooth_landmarks = False`. **Acesso:** Open Access.

#### 5. Balci et al. (2026) — MediaPipe 2D/3D vs YOLOv8n/x-p6 vs OptiTrack

* **Título:** *Reliability assessment of markerless technologies in biomechanical motion analysis: a performance comparison*
* **Autores:** Ibrahim Cem Balci, Irem Sayin, Serkan Salturk, Rana Gursoy, Umut Ozsoy, Husnu Caglar Dogru, Gokhan Akca, Ali Eraslan, Onurcan Sahin, Ali Anil Demircali, Huseyin Uvet
* **Veículo:** *Frontiers in Sports and Active Living*, 2026 Jan; 7:1712332
* **Links:** DOI `10.3389/fspor.2025.1712332` | [Frontiers](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2025.1712332/full)
* **Dados-chave:** SSED (*n* = 1 mulher saudável, 5 reps) vs **OptiTrack 16 câm. (240 Hz)**. ICC médio global: **MediaPipe 2D = `0,848`** > **YOLOv8x-p6 = `0,740`** > **MediaPipe 3D = `0,658`** > **YOLOv8n = `0,613`**. Em abdução de ombro/quadril: MP 2D `ICC = 0,98` / `0,94` (viés `+3,82°` / `+2,13°`). Em flexão de quadril/joelho: YOLOv8n colapsou (`ICC = −0,03`, viés `+50,39°` / `+64,05°`).
* **Uso / ressalva:** Forte argumento para manter **MediaPipe 2D** como baseline. Atenção: *n* = 1 e LoAs largos mesmo com ICC alto. **Acesso:** Open Access.

#### 6. Hii et al. (2023) — Benchmark CPU do MediaPipe Heavy em marcha

* **Título:** *Automated Gait Analysis Based on a Marker-Free Pose Estimation Model*
* **Autores:** Chang Soon Tony Hii, Kok Beng Gan, Nasharuddin Zainal, Norlinah Mohamed Ibrahim, Shahrul Azmin, Siti Hajar Mat Desa, Bart van de Warrenburg, Huay Woon You
* **Veículo:** *Sensors (Basel)*, 2023 Jul 18; 23(14):6489
* **Links:** DOI `10.3390/s23146489` | [MDPI](https://www.mdpi.com/1424-8220/23/14/6489)
* **Dados-chave:** *n* = 31 saudáveis (dataset GPJATK, 25 fps) vs **Vicon MX-T40 (100 Hz)**. BlazePose GHUM Heavy rodou a **`~9 FPS` em CPU Intel Core i7-12700H** (Python, sem GPU). Eventos de marcha: 95,24%–99,02% de acerto (MAE `20–30 ms`); Stance `ICC = 0,893–0,956`. Documentou troca esquerda/direita (L/R swap) sob oclusão sagital.
* **Uso / ressalva:** Referência realista de FPS em CPU para o PosturaLab e alerta para *sanity check* de lateralidade. **Acesso:** Open Access.

#### 7. Menychtas et al. (2023) — MediaPipe vs OpenPose vs Kinovea vs Vicon

* **Título:** *Gait analysis comparison between manual marking, 2D pose estimation algorithms, and 3D marker-based system*
* **Autores:** Dimitrios Menychtas et al. (12 autores)
* **Veículo:** *Frontiers in Rehabilitation Sciences*, 2023 Sep 6; 4:1238134
* **Links:** DOI `10.3389/fresc.2023.1238134` | [PMC10511642](https://pmc.ncbi.nlm.nih.gov/articles/PMC10511642/) | PMID `37744429`
* **Dados-chave:** Kinovea vs Vicon: IC 95% no quadril `13,38°` e offset estacionário no joelho `~20°`. MediaPipe teve falha grave no tornozelo e inversões esquerda/direita em vista lateral.
* **Uso / ressalva:** Fundamenta a revisão manual auditável assistida por IA (`PL-22`). **Acesso:** Open Access.

#### 8. Maji et al. (2022) — YOLO-Pose (fundacional)

* **Título:** *YOLO-Pose: Enhancing YOLO for Multi Person Pose Estimation Using Object Keypoint Similarity Loss*
* **Autores:** Debapriya Maji, Soyeb Nagori, Manu Mathew, Deepak Poddar
* **Veículo:** *2022 IEEE/CVF CVPR Workshops (CVPRW)*, pp. 2636–2645
* **Links:** [arXiv:2204.06806](https://arxiv.org/abs/2204.06806) | [PDF CVF](https://openaccess.thecvf.com/content/CVPR2022W/ECV/papers/Maji_YOLO-Pose_Enhancing_YOLO_for_Multi_Person_Pose_Estimation_Using_Object_CVPRW_2022_paper.pdf)
* **Dados-chave:** Arquitetura *single-stage* com loss OKS; `90,2% AP50` (COCO val) e `90,3% AP50` (COCO test-dev); 17 pontos COCO e detecção multipessoa nativa.
* **Uso / ressalva:** Base do adaptador opcional `PL-21`; Ultralytics YOLOv8/v11-Pose exigem ADR de licença (AGPL-3.0). **Acesso:** Open Access.

#### 9. Xu et al. (2026) — YOLOv11 + lifter temporal + Fuzzy RULA

* **Título:** *Automated Ergonomic Risk Assessment of Wheelchair Users During Cabinet Interaction Using Vision-Based 3D Pose Estimation*
* **Autores:** Yilin Xu, Ziqian Yang, Tao Sun, Jiachuan Ning
* **Veículo:** *Sensors (Basel)*, 2026 May 5; 26(9):2893
* **Links:** DOI `10.3390/s26092893` | [PMC13165626](https://pmc.ncbi.nlm.nih.gov/articles/PMC13165626/)
* **Dados-chave:** *n* = 30 (10.000 frames anotados), YOLOv11 (*fine-tuned*) + MHFormer vs Kinect v2 (anotação manual CVAT). **RMSE médio geral:** Kinect v2 **`18,6°`** vs YOLOv11+MHFormer **`7,5°`** (pescoço `6,8°`, tronco `8,2°`). Classificação Fuzzy RULA: acurácia `84%`, `κ = 0,66`.
* **Uso / ressalva:** Inspira funções fuzzy suaves para alertas ergonômicos futuros (evita saltos discretos em limiares); sem referência Vicon. **Acesso:** Open Access.

#### 10. Cossin & Laforest (2026) — MediaPipe vs YOLOv8-Pose vs ViTPose

* **Título:** *Evaluating MediaPipe, YOLOv8, and VitPose for dynamic circus motion analysis*
* **Autores:** Marion Cossin, Alexandre Laforest
* **Veículo:** *Multimedia Tools and Applications*, 2026; 85:52
* **Links:** DOI `10.1007/s11042-026-21316-4` | [ResearchGate](https://www.researchgate.net/publication/400238028_Evaluating_MediaPipe_YOLOv8_and_VitPose_for_dynamic_circus_motion_analysis)
* **Dados-chave:** Inferência média: MediaPipe `0,02180 s` (**\~45 FPS**), ViTPose `0,02200 s` (**\~45 FPS**), YOLOv8-Pose `0,03210 s` (**\~31 FPS**). Todos falharam em posições invertidas.
* **Uso / ressalva:** Benchmark de velocidade favorável ao MediaPipe. Domínio acrobático extremo. **Acesso:** Resumo/PDF via ResearchGate.

#### 11. Washabaugh et al. (2022) — OpenPose vs MoveNet vs DeepLabCut

* **Título:** *Comparing the accuracy of open-source pose estimation methods for measuring gait kinematics*
* **Autores:** Edward P. Washabaugh, Thanikai Adhithiyan Shanmugam, Rajiv Ranganathan, Chandramouli Krishnan
* **Veículo:** *Gait & Posture*, 2022 Sep; 97:188–195
* **Links:** DOI `10.1016/j.gaitpost.2022.08.008` | [PubMed 35988434](https://pubmed.ncbi.nlm.nih.gov/35988434/)
* **Dados-chave:** *n* = 32 saudáveis (marcha sagital vs MoCap óptico). Erro angular absoluto: **quadril** OpenPose **`3,7° ± 1,3°`**, MoveNet Thunder **`4,6° ± 1,8°`**; **joelho** OpenPose **`5,1° ± 2,5°`**.
* **Uso / ressalva:** Teto realista (`~3,7°–5,1°`) para modelos 2D open-source sem oclusão severa. **Acesso:** Abstract aberto (PubMed).

#### 12. Jiang et al. (2023) — RTMPose (alternativa sem AGPL)

* **Título:** *RTMPose: Real-Time Multi-Person Pose Estimation based on MMPose*
* **Autores:** Tao Jiang et al.
* **Links:** [arXiv:2303.07399](https://arxiv.org/abs/2303.07399)
* **Dados-chave:** `RTMPose-s`: `72,2% AP` no COCO e `70+ FPS` em Snapdragon 865.
* **Uso / ressalva:** Candidato para `PL-21` caso a licença AGPL-3.0 da Ultralytics impeça adoção do YOLO-Pose. **Acesso:** Open Access.

#### 13. Shenoy et al. (2026) — Revisão abrangente (2012–2025) de *markerless* em membro superior

* **Título:** *Advancements in markerless motion capture systems for upper limb functional assessment in stroke rehabilitation: A comprehensive review*
* **Autores:** Padmavathi Shenoy, S. Meenatchi Sundaram, Senthil Kumaran D, Manikandan Natarajan, Sucheta Kolekar
* **Veículo:** *Digital Health* (SAGE), 2026 Aug 3; 12:20552076251412636
* **Links:** DOI `10.1177/20552076251412636` | [PMC13434098](https://pmc.ncbi.nlm.nih.gov/articles/PMC13434098/)
* **Dados-chave (síntese):** MediaPipe (`RMSE 5°–10°`, `ICC 0,85–0,92`, `>30 fps`); OpenPose multi-câm. (`MAE 20–30 mm`); Kinect v2/Azure (`6°–16°`); Theia3D (`RMSD <6°`); DRome/MoveNet com calibração pós-keypoint reduziu RMSE de `12°–15°` para `3,70°–7,29°`.
* **Uso / ressalva:** Panorama comparativo útil para README/documentação científica. **Acesso:** Open Access.

---

### 5.2 Revisões fundamentais de *markerless motion capture* e limites estruturais

#### 14. Wade et al. (2022) — Escopo e limitações em biomecânica clínica

* **Título:** *Applications and limitations of current markerless motion capture methods for clinical gait biomechanics*
* **Autores:** Logan Wade, Laurie Needham, Polly McGuigan, James Bilzon
* **Veículo:** *PeerJ*, 2022 Feb 25; 10:e12995
* **Links:** DOI `10.7717/peerj.12995` | [PMC8884063](https://pmc.ncbi.nlm.nih.gov/articles/PMC8884063/)
* **Dados-chave:** Medidas temporoespaciais são geralmente equivalentes a marcadores, porém centros e ângulos articulares ainda carecem de acurácia clínica direta; algoritmos open-source **não foram projetados para biomecânica**. **Acesso:** Open Access.

#### 15. Needham et al. (2021) — Erro sistemático em centros articulares 3D

* **Título:** *The accuracy of several pose estimation methods for 3D joint centre localisation*
* **Autores:** Laurie Needham, Murray Evans, Darren P. Cosker, Logan Wade, Polly M. McGuigan, James L. Bilzon, Steffi L. Colyer
* **Veículo:** *Scientific Reports*, 2021 Oct 19; 11(1):20673
* **Links:** DOI `10.1038/s41598-021-00212-x` | [PMC8526586](https://pmc.ncbi.nlm.nih.gov/articles/PMC8526586/) | PMID `34667207`
* **Dados-chave:** OpenPose, AlphaPose e DeepLabCut vs marcadores (200 Hz). **Quadril e joelho:** viés sistemático **`~30–50 mm`** em todos os métodos (atribuído a rotulagem humana nos datasets). **Tornozelo:** `1–15 mm ± 10 mm`. Modelos supervisionados no máximo igualam a qualidade do rótulo de treino. **Acesso:** Open Access.

#### 16. Uhlrich et al. (2023) — OpenCap (teto otimista multi-câmera)

* **Título:** *OpenCap: Human movement dynamics from smartphone videos*
* **Autores:** Scott D. Uhlrich, Antoine Falisse, Łukasz Kidziński, Julie Muccini, Michael Ko, Akshay S. Chaudhari, Jennifer L. Hicks, Scott L. Delp
* **Veículo:** *PLoS Computational Biology*, 2023 Oct 19; 19(10):e1011462
* **Links:** DOI `10.1371/journal.pcbi.1011462` | [PMC10586693](https://pmc.ncbi.nlm.nih.gov/articles/PMC10586693/)
* **Dados-chave:** *n* = 10 saudáveis, **2 iPhones** + tabuleiro de calibração + LSTM + cinemática inversa OpenSim. Mesmo com todo esse pipeline: **MAE angular médio = `4,5°`** (faixa `1,7°–10,3°`), GRF `6,2% BW`, momentos `1,2% BW·H`. Define o teto realista que um sistema monocular 2D simples não deve prometer superar. **Acesso:** Open Access.

#### 17. Nakano et al. (2020) — OpenPose 3D com 5 câmeras

* **Título:** *Evaluation of 3D Markerless Motion Capture Accuracy Using OpenPose With Multiple Video Cameras*
* **Autores:** Nobuyasu Nakano, Tetsuro Sakura, Kazuhiro Ueda, Leon Omura, Arata Kimura, Yoichi Iino, Senshi Fukashiro, Shinsuke Yoshioka
* **Veículo:** *Frontiers in Sports and Active Living*, 2020 May 27; 2:50
* **Links:** DOI `10.3389/fspor.2020.00050` | [PMC7739760](https://pmc.ncbi.nlm.nih.gov/articles/PMC7739760/)
* **Dados-chave:** *n* = 2 homens saudáveis, 5 câmeras vs 16 câm. Motion Analysis (200 Hz). `~47%` dos ensaios `<20 mm`, `80% <30 mm`, mas **`10% >40 mm`** — exigindo detecção explícita de falhas de rastreamento (*outliers*). **Acesso:** Open Access.

#### 18. Wade et al. (2023) — 2D frontal e sagital: oclusão e RoM reduzido

* **Título:** *Examination of 2D frontal and sagittal markerless motion capture: Implications for markerless applications*
* **Autores:** Logan Wade, Laurie Needham, Murray Evans, Polly McGuigan, Steffi Colyer, Darren Cosker, James Bilzon
* **Veículo:** *PLoS ONE*, 2023 Nov 9; 18(11):e0293917
* **Links:** DOI `10.1371/journal.pone.0293917` | [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0293917)
* **Dados-chave:** *n* = 15 saudáveis, 130 ensaios de marcha. No plano sagital, **LoA do lado ocluído foi 2× maior** que o lado da câmera. No plano frontal, LoA representou **35–46% do RoM** de quadril/joelho (RoM quadril `8±3°`, joelho `12±5°`, tornozelo `31±15°`). Normalizar por altura tronco-quadril não corrige paralaxe bilateral. **Acesso:** Open Access.

---

### 5.3 Filtragem temporal e processamento de sinais (Seção 4.5)

#### 19. Casiez, Roussel & Vogel (2012) — 1€ Filter

* **Título:** *1€ Filter: A Simple Speed-Based Low-Pass Filter for Noisy Input in Interactive Systems*
* **Autores:** Géry Casiez, Nicolas Roussel, Daniel Vogel
* **Veículo:** *ACM CHI '12*, pp. 2527–2530
* **Links:** DOI `10.1145/2207676.2208639` | [PDF do autor](https://gery.casiez.net/publications/CHI2012-casiez.pdf)
* **Dados-chave:** Filtro passa-baixa de 1ª ordem com corte adaptativo $f_c = f_{c,\min} + \beta |\dot{\hat{x}}|$, $\tau = 1/(2\pi f_c)$, $\alpha = 1/(1 + \tau/T_e)$. A 60 Hz com ruído SNR 50 dB: **`f_cmin = 1 Hz`, `β = 0,007`, `dcutoff = 1 Hz`** → **SEM = `0,004 mm`** (vs `0,013` dupla exp., `0,015` média móvel/Kalman, `0,016` exp. simples). Exige *unwrap* em ângulos circulares; não remove troca L/R. **Acesso:** Open Access.

#### 20. Yu et al. (1999) — Frequência de corte ótima do filtro Butterworth

* **Título:** *Estimate of the Optimum Cutoff Frequency for the Butterworth Low-Pass Digital Filter*
* **Autores:** Bing Yu, David Gabriel, Larry Noble, Kai-Nan An
* **Veículo:** *Journal of Applied Biomechanics*, 1999; 15(3):318–329
* **Links:** DOI `10.1123/jab.15.3.318` | [Human Kinetics](https://journals.humankinetics.com/view/journals/jab/15/3/article-p318.xml)
* **Dados-chave:** Estimativa de corte ótimo baseada em FPS e nível de ruído obteve **`R² = 0,96`** com o ótimo verdadeiro (minimização do erro na aceleração); a análise residual clássica não se correlacionou e subestimou o corte em altas taxas de amostragem. **Acesso:** Abstract aberto.

#### 21. Winter (2009) — Referência clássica de biomecânica e processamento de sinais

* **Título:** *Biomechanics and Motor Control of Human Movement* (4th Edition)
* **Autores:** David A. Winter
* **Veículo:** John Wiley & Sons, 2009; ISBN `978-0-470-39818-0`
* **Links:** [Referência ResearchGate](https://www.researchgate.net/profile/Sema-Athamnah/post/Is_there_any_manual_available_teaching_Matlab_for_Applied_Biomechanics_tests/attachment/60dde7926160740001e71d2c/AS%3A1040791648608256%401625155474183/download/BIOMECHANICS_AND_MOTOR_CONTROL_OF_HUMAN.pdf)
* **Dados-chave:** Capítulo 2 (*Signal Processing*) formaliza filtragem digital Butterworth passa-baixa de fase-zero (*offline*) — padrão para comparação contra filtros causais de tempo real (1€ Filter). **Acesso:** Livro comercial.

---

### 5.4 Fotogrametria, definições anatômicas e erro de palpação

#### 22. Ferreira et al. (2010) — PAS/SAPO (validação e confiabilidade)

* **Título:** *Postural Assessment Software (PAS/SAPO): Validation and Reliabiliy* *(grafia original)*
* **Autores:** Elizabeth Alves G. Ferreira, Marcos Duarte, Edison Puig Maldonado, Thomaz Nogueira Burke, Amelia Pasqual Marques
* **Veículo:** *Clinics (Sao Paulo)*, 2010 Jul; 65(7):675–681
* **Links:** DOI `10.1590/S1807-59322010000700005` | [PMC2910855](https://pmc.ncbi.nlm.nih.gov/articles/PMC2910855/) | [SciELO](https://www.scielo.br/j/clin/a/pyLZn49HyjSXmJBtBrHqSYF/?lang=en) | PMID `20668624`
* **Dados-chave:** 22 adultos, 88 fotos, 32 marcadores, 5 avaliadores × 2 sessões, margem `~0,5 m`. Alvo rígido (90°/45 cm): **`0,11° ± 0,32°`** e **`1,8 ± 0,9 mm`**. Inter-avaliador `ICC(2,1)`: 41% excelente, 35% muito boa, 10% aceitável, 14% `<0,70` (**todas as 4 não aceitáveis dependiam do fio de prumo externo**). **Acesso:** Open Access.

#### 23. Furlanetto et al. (2012) — DIPA (validação frontal da coluna)

* **Título:** *Validating a postural evaluation method developed using a Digital Image-based Postural Assessment (DIPA) software*
* **Autores:** Tássia Silveira Furlanetto, Cláudia Tarragô Candotti, Tatiane Comerlato, Jefferson Fagundes Loss
* **Veículo:** *Computer Methods and Programs in Biomedicine*, 2012 Oct; 108(1):203–212
* **Links:** DOI `10.1016/j.cmpb.2012.03.012` | [PubMed 22522063](https://pubmed.ncbi.nlm.nih.gov/22522063/)
* **Dados-chave:** Protocolo brasileiro alternativo ao SAPO para avaliação postural frontal da coluna (câmera nivelada e distância padronizada, dependente de palpação manual). **Acesso:** Abstract aberto.

#### 24. Furlanetto et al. (2016) — Revisão sistemática de fotogrametria da coluna

* **Título:** *Photogrammetry as a tool for the postural evaluation of the spine: A systematic review*
* **Autores:** Tássia Silveira Furlanetto, Juliana Adami Sedrez, Cláudia Tarragô Candotti, Jefferson Fagundes Loss
* **Veículo:** *World Journal of Orthopaedics*, 2016 Feb 18; 7(2):136–148
* **Links:** DOI `10.5312/wjo.v7.i2.136` | [PMC4757659](https://pmc.ncbi.nlm.nih.gov/articles/PMC4757659/) | PMID `26925386`
* **Dados-chave:** 35 estudos incluídos (Downs & Black `≥ 6`); evidencia heterogeneidade metodológica e exige padronizar fórmulas e convenções em catálogo versionado (`PL-02`). **Acesso:** Open Access.

#### 25. Mylonas et al. (2022) — Revisão sistemática de FHP / CVA

* **Título:** *Reliability and Validity of Non-radiographic Methods of Forward Head Posture Measurement: A Systematic Review*
* **Autores:** Konstantinos Mylonas, Maria Tsekoura, Evdokia Billis, Panagiotis Aggelopoulos, Elias Tsepis, Konstantinos Fousekis
* **Veículo:** *Cureus*, 2022 Aug 5; 14(8):e27696
* **Links:** DOI `10.7759/cureus.27696` | [PMC9354067](https://pmc.ncbi.nlm.nih.gov/articles/PMC9354067/) | PMID `35935117`
* **Dados-chave:** 11 métodos não radiográficos: confiabilidade moderada–excelente (`Strong` para fotogrametria clássica), porém **validade não conclusiva**. **Acesso:** Open Access.

#### 26. Ruivo, Pezarat-Correia & Carita (2014) — Independência entre CVA e ângulo de ombro

* **Título:** *Cervical and shoulder postural assessment of adolescents between 15 and 17 years old and association with upper quadrant pain*
* **Autores:** Rodrigo M. Ruivo, Pedro Pezarat-Correia, Ana I. Carita
* **Veículo:** *Brazilian Journal of Physical Therapy*, 2014 Jul–Aug; 18(4):364–371
* **Links:** DOI `10.1590/bjpt-rbf.2014.0027` | [PMC4183261](https://pmc.ncbi.nlm.nih.gov/articles/PMC4183261/) | PMID `25054381`
* **Dados-chave:** *n* = 275 adolescentes (câmera a `3 m`, altura `130 cm`). **Correlação CVA vs ângulo de ombro (SA): `r = 0,057` (`p = 0,293`)**. CVA: intra `ICC(2,1) = 0,66` (`SEM 3,54°`, `MDC 9,81°`), inter `ICC(3,1) = 0,87` (`SEM 1,85°`, `MDC 5,13°`). **Acesso:** Open Access.

#### 27. Kawasaki et al. (2022) — CVA fotográfico vs radiografia cervical

* **Título:** *Correlation between the Photographic Cranial Angles and Radiographic Cervical Spine Alignment*
* **Autores:** Tomoko Kawasaki et al. (9 autores)
* **Veículo:** *IJERPH*, 2022 May 22; 19(10):6278
* **Links:** DOI `10.3390/ijerph19106278` | [PMC9141407](https://pmc.ncbi.nlm.nih.gov/articles/PMC9141407/) | PMID `35627816`
* **Dados-chave:** *n* = 26 saudáveis, câmera a `300 cm`. CVA vs C2–C7 SVA: `ρ = −0,51`; regressão multivariada **`R² = 0,534`** (mesmo com C7 palpado). **Acesso:** Open Access.

#### 28. Oakley et al. (2024) — CVA em pé vs radiografia (75 cm)

* **Título:** *Two Methods of Forward Head Posture Assessment: Radiography vs. Posture and Their Clinical Comparison*
* **Autores:** Paul A. Oakley, Ibrahim M. Moustafa, Jason W. Haas, Joseph W. Betz, Deed E. Harrison
* **Veículo:** *Journal of Clinical Medicine*, 2024 Apr 8; 13(7):2149
* **Links:** DOI `10.3390/jcm13072149` | [PMC11012400](https://pmc.ncbi.nlm.nih.gov/articles/PMC11012400/) | PMID `38610914`
* **Dados-chave:** *n* = 120 adultos com dor miofascial crônica, câmera a `75 cm`. CVA vs C2–C7 SVA: `r = −0,549`, **`R² = 0,301`** (\~70% de variância inexplicada). **Acesso:** Open Access.

#### 29. Gwynne & Curran (2014) — Validade 2D vs 3D do FPPA no joelho

* **Título:** *QUANTIFYING FRONTAL PLANE KNEE MOTION DURING SINGLE LIMB SQUATS: RELIABILITY AND VALIDITY OF 2‐DIMENSIONAL MEASURES*
* **Autores:** Craig R. Gwynne, Sarah A. Curran
* **Veículo:** *IJSPT*, 2014 Dec; 9(7):898–906
* **Links:** [PMC4275194](https://pmc.ncbi.nlm.nih.gov/articles/PMC4275194/) | PMID `25540705`
* **Dados-chave:** *n* = 18 saudáveis, câmera a `3 m` vs Vicon 3D. Correlação 2D vs 3D: estático **`r = 0,64`**, agachamento unipodal **`r = 0,78`**, LoA `±5°`. Intra-sessão `ICC(3,1) = 0,86` (`SEM 2,10°`); entre sessões `0,74` (resumo/Tab. 3) / `0,78` (texto). **Acesso:** Open Access.

#### 30. Skouras et al. (2022) — Ângulo Q clínico vs FPPA 2D

* **Título:** *Clinical Significance of the Static and Dynamic Q-angle*
* **Autores:** Apostolos Z. Skouras et al. (7 autores)
* **Veículo:** *Cureus*, 2022 May 11; 14(5):e24911
* **Links:** DOI `10.7759/cureus.24911` | [PMC9186474](https://pmc.ncbi.nlm.nih.gov/articles/PMC9186474/) | PMID `35698708`
* **Dados-chave:** Sobreposição enorme entre assintomáticos (`1°–23°`) e sintomáticos (`2,5°–30°`); **FPPA 2D captura apenas 1 dos 3 componentes** do ângulo Q dinâmico. **Acesso:** Open Access.

#### 31. Barra-López (2024) — Mito da postura padrão vs linha gravitacional real

* **Título:** *THE STANDARD POSTURE IS A MYTH: A SCOPING REVIEW*
* **Autores:** Martin E. Barra-López
* **Veículo:** *Journal of Rehabilitation Medicine*, 2024 Oct 15; 56:41899
* **Links:** DOI `10.2340/jrm.v56.41899` | [PMC11492508](https://pmc.ncbi.nlm.nih.gov/articles/PMC11492508/) | PMID `39404455`
* **Dados-chave:** Gangnet (2003): eixo meato–bicoxofemoral `30 mm` anterior à gravidade; Hasegawa (2017): quadril `14 mm` ant., joelho `24 mm` post., tornozelo `48 mm` post. à gravidade. **Acesso:** Open Access.

#### 32. Severijns et al. (2021) — Erro humano de palpação espinhal (EOS 3D)

* **Título:** *Spinal Palpation Error and Its Impact on Skin Marker-Based Spinal Alignment Measurement in Adult Spinal Deformity*
* **Autores:** Pieter Severijns et al.
* **Veículo:** *Frontiers in Bioengineering and Biotechnology*, 2021 Jun 22; 9:687323
* **Links:** DOI `10.3389/fbioe.2021.687323` | [PMC8281975](https://pmc.ncbi.nlm.nih.gov/articles/PMC8281975/)
* **Dados-chave:** EOS 3D em *n* = 16 ASD + *n* = 10 controles (T11–L4). **Erro de nível vertebral ≥1:** **`37%` (ASD)** e **`32%` (controles)**. Erro 3D médio `6,8 mm` vs `2,5 mm` (`p = 0,002`), correlação forte com IMC (`r_s = 0,78`). *(Complemento citado para C7: Robinson et al. 2009, DOI `10.1016/j.math.2008.06.002`, `κ = 0,18` vs raio-X).* **Acesso:** Open Access.

---

### 5.5 Calibração de câmera, perspectiva e projeção 2D vs 3D

#### 33. Zhang (2000) — Calibração planar de câmera por tabuleiro de xadrez

* **Título:** *A Flexible New Technique for Camera Calibration*
* **Autores:** Zhengyou Zhang
* **Veículo:** *IEEE TPAMI*, 2000 Nov; 22(11):1330–1334
* **Links:** DOI `10.1109/34.888718` | [MSR-TR-98-71 (PDF aberto)](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr98-71.pdf)
* **Dados-chave:** Mínimo 2 orientações não-paralelas de padrão planar para estimar intrínsecos (`A`), extrínsecos (`R, t`) e distorção radial (`k1, k2`); base direta de `cv2.calibrateCamera` no OpenCV. **Acesso:** PDF técnico aberto (Microsoft Research).

#### 34. Brewin & Kerwin (2003) — Escala simples vs 2D-DLT

* **Título:** *Accuracy of Scaling and DLT Reconstruction Techniques for Planar Motion Analyses*
* **Autores:** Mark A. Brewin, David G. Kerwin
* **Veículo:** *Journal of Applied Biomechanics*, 2003 Feb; 19(1):79–88
* **Links:** DOI `10.1123/jab.19.1.79` | [Human Kinetics](https://journals.humankinetics.com/view/journals/jab/19/1/article-p79.xml)
* **Dados-chave:** **2D-DLT** supera consistentemente técnicas de escala simples em todo o campo de visão e em diferentes ângulos de inclinação (*tilt*) da câmera. **Acesso:** Abstract aberto.

#### 35. Puig-Diví et al. (2019) — Perspectiva de 90° a 45° em 2D

* **Título:** *Validity and reliability of the Kinovea program in obtaining angles and distances using coordinates in 4 perspectives*
* **Autores:** Albert Puig-Diví et al. (6 autores)
* **Veículo:** *PLoS One*, 2019 Jun 5; 14(6):e0216448
* **Links:** DOI `10.1371/journal.pone.0216448` | [PMC6550386](https://pmc.ncbi.nlm.nih.gov/articles/PMC6550386/) | PMID `31166989`
* **Dados-chave:** Alvo rígido plano a `5 m`: **TEE em X triplica** de `1,042` (`90°`) para `3,043` (`45°`), mesmo usando grade homográfica planar. **Acesso:** Open Access.

#### 36. Ino et al. (2023) — Correção de distorção de lente e lado oposto

* **Título:** *Validity of AI-Based Gait Analysis for Simultaneous Measurement of Bilateral Lower Limb Kinematics Using a Single Video Camera*
* **Autores:** Takumi Ino et al. (7 autores)
* **Veículo:** *Sensors (Basel)*, 2023 Dec 13; 23(24):9799
* **Links:** DOI `10.3390/s23249799` | [PMC10747245](https://pmc.ncbi.nlm.nih.gov/articles/PMC10747245/) | PMID `38139644`
* **Dados-chave:** *n* = 21 saudáveis, OpenPose v1.7.0 + correção de lente vs Vicon 3D. **MAE (próximo / oposto):** tornozelo `3,1° / 4,1°`, joelho `2,3° / 3,1°`, quadril `2,5° / 3,5°` (\~**1° de penalidade** no lado distante). **Acesso:** Open Access.

#### 37. Wegner et al. (2026) — Viés absoluto em pose 2D monocular

* **Links:** DOI `10.3389/fbioe.2026.1869878` | [PMC13454463](https://pmc.ncbi.nlm.nih.gov/articles/PMC13454463/) (*Front Bioeng Biotechnol*, 14:1869878; *n* = 30 osteoartrite de joelho). Confirma viés sistemático absoluto, apoiando uso relativo/triagem. **Acesso:** Open Access.

---

### 5.6 Antropometria segmentar e mecânica cervical (N·m)

#### 38. Nevins, Zheng & Vasavada (2014) — Variação interindividual e demanda gravitacional

* **Título:** *Inter-individual variation in vertebral kinematics affects predictions of neck musculoskeletal models*
* **Autores:** Derek D. Nevins, Liying Zheng, Anita N. Vasavada
* **Veículo:** *Journal of Biomechanics*, 2014; 47(13):3288–3294
* **Links:** DOI `10.1016/j.jbiomech.2014.08.017` | [PMC4203672](https://pmc.ncbi.nlm.nih.gov/articles/PMC4203672/)
* **Dados-chave:** *n* = 24 saudáveis (radiografias em 5 posturas, modelo SIMM). Formulação $M_g = (\text{Mass}_{\text{head}} \cdot g) \cdot r_g$ (massa fixa `4,5 kg`, CoM em `17%` trágus–vértex). **COV da demanda gravitacional ($M_g/M_m$) = `80–90%`** (vs `8–15%` força extensora), majoritariamente devido ao **braço de alavanca $r_g$**. **Acesso:** Open Access (`PMC4203672`).

#### 39. Vasavada et al. (2015) — Demanda gravitacional cervical em uso de *tablet*

* **Título:** *Gravitational demand on the neck musculature during tablet computer use*
* **Autores:** Anita N. Vasavada, Derek D. Nevins, Steven M. Monda, Ellis Hughes, David C. Lin
* **Veículo:** *Ergonomics*, 2015; 58(6):990–1004
* **Links:** DOI `10.1080/00140139.2015.1005166` | [PubMed 25643042](https://pubmed.ncbi.nlm.nih.gov/25643042/)
* **Dados-chave:** Demanda gravitacional em `C6–C7` foi **`3–5×`** maior que o neutro em uso de *tablet*; ângulos externos explicaram apenas **`0,48 < R² < 0,64`** (`p < 0,001`). **Acesso:** Abstract aberto.

#### 40. Harms-Ringdahl et al. (1986) — Momentos de carga em C7–T1 e tecidos passivos

* **Título:** *Load moments and myoelectric activity when the cervical spine is held in full flexion and extension*
* **Autores:** K. Harms-Ringdahl, J. Ekholm, K. Schüldt, G. Németh, U. P. Arborelius
* **Veículo:** *Ergonomics*, 1986 Dec; 29(12):1539–1552
* **Links:** DOI `10.1080/00140138608967267` | [PubMed 3816747](https://pubmed.ncbi.nlm.nih.gov/3816747/)
* **Dados-chave:** Referência clássica do eixo distal `C7–T1` e do papel de **estruturas passivas (ligamentos/cápsulas)** no equilíbrio do momento flexor em amplitude extrema. **Acesso:** Metadados PubMed.

#### 41. de Leva (1996), Dumas et al. (2007 + Corrigendum), Plagenhoef et al. (1983), Clauser et al. (1969), Dempster (1955)

* **de Leva (1996):** *J Biomech* 29(9):1223–1230, DOI `10.1016/0021-9290(95)00178-6`, [PubMed 8872282](https://pubmed.ncbi.nlm.nih.gov/8872282/).
* **Dumas, Chèze & Verriest (2007):** *J Biomech* 40:543–553 (DOI `10.1016/j.jbiomech.2006.02.013`) + **Corrigendum** *J Biomech* 40:1651–1652 (DOI `10.1016/j.jbiomech.2006.07.016`, [PDF Corrigendum](http://bibtexbib.free.fr/bibliographie_net/Dumas_2007_Corrigendum.pdf)). **Atenção:** usar *sempre* o Corrigendum para `Head & Neck`.
* **Plagenhoef, Evans & Abdelnour (1983):** *Res Q Exerc Sport* 54(2):169–178, DOI `10.1080/02701367.1983.10605290`, [PDF](https://courses.grainger.illinois.edu/me481/sp2021/Anthro1.pdf).
* **Clauser, McConville & Young (1969):** AMRL-TR-69-70, [Semantic Scholar](https://www.semanticscholar.org/paper/Weight%2C-volume%2C-and-center-of-mass-of-segments-of-Clauser-Mcconville/8eda33ffe8e628c2d058d880e011c3c76c10604b).
* **Dempster (1955):** WADC-TR-55-159 ([tabela Ergoniza](https://www.ergoniza.upv.es/en/?method=biomecanica) / [tabela Winter](https://zhouyunlab.github.io/assets/documents/05.pdf)).

#### 42. Hansraj (2014) e Damasceno et al. (2018) — "Text Neck" e perspectiva clínica

* **Hansraj (2014):** *Surg Technol Int* 25:277–279, [PubMed 25393825](https://pubmed.ncbi.nlm.nih.gov/25393825/) — origem dos valores populares `10–60 lbs` (elementos finitos sem validação *in vivo*).
* **Damasceno et al. (2018):** *Eur Spine J* 27:1249–1254, DOI `10.1007/s00586-017-5444-5` — *n* = 150 jovens (RJ), sem associação significativa entre postura cervical no celular e dor (`OR = 1,66; p = 0,29`).

---

### 5.7 Concordância, repetibilidade e diretrizes de relato (GRRAS)

#### 43. Kottner et al. (2011) — **GRRAS** (15 itens obrigatórios)

* **Título:** *Guidelines for Reporting Reliability and Agreement Studies (GRRAS) were proposed*
* **Autores:** Jan Kottner et al. (9 autores)
* **Veículo:** *Journal of Clinical Epidemiology*, 2011; 64(1):96–106
* **Links:** DOI `10.1016/j.jclinepi.2010.03.002` | [Comentário/Checklist aplicado PMC6316756](https://pmc.ncbi.nlm.nih.gov/articles/PMC6316756/)
* **Uso:** Template oficial EQUATOR para planejar (e não só relatar) os experimentos em `docs/validation-protocol.md` (definição de *reliability* vs *agreement*, tamanho amostral, cegamento, independência, réplicas reais e ICs 95%).

#### 44. Bartlett & Frost (2008) — *Reliability*, *repeatability* e *reproducibility*

* **Título:** *Reliability, repeatability and reproducibility: analysis of measurement errors in continuous variables*
* **Autores:** J. W. Bartlett, C. Frost
* **Veículo:** *Ultrasound in Obstetrics and Gynecology*, 2008 Apr; 31(4):466–475
* **Links:** DOI `10.1002/uog.5256` | [PubMed 18306169](https://pubmed.ncbi.nlm.nih.gov/18306169/)
* **Dados-chave:** Formaliza $S_w$ (DP intra-sujeito) e o Coeficiente de Repetibilidade $CR = 1{,}96 \sqrt{2}\, S_w \approx 2{,}77\, S_w$ na unidade física real.

#### 45. Hopkins (2000) — *Typical Error of Measurement* (TEM) e amostra

* **Título:** *Measures of reliability in sports medicine and science*
* **Autores:** Will G. Hopkins
* **Veículo:** *Sports Medicine*, 2000 Jul; 30(1):1–15
* **Links:** DOI `10.2165/00007256-200030010-00001` | [PubMed 10907753](https://pubmed.ncbi.nlm.nih.gov/10907753/)
* **Dados-chave:** $\text{TEM} = s_{\text{diff}}/\sqrt{2}$; alerta contra usar `2,77` em amostras pequenas (em $n=5$, usar `t = 2,8` → `3,9 × TEM`); recomenda **`~50` participantes × 3 tentativas** para boa precisão de confiabilidade.

#### 46. Bland & Altman (1986, 2007), Zou (2013), Koo & Li (2016), Weir (2005)

* **Bland & Altman (1986):** *The Lancet* 327(8476):307–310, DOI `10.1016/S0140-6736(86)90837-8`, [PubMed 2868172](https://pubmed.ncbi.nlm.nih.gov/2868172/).
* **Bland & Altman (2007):** *J Biopharm Stat* 17(4):571–582, DOI `10.1080/10543400701329422`, [PDF aberto White Rose](https://eprints.whiterose.ac.uk/id/eprint/3411/1/Bland_2006_Agreement.pdf) *(corrige erro algébrico de 1999)*.
* **Zou (2013):** *Stat Methods Med Res* 22(6):630–642, DOI `10.1177/0962280211402548`, [PubMed 21705434](https://pubmed.ncbi.nlm.nih.gov/21705434/).
* **Koo & Li (2016):** *J Chiropr Med* 15(2):155–163, DOI `10.1016/j.jcm.2016.02.012`, [PMC4913118](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/).
* **Weir (2005):** *JSCR* 19(1):231–240, DOI `10.1519/15184.1`, [PubMed 15705040](https://pubmed.ncbi.nlm.nih.gov/15705040/).

---

## 6. BibTeX essencial (pronto para relatórios, TCC, IC e artigos)

```bibtex
@inproceedings{bazarevsky2020blazepose,
  title     = {BlazePose: On-device Real-time Body Pose tracking},
  author    = {Bazarevsky, Valentin and Grishchenko, Ivan and Raveendran, Karthik and Zhu, Tyler and Zhang, Fan and Grundmann, Matthias},
  booktitle = {CVPR Workshop on Computer Vision for Augmented and Virtual Reality},
  year      = {2020},
  doi       = {10.48550/arXiv.2006.10204}
}

@article{ferraris2025mediapipe,
  title   = {A Deep Dive Into MediaPipe Pose for Postural Assessment: A Comparative Investigation},
  author  = {Ferraris, Claudia and Amprimo, Gianluca and Cerfoglio, Serena and Vismara, Luca and Cimolin, Veronica},
  journal = {IEEE Access},
  volume  = {13},
  pages   = {211055--211074},
  year    = {2025},
  doi     = {10.1109/ACCESS.2025.3643126}
}

@article{needham2021accuracy,
  title   = {The accuracy of several pose estimation methods for 3D joint centre localisation},
  author  = {Needham, Laurie and Evans, Murray and Cosker, Darren P. and Wade, Logan and McGuigan, Polly M. and Bilzon, James L. and Colyer, Steffi L.},
  journal = {Scientific Reports},
  volume  = {11},
  number  = {1},
  pages   = {20673},
  year    = {2021},
  doi     = {10.1038/s41598-021-00212-x}
}

@article{ferreira2010sapo,
  title   = {Postural Assessment Software (PAS/SAPO): Validation and Reliabiliy},
  author  = {Ferreira, Elizabeth Alves G. and Duarte, Marcos and Maldonado, Edison Puig and Burke, Thomaz Nogueira and Marques, Amelia Pasqual},
  journal = {Clinics},
  volume  = {65},
  number  = {7},
  pages   = {675--681},
  year    = {2010},
  doi     = {10.1590/S1807-59322010000700005}
}

@article{ruivo2014cervical,
  title   = {Cervical and shoulder postural assessment of adolescents between 15 and 17 years old and association with upper quadrant pain},
  author  = {Ruivo, Rodrigo M. and Pezarat-Correia, Pedro and Carita, Ana I.},
  journal = {Brazilian Journal of Physical Therapy},
  volume  = {18},
  number  = {4},
  pages   = {364--371},
  year    = {2014},
  doi     = {10.1590/bjpt-rbf.2014.0027}
}

@article{gwynne2014fppa,
  title   = {Quantifying Frontal Plane Knee Motion During Single Limb Squats: Reliability and Validity of 2-Dimensional Measures},
  author  = {Gwynne, Craig R. and Curran, Sarah A.},
  journal = {International Journal of Sports Physical Therapy},
  volume  = {9},
  number  = {7},
  pages   = {898--906},
  year    = {2014}
}

@article{puigdivi2019kinovea,
  title   = {Validity and reliability of the Kinovea program in obtaining angles and distances using coordinates in 4 perspectives},
  author  = {Puig-Div{\'i}, Albert and Escalona-Marfil, Carles and Padull{\'e}s-Riu, Josep Maria and Busquets, Albert and Padull{\'e}s-Chando, Xavier and Marcos-Ruiz, Daniel},
  journal = {PLoS One},
  volume  = {14},
  number  = {6},
  pages   = {e0216448},
  year    = {2019},
  doi     = {10.1371/journal.pone.0216448}
}

@article{zhang2000calibration,
  title   = {A Flexible New Technique for Camera Calibration},
  author  = {Zhang, Zhengyou},
  journal = {IEEE Transactions on Pattern Analysis and Machine Intelligence},
  volume  = {22},
  number  = {11},
  pages   = {1330--1334},
  year    = {2000},
  doi     = {10.1109/34.888718}
}

@inproceedings{casiez2012oneeuro,
  title     = {1€ Filter: A Simple Speed-Based Low-Pass Filter for Noisy Input in Interactive Systems},
  author    = {Casiez, G{\'e}ry and Roussel, Nicolas and Vogel, Daniel},
  booktitle = {Proceedings of the SIGCHI Conference on Human Factors in Computing Systems},
  pages     = {2527--2530},
  year      = {2012},
  doi       = {10.1145/2207676.2208639}
}

@article{dumas2007corrigendum,
  title   = {Corrigendum to ``Adjustments to McConville et al. and Young et al. body segment inertial parameters'' [J. Biomech. 40 (2007) 543--553]},
  author  = {Dumas, R. and Ch{\`e}ze, L. and Verriest, J.-P.},
  journal = {Journal of Biomechanics},
  volume  = {40},
  pages   = {1651--1652},
  year    = {2007},
  doi     = {10.1016/j.jbiomech.2006.07.016}
}

@article{nevins2014neck,
  title   = {Inter-individual variation in vertebral kinematics affects predictions of neck musculoskeletal models},
  author  = {Nevins, Derek D. and Zheng, Liying and Vasavada, Anita N.},
  journal = {Journal of Biomechanics},
  volume  = {47},
  number  = {13},
  pages   = {3288--3294},
  year    = {2014},
  doi     = {10.1016/j.jbiomech.2014.08.017}
}

@article{kottner2011grras,
  title   = {Guidelines for Reporting Reliability and Agreement Studies (GRRAS) were proposed},
  author  = {Kottner, Jan and Audig{\'e}, Laurent and Brorson, Stig and Donner, Allan and Gajewski, Byron J. and Hr{\'o}bjartsson, Asbj{\o}rn and Roberts, Chris and Shoukri, Mohamed and Streiner, David L.},
  journal = {Journal of Clinical Epidemiology},
  volume  = {64},
  number  = {1},
  pages   = {96--106},
  year    = {2011},
  doi     = {10.1016/j.jclinepi.2010.03.002}
}

@article{bland2007agreement,
  title   = {Agreement between methods of measurement with multiple observations per individual},
  author  = {Bland, J. Martin and Altman, Douglas G.},
  journal = {Journal of Biopharmaceutical Statistics},
  volume  = {17},
  number  = {4},
  pages   = {571--582},
  year    = {2007},
  doi     = {10.1080/10543400701329422}
}

@article{zou2013loa,
  title   = {Confidence interval estimation for the Bland-Altman limits of agreement with multiple observations per individual},
  author  = {Zou, G. Y.},
  journal = {Statistical Methods in Medical Research},
  volume  = {22},
  number  = {6},
  pages   = {630--642},
  year    = {2013},
  doi     = {10.1177/0962280211402548}
}

@article{koo2016icc,
  title   = {A Guideline of Selecting and Reporting Intraclass Correlation Coefficients for Reliability Research},
  author  = {Koo, Terry K. and Li, Mae Y.},
  journal = {Journal of Chiropractic Medicine},
  volume  = {15},
  number  = {2},
  pages   = {155--163},
  year    = {2016},
  doi     = {10.1016/j.jcm.2016.02.012}
}
```

---

## 7. Lacunas em aberto e checagens recomendadas com acesso institucional

1. **Tabelas numéricas completas atrás de *paywall*/bloqueio de PDF:** `Ferraris et al. (2025)` (RMSE/MAE/ICC por variante `Lite`/`Full`/`Heavy`), `Brewin & Kerwin (2003)` (erros em mm/% da escala simples vs 2D-DLT), `Yu et al. (1999)` (equação explícita de regressão de corte Butterworth), `Furlanetto et al. (2012)` (ICC individual do DIPA frontal), `Harms-Ringdahl et al. (1986)` (torques exatos em N·m).
2. **Delta direto `CVA_C7 − CVA_acrômio` nos mesmos indivíduos:** nenhum estudo aberto lido quantificou essa diferença em graus; hoje a justificativa mais forte é a quase independência (`r = 0,057`) em Ruivo et al. (2014).
3. **Armadilhas de leitura em artigos primários já identificadas:**
   * **Gwynne & Curran (2014):** divergência interna de `ICC(2,1)` entre sessões (`0,74` no resumo/Tabela 3 vs `0,78` no texto).
   * **Nevins et al. (2014):** na Tabela 1 do PMC, a coluna rotulada `Weight (kg)` exibe valores compatíveis com IMC (`23,5 ± 2,0`, faixa `19,8–27,4`).
   * **Clauser et al. (1969):** divergência entre citações secundárias sobre posição do CoM da cabeça (`46,4%` vs `43,3%` abaixo do vértex).
   * **Dumas et al. (2007):** nunca citar o artigo original (`pp. 543–553`) sem o **Corrigendum (`pp. 1651–1652`)**.