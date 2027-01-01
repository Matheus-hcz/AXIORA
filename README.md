![AXIORA](brand/logo/axiora-wordmark-dark.jpg)

# AXIORA

**Intelligence in every movement.** · [Português](README.pt-BR.md)

Projeto anteriormente chamado PosturaLab. Importado da versão 0.2.1.
Os identificadores internos `posturalab` foram preservados para manter compatibilidade.
O pacote recebido, incluindo versões anteriores e documentos avulsos, está em `archive/original-import/`.

---

# PosturaLab

Open-source, local-first markerless human pose measurement and biomechanics research platform.

> **Research prototype.** Not a diagnostic medical device.

![AXIORA home page, with synthetic data](docs/images/site.png)

## Repository status (v0.1 foundation)

- `docs/` — Scientific foundation (`references.md` with 46 studies + BibTeX), normative `metric-catalog.md`, GRRAS-aligned `validation-protocol.md`, and `limitations.md`.
- `contracts/` — Draft 2020-12 JSON Schema (`assessment-view.v1.schema.json`) and validated synthetic fixtures.
- `analyzer-local/` — Python package (`posturalab`) with pure geometry engine (`PL-06`), 1€ Filter and static window aggregator (`PL-07`), MediaPipe Tasks adapter (`PL-05`), `pyproject.toml`, and passing unit/contract tests.
- `web/demo/index.html` — Zero-login matte dark interactive demo (`PL-03` / `PL-12`) with live SVG skeleton, calibration toggle, and JSON/CSV export.
- `web/app/` — Web platform (React + Supabase): accounts, import, skeleton viewer, comparison, history, CSV/JSON/PDF export and account deletion. See [`docs/deploy.md`](docs/deploy.md) to run it locally or publish it.
- `brand/` — Visual identity: [guide](brand/BRAND-GUIDE.md), logos and design tokens.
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

## Real capture (webcam or image)

Install the vision dependencies and download the two official MediaPipe models
(model weights are not versioned). Run from `analyzer-local/`:

```bash
python -m pip install -e ".[mediapipe]"
mkdir models
curl -L -o models/pose.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task
curl -L -o models/person.tflite https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/int8/1/efficientdet_lite0.tflite

posturalab capture --webcam --view frontal --delay 10 \
  --model models/pose.task --person-model models/person.tflite \
  --out local-output/frontal-1.json
```

Use `--image photo.jpg` instead of `--webcam` for a still image, and
`posturalab capture --help` for all options. Frames stay in memory: only the JSON is written.

Keep the full body in view and stand still. The default window is 5 s, and the first second is
discarded. Each metric reports `temporal_sd`, which measures jitter inside the window, **not**
measurement error.

| Exit code | Meaning |
|---|---|
| 0 | Accepted and saved |
| 1 | Rejected, nothing saved (second person, or body not visible) |
| 2 | Usage, camera or file error |
| 3 | Saved with status `retry`: too few valid frames, or wrong lateral view |
| 130 | Cancelled |

### Send to your account

Import the JSON on the website, or send it from the terminal. This is the only command that uses
the network, and it sends only the JSON. The password is prompted and never stored.

```bash
export AXIORA_URL=https://<project>.supabase.co   # same value as VITE_SUPABASE_URL
export AXIORA_KEY=sb_publishable_...              # public key, never the secret one
posturalab upload local-output/frontal-1.json --new "P01, session 1"
```

Use `--assessment <its address on the website>` instead of `--new` to add to an existing one.
Sending the same capture again does not duplicate it. Exit codes: 0 all sent; 1 a file was invalid
or refused; 2 usage, sign-in or connection error; 130 interrupted.

### Repeatability pilot

Take at least 3 captures per view, leaving the position between them, and save them in one folder
(one subfolder per person). Then, from `analyzer-local/`:

```bash
python ../benchmarks/scripts/repeatability_report.py local-output/pilot
```

It reports the between-capture SD of each metric against the 2° target in
`docs/validation-protocol.md`. With only 3 captures the estimate is uncertain, so the report also
shows an upper bound. Write down rejected attempts, because they leave no file.

### Processing time

```bash
python ../benchmarks/scripts/run_benchmark.py --images local-input --view frontal \
  --model models/pose.task --person-model models/person.tflite
```

It reports time per image and the share of valid metrics, with no file names or landmarks. Results
apply only to the computer they ran on and say nothing about measurement error. Without `--images`,
it times only the geometry engine.

On Linux, if `libEGL.so.1` is missing: `sudo apt install libegl1 libgles2`.
