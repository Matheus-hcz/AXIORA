"""CLI local do PosturaLab v2.0 (PL-11, PL-13).

Subcomandos:
- `posturalab validate <arquivo.json> [--schema <schema.json>]`
  Valida um payload `AssessmentView v1` contra o JSON Schema Draft 2020-12.
- `posturalab models`
  Baixa os dois modelos oficiais do MediaPipe para `models/`.
- `posturalab capture --synthetic --view <vista>`
  Gera um JSON sintético válido sem câmera nem modelo `.task` (útil para CI/onboarding).
- `posturalab capture --webcam --view <vista> [--reference-cm <tamanho>]`
  Mede uma janela estática da webcam.
- `posturalab capture --image <img.jpg> --view <vista> [--reference-cm <tamanho>]`
  Mede uma imagem local.
- `posturalab export <pasta> --out <arquivo.csv>`
  Junta as capturas de uma pasta em um CSV, sem enviar nada.
- `posturalab upload <arquivo.json>... (--new <nome> | --assessment <endereço>)`
  Envia capturas para a sua conta. Só `models` e `upload` usam a internet.

Nenhuma mídia é gravada ou enviada. Códigos de saída de `capture`: 0 aceita; 1 rejeitada
(nada é salvo); 2 erro de uso, câmera ou arquivo; 3 salva, mas precisa ser repetida; 130 cancelada.
"""

from __future__ import annotations

import argparse
import contextlib
import getpass
import glob
import json
import math
import os
import pathlib
import sys
import uuid
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Any

from posturalab import models
from posturalab.calibration import reference_picker, scale_calibration
from posturalab.capture.sources import capture_webcam_frames, load_image_rgb
from posturalab.integration import csv_export, uploader
from posturalab.metrics.metrics_engine import Calibration, Landmark, ViewType, compute_metrics

ENGINE_VERSION = version("posturalab-analyzer")

# Janela do protocolo: 3–5 s, descartando 1 s inicial de acomodação (validation-protocol.md, §2.3)
WEBCAM_SETTLE_MS = 1000
MIN_WEBCAM_DURATION_S = 3.0
MAX_WEBCAM_DURATION_S = 30.0

# Abaixo disso, cada pixel de erro no clique pesa mais de 1% na escala.
SHORT_REFERENCE_PX = 100.0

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


def _open_preview(args: argparse.Namespace) -> Any:
    from posturalab.capture import preview

    if args.no_preview or not preview.has_display():
        return None
    try:
        return preview.Preview(args.view, args.mirrored)
    except RuntimeError as exc:
        print(f"Sem prévia: {exc}", file=sys.stderr)
        return None


def _measure_webcam(args: argparse.Namespace, estimate: Any) -> tuple[list[Any], Any]:
    """Conta o tempo e mede com a câmera já aberta. Devolve os frames medidos e a última imagem."""
    window = _open_preview(args)
    frames: list[Any] = []
    last_rgb = None
    announced = None
    try:
        # `mirrored` descreve a imagem recebida; não inverter de novo aqui.
        source = capture_webcam_frames(
            camera_index=args.camera_index, duration_s=args.delay + args.duration
        )
        with contextlib.closing(source):
            for timestamp_ms, rgb, _, _ in source:
                left = max(0, math.ceil(args.delay - timestamp_ms / 1000))
                if left != announced:
                    announced = left
                    print(f"Posicione-se: {left}..." if left else "\aCapturando: fique parado.", flush=True)
                if left and window is None:
                    continue
                frame = estimate(rgb, timestamp_ms)
                if not left:
                    frames.append(frame)
                    last_rgb = rgb
                if window is not None and not window.show(rgb, frame, left):
                    raise KeyboardInterrupt
    finally:
        if window is not None:
            window.close()
    print("\aCaptura encerrada.", flush=True)
    return frames, last_rgb


def _calibrate(args: argparse.Namespace, frame_rgb: Any) -> scale_calibration.CalibrationOutput:
    points = args.reference_points
    if points is None:
        print("Clique nas duas pontas da referência. Enter confirma; Esc segue sem calibrar.", flush=True)
        points = reference_picker.pick_reference_points(frame_rgb)
    if points is None:
        return scale_calibration.uncalibrated(("CALIBRATION_FAILED",))
    result = scale_calibration.calibrate_from_reference_object(*points, args.reference_cm)
    length_px = result.reference_length_px
    if length_px is not None and length_px < SHORT_REFERENCE_PX:
        print(
            f"Referência curta na imagem ({length_px:.0f} px): errar 1 px em uma ponta muda a escala em "
            f"{100 / length_px:.1f}%. Prefira um objeto maior.",
            file=sys.stderr,
        )
    return result


def _capture_real(args: argparse.Namespace) -> dict[str, Any]:
    """Processa imagem ou webcam em memória e devolve o payload."""
    from posturalab.detectors.mediapipe_adapter import (
        MediaPipePersonDetector,
        MediaPipePoseAdapter,
        build_assessment_payload,
    )

    for path in (args.model, args.person_model):
        if not pathlib.Path(path).is_file():
            raise FileNotFoundError(f"modelo não encontrado: {path}. Rode `posturalab models`.")
    if args.reference_points is not None and args.reference_cm is None:
        raise ValueError("--reference-points precisa de --reference-cm.")
    if args.reference_cm is not None and args.reference_points is None:
        reference_picker.require_display()

    # Modo IMAGE: cada frame é independente, sem a suavização nativa do MediaPipe.
    pose = MediaPipePoseAdapter(model_path=args.model, running_mode="IMAGE")
    people = MediaPipePersonDetector(model_path=args.person_model)
    try:
        pose.load()
        people.load()

        def estimate(rgb: Any, timestamp_ms: int) -> Any:
            return replace(pose.estimate(rgb, timestamp_ms), person_count=people.count(rgb))

        if args.webcam:
            frames, last_rgb = _measure_webcam(args, estimate)
        else:
            last_rgb = load_image_rgb(args.image)[0]
            frames = [estimate(last_rgb, 0)]
    finally:
        pose.close()
        people.close()

    def build(calibration: Calibration | None = None) -> dict[str, Any]:
        return build_assessment_payload(
            frames=frames,
            view_type=args.view,
            source="webcam" if args.webcam else "image_file",
            mirrored=args.mirrored,
            calibration=calibration,
            drop_initial_ms=WEBCAM_SETTLE_MS if args.webcam else 0,
            engine_version=ENGINE_VERSION,
        )

    payload = build()  # recusa a captura ruim antes de pedir os cliques
    if args.reference_cm is None:
        return payload
    result = _calibrate(args, last_rgb)
    if result.method == "none":
        payload["quality"]["warnings"].append("CALIBRATION_FAILED")
        return payload
    print(f"Escala: {result.scale_cm_per_px:.3f} cm por pixel")
    return build(Calibration(**result.to_contract_dict()))


def _cmd_capture(args: argparse.Namespace) -> int:
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    name = f"{args.view.replace('_', '-')}-{stamp}.json"
    out_path = pathlib.Path(args.out) if args.out else pathlib.Path("local-output") / name
    if out_path.exists():
        print(f"Erro: {out_path} já existe. Escolha outro nome em --out.", file=sys.stderr)
        return 2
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
    if "CALIBRATION_FAILED" in payload["quality"]["warnings"]:
        print("Sem calibração: as medidas em cm ficaram indisponíveis.", file=sys.stderr)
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


def _cmd_export(args: argparse.Namespace) -> int:
    folder, out_path = pathlib.Path(args.folder), pathlib.Path(args.out)
    if out_path.exists():
        print(f"Erro: {out_path} já existe. Escolha outro nome em --out.", file=sys.stderr)
        return 2
    files = sorted(str(p) for p in folder.rglob("*.json"))
    if not files:
        print(f"Erro: nenhum arquivo .json em {folder}.", file=sys.stderr)
        return 2
    captures = _read_captures(files, pathlib.Path(args.schema) if args.schema else None)
    if captures is None:
        print("Nada foi exportado. Corrija ou tire esses arquivos da pasta.", file=sys.stderr)
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("x", encoding="utf-8", newline="") as out:
        csv_export.write_csv(out, ((pathlib.Path(f).parent.name, p) for f, p in captures.items()))
    print(f"{len(captures)} captura(s) em {out_path}")
    return 0


def _cmd_upload(args: argparse.Namespace) -> int:
    url = args.url or os.environ.get("AXIORA_URL", "")
    key = args.key or os.environ.get("AXIORA_KEY", "")
    if not url or not key:
        print("Erro: faltam --url e --key. O site mostra o comando pronto em cada avaliação.", file=sys.stderr)
        return 2
    # No Windows, o terminal não expande `*.json`.
    files = [f for item in args.files for f in (sorted(glob.glob(item)) or [item])]
    captures = _read_captures(files, pathlib.Path(args.schema) if args.schema else None)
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


def _cmd_models(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.dir)
    try:
        for model in (models.POSE, models.PERSON):
            new = models.download(model, folder)
            print(f"{folder / model.filename}: {'baixado e conferido' if new else 'já estava lá'}")
    except (OSError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    return 0


def _reference_cm(text: str) -> float:
    value = float(text.replace(",", "."))
    low, high = scale_calibration.MIN_REFERENCE_CM, scale_calibration.MAX_REFERENCE_CM
    if not low <= value <= high:
        raise argparse.ArgumentTypeError(f"use de {low:g} a {high:g} cm")
    return value


def _reference_points(text: str) -> tuple[tuple[float, float], tuple[float, float]]:
    values = [float(v) for v in text.split(",")]
    if len(values) != 4 or not all(0 <= v <= 16384 for v in values):
        raise argparse.ArgumentTypeError("use x1,y1,x2,y2 em pixels da imagem")
    return (values[0], values[1]), (values[2], values[3])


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
    p_cap.add_argument("--out", default=None, help="Arquivo de saída, que não pode existir (padrão: local-output/<vista>-<data>.json).")
    origin = p_cap.add_mutually_exclusive_group(required=True)
    origin.add_argument("--synthetic", action="store_true", help="Gera payload sintético (sem câmera/modelo).")
    origin.add_argument("--image", default=None, help="Caminho de imagem local.")
    origin.add_argument("--webcam", action="store_true", help="Captura uma janela estática da webcam.")
    p_cap.add_argument("--model", default=str(models.MODELS_DIR / models.POSE.filename), help="Modelo MediaPipe Pose Landmarker (padrão: %(default)s).")
    p_cap.add_argument("--person-model", default=str(models.MODELS_DIR / models.PERSON.filename), help="Modelo MediaPipe Object Detector, usado para recusar mais de uma pessoa (padrão: %(default)s).")
    p_cap.add_argument("--reference-cm", type=_reference_cm, default=None, metavar="CM", help="Tamanho real de um objeto reto no mesmo plano do corpo. Abre uma janela para clicar nas pontas.")
    p_cap.add_argument("--reference-points", type=_reference_points, default=None, metavar="X1,Y1,X2,Y2", help="Pontas da referência em pixels, no lugar dos cliques.")
    p_cap.add_argument("--camera-index", type=_non_negative_int, default=0, help="Índice da webcam (padrão: 0).")
    p_cap.add_argument("--duration", type=_duration, default=5.0, help="Duração em segundos, incluindo 1 s inicial descartado (padrão: 5).")
    p_cap.add_argument("--delay", type=_non_negative_int, default=5, help="Contagem regressiva em segundos antes da captura (padrão: 5).")
    p_cap.add_argument("--no-preview", action="store_true", help="Não abre a janela com a câmera e o esqueleto.")
    p_cap.add_argument("--mirrored", action="store_true", help="Informa que a imagem ou a câmera já entrega a cena espelhada.")
    p_cap.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_cap.set_defaults(func=_cmd_capture)

    p_models = sub.add_parser("models", help="Baixa e confere os modelos oficiais do MediaPipe.")
    p_models.add_argument("--dir", default=str(models.MODELS_DIR), help="Pasta de destino (padrão: %(default)s).")
    p_models.set_defaults(func=_cmd_models)

    p_exp = sub.add_parser("export", help="Junta as capturas de uma pasta em um CSV, sem enviar nada.")
    p_exp.add_argument("folder", help="Pasta com os JSON. O nome da subpasta vira o rótulo de cada captura.")
    p_exp.add_argument("--out", required=True, help="CSV de saída, que não pode existir.")
    p_exp.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_exp.set_defaults(func=_cmd_export)

    p_up = sub.add_parser("upload", help="Envia capturas para a sua conta. A senha é pedida no terminal.")
    p_up.add_argument("files", nargs="+", help="Arquivos JSON gerados por `capture`.")
    target = p_up.add_mutually_exclusive_group(required=True)
    target.add_argument("--new", type=_label, metavar="NOME", help="Cria uma avaliação com este nome. Prefira um código.")
    target.add_argument("--assessment", metavar="ENDEREÇO", help="Endereço ou código de uma avaliação que já existe.")
    p_up.add_argument("--email", default=None, help="E-mail da conta (se faltar, é pedido).")
    p_up.add_argument("--url", default=None, help="Endereço do servidor (ou variável AXIORA_URL).")
    p_up.add_argument("--key", default=None, help="Chave pública do servidor (ou variável AXIORA_KEY).")
    p_up.add_argument("--schema", default=None, help="Caminho alternativo do JSON Schema.")
    p_up.set_defaults(func=_cmd_upload)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
