# Backlog Operacional e Plano de Execução — PosturaLab (`docs/github-backlog.md`)

> Guia prático para você (**Dev A — engenharia/biomecânica**) e seu irmão (**Dev B — sistemas/full-stack**) abrirem as primeiras issues, organizarem o GitHub Projects e dividirem o trabalho sem gargalos.  
> **Estado atual:** a fundação **`v0.1`** já foi produzida nesta sessão (`docs/`, `contracts/`, motor `PL-06`, filtro/agregador `PL-07`, adaptador `PL-05`, demo `web/demo/index.html`, migração SQL `PL-09`/`PL-10`, `python-ci.yml` e `stats_validation.py`).

---

## 1. O que já está pronto vs. o que precisa ser validado/integrado

| Issue | Título | Resp. | Estado atual | Próxima ação concreta |
|---|---|---|---|---|
| `PL-01` | Monorepo, branches, templates e CI inicial | Ambos | **Base pronta** (`posturalab-v0.1-ready.zip`) | Criar org/repo no GitHub, ativar 2FA, escolher licença (`MIT` ou `Apache-2.0`) e dar push |
| `PL-02` | Catálogo de métricas e contrato JSON v1 | Ambos | **Concluída** (`metric-catalog.md` + schema + 2 válidas + 4 inválidas + `test_contracts.py`) | Manter verde na CI |
| `PL-03` | Demo web com fixtures sintéticas | B | **Demo + Scaffold React/TS/Vite prontos** (`web/app/`) | Rodar `npm install && npm run build` local e publicar na Vercel |
| `PL-04` | Fonte webcam e arquivo de imagem | A | **Integrado à CLI** (`capture --webcam/--image`) | Testar com webcam física |
| `PL-05` | Adaptador MediaPipe Pose Landmarker | A | **Código pronto** (`mediapipe_adapter.py`) | Testar localmente com modelo oficial `.task` e webcam real |
| `PL-06` | Normalização e motor geométrico | A | **Concluída** (`metrics_engine.py`, 7/7 testes) | Apenas manter verde na CI |
| `PL-07` | Protocolo e agregação estática + 1€ Filter | A | **Concluída** (`filtering_and_aggregation.py`, 6/6 testes) | Comparar mediana de coordenadas vs mediana de ângulos em vídeo real |
| `PL-08` | Calibração física (Modo B) e altura (Modo C) | A | **Código pronto** (`scale_calibration.py`, testes verdes) | Integrar com UI de clique em imagem real (`PL-04`) |
| `PL-09` | Migrações e Auth Supabase | B | **SQL pronto** (`20270101000000_init_posturalab.sql`) | Rodar `supabase start && supabase db reset` em Docker local |
| `PL-10` | RLS e validação servidor | B | **Políticas + smoke test SQL prontos** (`supabase/tests/rls_smoke_test.sql`) | Rodar contra Supabase local |
| `PL-11` | Exportador e validador Python (JSON) | A | **Concluída** (`cli.py`: `validate` + `capture --synthetic/--image/--webcam`) | Manter verde na CI |
| `PL-12` | Dashboard e visualização SVG | B | Protótipo na demo | Evoluir para `/app/assessments/:id` lendo dados reais da conta |
| `PL-13` | Uploader autenticado (CLI → Supabase) | A | Pendente | Login interativo sem senha em argumento; reenvio idempotente por `client_capture_id` |
| `PL-14` | Fluxo de avaliação e histórico | B | Pendente | Criar `/app/assessments/new` e `/app` |
| `PL-15` | Comparador compatível | Ambos | **Lógica pronta** (`comparator.py`, testes verdes) | Conectar à UI `/app` quando React/Supabase subir |
| `PL-16` | Exportação JSON/CSV/PDF e exclusão | B | JSON/CSV prontos na demo | Adicionar relatório PDF descritivo no browser e exclusão em cascata |
| `PL-17` | Integração E2E (CLI → Supabase → Web) | Ambos | Pendente | Testar fluxo completo com 2 usuários isolados |
| `PL-18` | Protocolo experimental (`V1`–`V4`) | A | **Protocolo + script c/ IC 95% prontos** (Zou 2013 + McGraw & Wong 1996) | Coletar piloto real, gerar com `repeatability_report.py` e publicar só os agregados em `benchmarks/results/` |
| `PL-19` | Revisão de segurança, privacidade e a11y | Ambos | **Checklist pronto** (`docs/security-and-lgpd-checklist.md`) | Revisar e marcar itens antes do deploy |
| `PL-20` | README final, vídeo e release `v1.0` | Ambos | `README.md` v0.1 pronto | Gravar vídeo de 60–120 s (dados sintéticos ou próprios autorizados) e criar tag |

---

## 2. Primeiros passos na prática (próximos 3 encontros de vocês)

### Sessão 1 — Colocar no ar (1–2 h)
1. **Ambos:** criar o repositório `posturalab`, subir o conteúdo de `posturalab-v0.1-ready.zip`, abrir a branch `main` protegida e confirmar o workflow `Python CI` verde.
2. **Ambos:** registrar o primeiro ADR (`docs/adr/0001-license.md`) decidindo entre `MIT` e `Apache-2.0`.
3. **Dev B:** abrir `web/demo/index.html` e publicar no GitHub Pages ou Vercel como demonstração sintética inicial.

### Sessão 2 — Primeira captura real offline (2–3 h)
1. **Dev A:** instalar `.[mediapipe]`, baixar o `.task` oficial do MediaPipe Pose Landmarker (sem versionar pesos no Git!) e implementar `PL-04` (captura de imagem estática + webcam).
2. **Dev B:** subir Supabase local (`supabase start`), aplicar a migração SQL e rodar testes de isolamento entre usuário A e usuário B (`PL-10`).

### Sessão 3 — Fechar o laço ponta a ponta (2–3 h)
1. **Dev A:** rodar `capture` em uma imagem autorizada própria e gerar um `capture.json` validado pelo schema.
2. **Dev B:** carregar esse JSON no app web autenticado (`PL-14`) e confirmar que nenhuma mídia saiu da máquina local.

---

## 3. Modelo pronto de Issue (copiar/colar no GitHub)

```markdown
## Objetivo
[Descrever o que será entregue e por quê.]

## Escopo
- [ ] Implementação
- [ ] Testes unitários / integração
- [ ] Documentação atualizada

## Critérios de aceitação
- Dado ... quando ... então ...
- Casos de falha tratados: ...

## Dependências
- PL-xx

## Evidência de conclusão
Link do PR, testes verdes e demonstração com dados sintéticos ou autorizados.
```
