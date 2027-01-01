"""CLI local do PosturaLab v2.0 (PL-11, PL-13).

Subcomandos:
- `posturalab validate <arquivo.json> [--schema <schema.json>]`
  Valida um payload `AssessmentView v1` contra o JSON Schema Draft 2020-12.
- `posturalab capture --synthetic --view <vista> --out <arquivo.json>`
  Gera um JSON sintético válido sem câmera nem modelo `.task` (útil para CI/onboarding).
- `posturalab capture --webcam --model <pose.task> --person-model <person.tflite> --view <vista> --out <arquivo.json>`
  Mede uma janela estática da webcam.
- `posturalab capture --image <img.jpg> --model ... --person-model ... --view <vista> --out <arquivo.json>`
  Mede uma imagem local.
- `posturalab upload <arquivo.json>... (--new <nome> | --assessment <endereço>)`
  Envia capturas para a sua conta. É o único comando que usa a internet.

Nenhuma mídia é gravada ou enviada. Códigos de saída de `capture`: 0 aceita; 1 rejeitada
(nada é salvo); 2 erro de uso, câmera ou arquivo; 3 salva, mas precisa ser repetida; 130 cancelada.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import pathlib
import sys
import time
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Any

from posturalab.capture.sources import capture_webcam_frames, load_image_rgb
from posturalab.integration import uploader
from posturalab.metrics.metrics_engine import Calibration, Landmark, ViewType, compute_metrics

ENGINE_VERSION = version("posturalab-analyzer")

# Janela do protocolo: 3–5 s, descartando 1 s inicial de acomodação (validation-protocol.md, §2.3)
WEBCAM_SETTLE_MS = 1000
MIN_WEBCAM_DURATION_S = 3.0
MAX_WEBCAM_DURATION_S = 30.0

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
            "Dependência 'jsonschema' não instalada. Instale com `pip install -e .`."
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
            "engine_version": ENGINE_VERSION,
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


def _print_summary(payload: dict[str, Any]) -> None:
    quality = payload["quality"]
    print(f"Frames válidos: {quality['frames_valid']} de {quality['frames_total']}")
    for metric in payload["metrics"]:
        if metric["value"] is None:
            continue
        side = "" if metric["side"] == "none" else f" ({metric['side']})"
        sd = "" if metric["temporal_sd"] is None else f" · SD {metric['temporal_sd']:.2f}"
        note = "" if metric["reason"] is None else f" · {metric['reason']}"
        print(f"  {metric['id']}{side}: {metric['value']:.2f} {metric['unit']}{sd}{note}")


def _countdown(seconds: int) -> None:
    for remaining in range(seconds, 0, -1):
        print(f"Posicione-se: {remaining}...", flush=True)
        time.sleep(1)


def _capture_real(args: argparse.Namespace) -> dict[str, Any]:
    """Processa imagem ou webcam em memória e devolve o payload."""
    from posturalab.detectors.mediapipe_adapter import (
        MediaPipePersonDetector,
        MediaPipePoseAdapter,
        build_assessment_payload,
    )

    for flag, path in (("--model", args.model), ("--person-model", args.person_model)):
        if not path:
            raise ValueError(f"informe {flag} (veja 'Real capture' no README).")
        if not pathlib.Path(path).is_file():
            raise FileNotFoundError(f"modelo não encontrado em {flag}: {path}")

    # Modo IMAGE: cada frame é independente, sem a suavização nativa do MediaPipe.
    pose = MediaPipePoseAdapter(model_path=args.model, running_mode="IMAGE")
    people = MediaPipePersonDetector(model_path=args.person_model)
    try:
        pose.load()
        people.load()
        source: Iterable[tuple[int, Any, int, int]]
        if args.webcam:
            _countdown(args.delay)
            print("\aCapturando: fique parado.", flush=True)
            # `mirrored` descreve a imagem recebida; não inverter de novo aqui.
            source = capture_webcam_frames(
                camera_index=args.camera_index, duration_s=args.duration
            )
        else:
            source = [(0, *load_image_rgb(args.image))]
        frames = [
            replace(pose.estimate(rgb, timestamp_ms), person_count=people.count(rgb))
            for timestamp_ms, rgb, _, _ in source
        ]
        if args.webcam:
            print("\aCaptura encerrada.", flush=True)
    finally:
        pose.close()
        people.close()

    return build_assessment_payload(
        frames=frames,
        view_type=args.view,
        source="webcam" if args.webcam else "image_file",
        mirrored=args.mirrored,
        drop_initial_ms=WEBCAM_SETTLE_MS if args.webcam else 0,
        engine_version=ENGINE_VERSION,
    )


def _cmd_capture(args: argparse.Namespace) -> int:
    out_path = pathlib.Path(args.out)
    schema_path = pathlib.Path(args.schema) if args.schema else None

    if args.synthetic:
        payload = build_synthetic_payload(args.view)
    else:
        from posturalab.detectors.mediapipe_adapter import CaptureRejectedError

        try:
            payload = _capture_real(args)
        except CaptureRejectedError as exc:
            print(f"Captura rejeitada, nada foi salvo: {exc}", file=sys.stderr)
            return 1
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 2
        except KeyboardInterrupt:
            print("Captura cancelada, nada foi salvo.", file=sys.stderr)
            return 130

    errors = validate_payload(payload, schema_path=schema_path)
    if errors:
        print(f"Erro interno: payload gerado não passou no schema ({len(errors)} erro(s)):", file=sys.stderr)
        for msg in errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.synthetic:
        _print_summary(payload)
    print(f"Salvo e validado: {out_path}")
    if payload["quality"]["status"] == "retry":
        reasons = ", ".join(w for w in payload["quality"]["warnings"] if w != "UNCALIBRATED")
        print(f"Repita a captura: qualidade insuficiente ({reasons}).", file=sys.stderr)
        return 3
    if "HIGH_TEMPORAL_DISPERSION" in payload["quality"]["warnings"]:
        print("Houve movimento durante a captura; considere repetir.", file=sys.stderr)
    return 0


def _read_captures(files: Sequence[str], schema_path: pathlib.Path | None) -> dict[str, dict[str, Any]] | None:
    """Lê e valida tudo antes do login. Devolve `None` se algum arquivo não servir."""
    captures: dict[str, dict[str, Any]] = {}
    failed = False
    for file in files:
        try:
            payload = json.loads(pathlib.Path(file).read_text(encoding="utf-8"))
            errors = validate_payload(payload, schema_path)
        except OSError:
            errors = ["não foi possível ler o arquivo"]
        except ValueError:
            errors = ["não é um JSON válido"]
        if errors:
            failed = True
            print(f"{file}: {errors[0]}", file=sys.stderr)
        else:
            captures[file] = payload
    return None if failed else captures


def _cmd_upload(args: argparse.Namespace) -> int:
    url = os.environ.get("AXIORA_URL", "")
    key = os.environ.get("AXIORA_KEY", "")
    if not url or not key:
        print("Erro: defina AXIORA_URL e AXIORA_KEY (veja 'Send to your account' no README).", file=sys.stderr)
        return 2
    captures = _read_captures(args.files, pathlib.Path(args.schema) if args.schema else None)
    if captures is None:
        print("Nada foi enviado.", file=sys.stderr)
        return 1

    refused = 0
    try:
        client = uploader.PlatformClient(url, key, uploader._send)
        target = None if args.new else uploader.parse_assessment_id(args.assessment)
        email = args.email or input("E-mail da conta: ").strip()
        session = client.sign_in(email, getpass.getpass("Senha (não aparece nem é salva): "))
        try:
            target = target or client.create_assessment(session, args.new)
            for file, payload in captures.items():
                try:
                    added = client.upload(session, target, payload)
                    print(f"{file}: {'enviada' if added else 'já estava lá'}")
                except uploader.UploadError as exc:
                    refused += 1
                    print(f"{file}: {exc}", file=sys.stderr)
        finally:
            client.sign_out(session)
    except uploader.UploadError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    except (KeyboardInterrupt, EOFError):
        print("Envio interrompido.", file=sys.stderr)
        return 130
    print(f"Avaliação: {target}")
    return 1 if refused else 0


def _label(text: str) -> str:
    value = text.strip()
    if not 1 <= len(value) <= 120:
        raise argparse.ArgumentTypeError("use de 1 a 120 caracteres")
    return value


def _duration(text: str) -> float:
    value = float(text)
    if not MIN_WEBCAM_DURATION_S <= value <= MAX_WEBCAM_DURATION_S:
        raise argparse.ArgumentTypeError(
            f"use de {MIN_WEBCAM_DURATION_S:g} a {MAX_WEBCAM_DURATION_S:g} segundos"
        )
    return value


def _non_negative_int(text: str) -> int:
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("use um inteiro maior ou igual a zero")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="posturalab",
        description="CLI local do PosturaLab v2.0 (captura, validação e envio).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Valida um JSON contra AssessmentView v1.")
    p_val.add_argument("file", help="Caminho do arquivo JSON.")
    p_val.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_val.set_defaults(func=_cmd_validate)

    p_cap = sub.add_parser("capture", help="Executa captura offline e exporta JSON validado.")
    p_cap.add_argument("--view", choices=["frontal", "lateral_left", "lateral_right"], required=True)
    p_cap.add_argument("--out", required=True, help="Caminho de saída do JSON validado.")
    origin = p_cap.add_mutually_exclusive_group(required=True)
    origin.add_argument("--synthetic", action="store_true", help="Gera payload sintético (sem câmera/modelo).")
    origin.add_argument("--image", default=None, help="Caminho de imagem local.")
    origin.add_argument("--webcam", action="store_true", help="Captura uma janela estática da webcam.")
    p_cap.add_argument("--model", default=None, help="Modelo MediaPipe Pose Landmarker (.task).")
    p_cap.add_argument("--person-model", default=None, help="Modelo MediaPipe Object Detector (.tflite), usado para recusar mais de uma pessoa.")
    p_cap.add_argument("--camera-index", type=_non_negative_int, default=0, help="Índice da webcam (padrão: 0).")
    p_cap.add_argument("--duration", type=_duration, default=5.0, help="Duração em segundos, incluindo 1 s inicial descartado (padrão: 5).")
    p_cap.add_argument("--delay", type=_non_negative_int, default=5, help="Contagem regressiva em segundos antes da captura (padrão: 5).")
    p_cap.add_argument("--mirrored", action="store_true", help="Informa que a imagem ou a câmera já entrega a cena espelhada.")
    p_cap.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_cap.set_defaults(func=_cmd_capture)

    p_up = sub.add_parser("upload", help="Envia capturas para a sua conta. A senha é pedida no terminal.")
    p_up.add_argument("files", nargs="+", help="Arquivos JSON gerados por `capture`.")
    target = p_up.add_mutually_exclusive_group(required=True)
    target.add_argument("--new", type=_label, metavar="NOME", help="Cria uma avaliação com este nome. Prefira um código.")
    target.add_argument("--assessment", metavar="ENDEREÇO", help="Endereço ou código de uma avaliação que já existe.")
    p_up.add_argument("--email", default=None, help="E-mail da conta (se faltar, é pedido).")
    p_up.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_up.set_defaults(func=_cmd_upload)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
