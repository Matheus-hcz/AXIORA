# AXIORA

**Intelligence in every movement.**

Projeto anteriormente chamado PosturaLab. Importado da versão 0.2.1.
Os identificadores internos `posturalab` foram preservados para manter compatibilidade.
O pacote recebido, incluindo versões anteriores e documentos avulsos, está em `archive/original-import/`.

---

# PosturaLab

Open-source, local-first markerless human pose measurement and biomechanics research platform.

> **Research prototype.** Not a diagnostic medical device.

## Repository status (v0.1 foundation)

- `docs/` — Scientific foundation (`references.md` with 46 studies + BibTeX), normative `metric-catalog.md`, GRRAS-aligned `validation-protocol.md`, and `limitations.md`.
- `contracts/` — Draft 2020-12 JSON Schema (`assessment-view.v1.schema.json`) and validated synthetic fixtures.
- `analyzer-local/` — Python package (`posturalab`) with pure geometry engine (`PL-06`), 1€ Filter and static window aggregator (`PL-07`), MediaPipe Tasks adapter (`PL-05`), `pyproject.toml`, and passing unit/contract tests.
- `web/demo/index.html` — Zero-login matte dark interactive demo (`PL-03` / `PL-12`) with live SVG skeleton, calibration toggle, and JSON/CSV export.
- `supabase/migrations/` — Initial Postgres schema with strict RLS, zero `anon` access, immutable `assessment_views`, idempotency, and server-side payload guards (`PL-09` / `PL-10`).
- `.github/workflows/python-ci.yml` — Automated Ruff + unit/contract CI workflow.

## Quick start (local)

```bash
cd analyzer-local
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```
