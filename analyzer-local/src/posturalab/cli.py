"""CLI offline do PosturaLab v2.0 (PL-11).

Subcomandos:
- `posturalab validate <arquivo.json> [--schema <schema.json>]`
  Valida um payload `AssessmentView v1` contra o JSON Schema Draft 2020-12.
- `posturalab capture --synthetic --view <vista> --out <arquivo.json>`
  Gera um JSON sintético válido sem câmera nem modelo `.task` (útil para CI/onboarding).
- `posturalab capture --image <img.jpg> --model <pose.task> --view <vista> --out <arquivo.json>`
  Processa uma imagem local via MediaPipe Pose Landmarker (nenhuma mídia é gravada ou enviada).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from posturalab.capture.sources import load_image_rgb
from posturalab.metrics.metrics_engine import Calibration, Landmark, ViewType, compute_metrics

DEFAULT_SCHEMA_PATH = (
    pathlib.Path(__file__).resolve().parents[3]
    / "contracts"
    / "assessment-view.v1.schema.json"
)


def _load_validator(schema_path: pathlib.Path | None = None) -> Any:
    try:
        import jsonschema  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Dependência 'jsonschema' não instalada. Instale com `pip install .[dev]`."
        ) from exc

    path = schema_path or DEFAULT_SCHEMA_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Schema JSON não encontrado: {path}")

    schema = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def validate_payload(payload: dict[str, Any], schema_path: pathlib.Path | None = None) -> list[str]:
    """Retorna lista de mensagens de erro (vazia se o payload for válido)."""
    validator = _load_validator(schema_path)
    return [err.message for err in sorted(validator.iter_errors(payload), key=lambda e: list(e.path))]


def _synthetic_landmarks(view_type: ViewType) -> dict[str, Landmark]:
    if view_type == "frontal":
        return {
            "nose": Landmark(0.500, 0.145, 0.96),
            "left_ear": Landmark(0.532, 0.155, 0.93),
            "right_ear": Landmark(0.468, 0.157, 0.92),
            "left_shoulder": Landmark(0.585, 0.275, 0.97),
            "right_shoulder": Landmark(0.415, 0.278, 0.97),
            "left_hip": Landmark(0.556, 0.545, 0.95),
            "right_hip": Landmark(0.444, 0.546, 0.95),
            "left_knee": Landmark(0.552, 0.742, 0.93),
            "right_knee": Landmark(0.448, 0.740, 0.92),
            "left_ankle": Landmark(0.548, 0.915, 0.90),
            "right_ankle": Landmark(0.452, 0.916, 0.90),
        }
    if view_type == "lateral_right":
        return {
            "right_ear": Landmark(0.512, 0.184, 0.94),
            "right_shoulder": Landmark(0.478, 0.295, 0.97),
            "right_hip": Landmark(0.482, 0.555, 0.95),
            "right_knee": Landmark(0.488, 0.748, 0.93),
            "right_ankle": Landmark(0.484, 0.912, 0.91),
        }
    return {
        "left_ear": Landmark(0.488, 0.184, 0.94),
        "left_shoulder": Landmark(0.522, 0.295, 0.97),
        "left_hip": Landmark(0.518, 0.555, 0.95),
        "left_knee": Landmark(0.512, 0.748, 0.93),
        "left_ankle": Landmark(0.516, 0.912, 0.91),
    }


def build_synthetic_payload(view_type: ViewType, width_px: int = 1280, height_px: int = 720) -> dict[str, Any]:
    """Constrói um payload sintético completo, compatível com `assessment-view.v1.schema.json`."""
    lms = _synthetic_landmarks(view_type)
    cal = Calibration()
    metrics = compute_metrics(
        view_type=view_type,
        landmarks=lms,
        width_px=width_px,
        height_px=height_px,
        mirrored=False,
        calibration=cal,
    )
    return {
        "schema_version": "1.0.0",
        "assessment_id": None,
        "client_capture_id": str(uuid.uuid4()),
        "captured_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "view_type": view_type,
        "protocol_version": "static-1.0",
        "source": "synthetic_fixture",
        "image": {
            "width_px": width_px,
            "height_px": height_px,
            "mirrored": False,
        },
        "coordinate_space": "image_normalized_xy",
        "detector": {
            "name": "synthetic",
            "model_variant": "fixture",
            "model_version": "1.0.0",
            "engine_version": "0.1.2",
        },
        "calibration": {
            "method": "none",
            "scale_cm_per_px": None,
            "reference_length_cm": None,
            "reference_length_px": None,
        },
        "quality": {
            "status": "accepted",
            "frames_total": 1,
            "frames_valid": 1,
            "warnings": ["UNCALIBRATED"],
        },
        "landmarks": {
            name: {"x": round(lm.x, 6), "y": round(lm.y, 6), "visibility": lm.visibility}
            for name, lm in lms.items()
        },
        "metrics": metrics,
    }


def _cmd_validate(args: argparse.Namespace) -> int:
    input_path = pathlib.Path(args.file)
    if not input_path.is_file():
        print(f"Erro: arquivo não encontrado: {input_path}", file=sys.stderr)
        return 2
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    schema_path = pathlib.Path(args.schema) if args.schema else None
    errors = validate_payload(payload, schema_path=schema_path)
    if errors:
        print(f"Inválido ({len(errors)} erro(s)):", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1
    print(f"OK: {input_path.name} válido contra AssessmentView v1.")
    return 0


def _cmd_capture(args: argparse.Namespace) -> int:
    out_path = pathlib.Path(args.out)
    schema_path = pathlib.Path(args.schema) if args.schema else None

    if args.synthetic:
        payload = build_synthetic_payload(args.view)
    elif args.image:
        if not args.model:
            print("Erro: informe --model <pose_landmarker.task> para processar imagem real.", file=sys.stderr)
            return 2
        rgb, width_px, height_px = load_image_rgb(args.image)
        _ = (width_px, height_px)
        from posturalab.detectors.mediapipe_adapter import (
            MediaPipePoseAdapter,
            build_assessment_payload,
        )

        adapter = MediaPipePoseAdapter(model_path=args.model, running_mode="IMAGE")
        try:
            frame = adapter.estimate(rgb, timestamp_ms=0)
        finally:
            adapter.close()
        if frame is None:
            print("Erro: nenhuma pose detectada na imagem informada.", file=sys.stderr)
            return 1
        payload = build_assessment_payload(
            frames=[frame],
            view_type=args.view,
            source="image_file",
            mirrored=bool(args.mirrored),
            engine_version="0.1.2",
        )
    else:
        print("Erro: use --synthetic ou --image <caminho>.", file=sys.stderr)
        return 2

    errors = validate_payload(payload, schema_path=schema_path)
    if errors:
        print(f"Erro interno: payload gerado não passou no schema ({len(errors)} erro(s)):", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Salvo e validado: {out_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="posturalab",
        description="CLI local do PosturaLab v2.0 (validação e captura offline).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Valida um JSON contra AssessmentView v1.")
    p_val.add_argument("file", help="Caminho do arquivo JSON.")
    p_val.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_val.set_defaults(func=_cmd_validate)

    p_cap = sub.add_parser("capture", help="Executa captura offline e exporta JSON validado.")
    p_cap.add_argument("--view", choices=["frontal", "lateral_left", "lateral_right"], required=True)
    p_cap.add_argument("--out", required=True, help="Caminho de saída do JSON validado.")
    p_cap.add_argument("--synthetic", action="store_true", help="Gera payload sintético (sem câmera/modelo).")
    p_cap.add_argument("--image", default=None, help="Caminho de imagem local.")
    p_cap.add_argument("--model", default=None, help="Caminho do modelo MediaPipe .task.")
    p_cap.add_argument("--mirrored", action="store_true", help="Marca a captura como espelhada.")
    p_cap.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_cap.set_defaults(func=_cmd_capture)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
