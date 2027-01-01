"""Gera os dados sintéticos da demo com o motor geométrico real.

Uso, na raiz do repositório e com o pacote `posturalab` instalado:
    python web/app/scripts/generate_demo_data.py
"""

from __future__ import annotations

import json
import pathlib
import uuid

from posturalab.cli import build_synthetic_payload, validate_payload
from posturalab.metrics.metrics_engine import Calibration, Landmark, compute_metrics

W, H = 720, 1280
OUT = pathlib.Path(__file__).resolve().parents[1] / "src" / "demo" / "captures.json"

FRONTAL = {
    "nose": (0.500, 0.145), "left_ear": (0.552, 0.138), "right_ear": (0.448, 0.139),
    "left_shoulder": (0.672, 0.250), "right_shoulder": (0.330, 0.256),
    "left_hip": (0.612, 0.520), "right_hip": (0.398, 0.522),
    "left_knee": (0.618, 0.718), "right_knee": (0.390, 0.719),
    "left_ankle": (0.606, 0.912), "right_ankle": (0.402, 0.913),
}
LATERAL = {
    "right_ear": (0.560, 0.142), "right_shoulder": (0.498, 0.252), "right_hip": (0.492, 0.522),
    "right_knee": (0.508, 0.718), "right_ankle": (0.482, 0.912),
}

# (sessão, horário, vista, ajustes nos pontos, visibilidade por ponto, calibrada)
CAPTURES = [
    (1, "2026-11-04T13:02:10Z", "frontal", {}, {}, False),
    (1, "2026-11-04T13:06:42Z", "lateral_right", {}, {}, False),
    (2, "2026-11-18T13:10:05Z", "frontal",
     {"right_shoulder": (0.332, 0.2535), "left_shoulder": (0.674, 0.2505)}, {}, True),
    (2, "2026-11-18T13:14:31Z", "lateral_right", {"right_ear": (0.551, 0.142)}, {}, True),
    (3, "2026-12-02T12:58:47Z", "frontal",
     {"right_shoulder": (0.331, 0.2525), "left_hip": (0.613, 0.5205)}, {"right_ankle": 0.62}, True),
    (3, "2026-12-02T13:03:20Z", "lateral_right",
     {"right_ear": (0.546, 0.142), "right_shoulder": (0.500, 0.252)}, {}, True),
]


def build() -> list[dict]:
    result = []
    for session, captured_at, view, moved, visibility, calibrated in CAPTURES:
        points = {**(FRONTAL if view == "frontal" else LATERAL), **moved}
        landmarks = {n: Landmark(x, y, visibility.get(n, 0.95)) for n, (x, y) in points.items()}
        # Referência fictícia de 40 cm que ocuparia 250 px.
        cal = Calibration("reference_object", 0.16, 40.0, 250.0) if calibrated else Calibration()
        payload = build_synthetic_payload(view, W, H)
        payload.update(
            client_capture_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"axiora-demo/{session}/{view}")),
            captured_at=captured_at,
            calibration={
                "method": cal.method,
                "scale_cm_per_px": cal.scale_cm_per_px,
                "reference_length_cm": cal.reference_length_cm,
                "reference_length_px": cal.reference_length_px,
            },
            landmarks={
                n: {"x": lm.x, "y": lm.y, "visibility": lm.visibility} for n, lm in landmarks.items()
            },
            metrics=compute_metrics(
                view_type=view, landmarks=landmarks, width_px=W, height_px=H,
                mirrored=False, calibration=cal,
            ),
        )
        warnings = [] if calibrated else ["UNCALIBRATED"]
        if visibility:
            warnings.append("LOW_VISIBILITY")
        payload["quality"]["warnings"] = warnings
        errors = validate_payload(payload)
        if errors:
            raise SystemExit(f"payload inválido: {errors}")
        result.append({"session": session, "payload": payload})
    return result


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(OUT)
