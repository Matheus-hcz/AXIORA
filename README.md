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

On Windows (PowerShell), use `py -m venv .venv` and `.venv\Scripts\Activate.ps1` instead of the
second and third lines.

## Real capture (webcam or image)

Install the vision dependencies and download the two official MediaPipe models
(model weights are not versioned; the command checks their SHA-256). Run from `analyzer-local/`:

```bash
python -m pip install -e ".[mediapipe]"
posturalab models
posturalab capture --webcam --view frontal --delay 10
```

The result goes to `local-output/<view>-<date>.json`. Use `--out` to choose the name; an existing
file is never overwritten. Use `--image photo.jpg` instead of `--webcam` for a still image, and
`posturalab capture --help` for all options. Frames stay in memory: only the JSON is written.

### Measures in centimeters

Angles need no calibration. For centimeters, place a straight object of known length (at least
40 cm) next to the person, **at the same distance from the camera**, and give its length:

```bash
posturalab capture --webcam --view frontal --delay 10 --reference-cm 100
```

After the capture, a local window asks you to click both ends of the object. A reference on the
wall behind the person gives a wrong scale. Without a screen, use `--reference-points x1,y1,x2,y2`
(image pixels). The accuracy of this scale has not been validated yet
(`docs/validation-protocol.md`, V2).

A window shows the camera and the skeleton, mirrored, and says what is missing from the frame. It
only displays: measurements use the original frames. Esc cancels; `--no-preview` turns it off.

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

Import the JSON on the website, or send it from the terminal. It sends only
the JSON. The password is prompted and never stored.

```bash
posturalab upload local-output/frontal-1.json --new "P01, session 1" \
  --url https://<project>.supabase.co --key sb_publishable_...
```

Use the public key, never the secret one. Each assessment page shows this command already filled in.
`AXIORA_URL` and `AXIORA_KEY` can replace the two options.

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

To open the pilot in a spreadsheet, with the same columns as the website export:

```bash
posturalab export local-output/pilot --out local-output/pilot.csv
```

Field sheet for the session: [`docs/pilot-session.md`](docs/pilot-session.md) (Portuguese).

### Processing time

```bash
python ../benchmarks/scripts/run_benchmark.py --images local-input --view frontal
```

It reports time per image and the share of valid metrics, with no file names or landmarks. Results
apply only to the computer they ran on and say nothing about measurement error. Without `--images`,
it times only the geometry engine.

On Linux, if `libEGL.so.1` is missing: `sudo apt install libegl1 libgles2`.

## Autor

Criado por [**Matheus Henrique Cruz**](https://github.com/Matheus-hcz).

Copyright © 2027 Matheus Henrique Cruz. Distribuído sob a licença Apache-2.0.
