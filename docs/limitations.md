# Limitações e Escopo de Uso — PosturaLab v2.0 (`docs/limitations.md`)

> **Protótipo experimental de medição visual. Não é dispositivo médico diagnóstico.**  
> As limitações abaixo decorrem diretamente da literatura científica verificada em `docs/references.md` e devem permanecer visíveis na documentação, na interface web e nos relatórios PDF exportados.

---

## 1. O que o PosturaLab v2.0 NÃO faz

- **Não diagnostica** alterações posturais, desvios de coluna (escoliose, cifose, hiperlordose), dismetria de membros, valgo/varo patológico ou risco de lesão.
- **Não prescreve** exercícios, alongamentos, tratamentos ou recomendações clínicas.
- **Não classifica saúde:** os status (`valid`, `low_quality`, `unavailable` e `accepted`, `retry`, `rejected`) descrevem **qualidade técnica da captura**, nunca normalidade postural (**Barra-López, 2024**).
- **Não estima carga interna da coluna** nem exibe "peso equivalente da cabeça em kgf/lbs" (**Hansraj, 2014**; **Nevins et al., 2014**; **Damasceno et al., 2018**).

---

## 2. Limitações inerentes à estimativa de pose sem marcadores (2D RGB)

1. **Landmarks inferidos ≠ palpação óssea:** MediaPipe Pose Landmarker (33 pontos) e YOLO-Pose/RTMPose (17 pontos COCO) não foram treinados para acurácia clínica/biomecânica (**Bazarevsky et al., 2020**; **Wade et al., 2022**). Eles não localizam `C7`, `ASIS`, centro da patela ou tuberosidade tibial.
2. **Viés sistemático herdado dos datasets de treino:** mesmo em sistemas *markerless* multi-câmera, o centro articular do quadril e do joelho apresenta deslocamento sistemático de **`~30–50 mm`** (**Needham et al., 2021**). Até a palpação humana direta da coluna erra o nível vertebral em **`32–37%`** dos casos sob EOS 3D (**Severijns et al., 2021**; C7 `κ = 0,18` em **Robinson et al., 2009**).
3. **Incerteza do *3D-uplifting*:** as coordenadas 3D inferidas pelo MediaPipe degradam com o aumento da complexidade do modelo (**Ferraris et al., 2025**) e tiveram confiabilidade inferior ao 2D (**Balci et al., 2026**: `ICC 0,658` vs `0,848`). Por isso o MVP utiliza **apenas projeções 2D**.
4. **Falhas de oclusão, vestimenta e lateralidade:** em vistas laterais, MediaPipe e outros detectores podem inverter esquerda/direita (**Menychtas et al., 2023**; **Hii et al., 2023**), e o lado ocluído/distante da câmera apresenta **LoA até 2× maior** (**Wade et al., 2023**) e erro sistemático adicional de **`~1°`** (**Ino et al., 2023**). Roupas largas ou escuras prejudicam a localização do quadril e ombro.
5. **Dependência crítica de *quality gate*:** sem filtrar quadros de baixa confiança, a concordância angular colapsa (ex.: no joelho, `ICC` caiu de `0,773` para `0,428` em **Yue et al., 2026**).

---

## 3. Limitações geométricas, de perspectiva e de calibração

- **Projeção 2D perde o plano transverso:** `knee_projected_angle` captura apenas 1 dos 3 componentes do ângulo Q dinâmico (**Skouras et al., 2022**) e apresentou correlação moderada com 3D estático (`r = 0,64`, LoA `±5°` em **Gwynne & Curran, 2014**).
- **Ângulo orelha–ombro ≠ CVA clássico:** `head_shoulder_angle` mistura posição da cabeça e protrusão escapular (`r = 0,057` entre CVA e ombro em **Ruivo et al., 2014**). Mesmo o CVA fotográfico ideal deixa **`47–70%`** da variância radiográfica inexplicada (**Kawasaki et al., 2022**; **Oakley et al., 2024**).
- **Erro de perspectiva e paralaxe:** mesmo com grade homográfica planar, o erro horizontal praticamente **triplica** quando a câmera sai de `90°` para `45°` (**Puig-Diví et al., 2019**). Uma escala única (Modo B) **não** corrige distorção radial de lente (**Zhang, 2000**; **Ino et al., 2023**), rotação fora do plano ou referência posicionada na parede atrás da pessoa.
- **Teto realista de referência:** mesmo um sistema multi-câmera com calibração planar, rede LSTM e modelo musculoesquelético OpenSim (OpenCap) apresenta `MAE` angular médio de **`4,5°`** (`1,7°–10,3°`) (**Uhlrich et al., 2023**).

---

## 4. Limitações estatísticas e de comparação temporal

- **Jitter ≠ repetibilidade ≠ exatidão:** baixa dispersão entre frames de uma mesma captura de 3 s não garante repetibilidade após a pessoa sair e voltar, nem ausência de viés sistemático contra um padrão-ouro.
- **Comparações sem `MDC₉₅`:** antes da conclusão da validação `PL-18`, diferenças pequenas (ex.: `1°–2°`) entre duas sessões podem ser inteiramente ruído de posicionamento e detecção.
- **Licenças de modelos opcionais:** implementações de YOLO-Pose via Ultralytics possuem opções **AGPL-3.0 / Enterprise** e exigem ADR específico antes de eventual distribuição no produto (`PL-21`).

---

## 5. Limitações de privacidade e operação

- Embora fotos e vídeos **não** saiam da máquina local, coordenadas e métricas vinculadas a uma conta autenticada podem constituir dados pessoais sensíveis relacionados à saúde (LGPD — Lei nº 13.709/2018).
- A demonstração pública (`/demo`) opera exclusivamente com **dados sintéticos**.
- Antes de coletar dados de terceiros, menores de idade ou iniciar pesquisa formal, é necessário avaliar requisitos éticos, base legal, política de retenção e supervisão institucional.
