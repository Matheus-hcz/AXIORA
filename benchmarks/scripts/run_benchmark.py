"""Tempo de processamento e cobertura das medidas (PL-18 / PL-21).

Com imagens, mede o caminho real: detector de pessoas, pose, agregação e medidas.
Carregar o modelo e ler o arquivo ficam fora do tempo.

    python benchmarks/scripts/run_benchmark.py --images pasta --view frontal

Sem imagens, mede só o motor geométrico com pontos sintéticos:

    python benchmarks/scripts/run_benchmark.py --view frontal

Só agregados saem daqui: nenhum nome de arquivo, ponto ou imagem. Os números valem para o
computador em que rodaram e não dizem nada sobre o erro das medidas.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import platform
import statistics
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from posturalab import models
from posturalab.cli import ENGINE_VERSION, build_synthetic_payload

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


@dataclass(frozen=True)
class BenchmarkSummary:
    target: str
    view_type: str
    n_inputs: int
    n_accepted: int
    n_retry: int
    n_rejected: int
    repeats: int
    median_ms: float
    p95_ms: float
    inputs_per_second: float
    # Medidas com status `valid` sobre todas as esperadas; `None` se nada foi medido.
    valid_coverage: float | None
    low_quality_share: float | None


def percentile(values: Sequence[float], q: float) -> float:
    """Percentil pelo método do posto mais próximo: sempre um tempo observado."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def run_benchmark(
    target: str,
    view_type: str,
    inputs: Sequence[Any],
    process: Callable[[Any], dict[str, Any] | None],
    repeats: int = 5,
) -> BenchmarkSummary:
    """`process` devolve o payload, ou `None` quando a captura é rejeitada."""
    if not inputs or repeats < 1:
        raise ValueError("É preciso ao menos uma entrada e uma repetição.")

    process(inputs[0])  # aquecimento, fora da conta
    times: list[float] = []
    statuses: list[str] = []
    metrics: list[str] = []
    for item in inputs:
        for repeat in range(repeats):
            start = time.perf_counter()
            payload = process(item)
            times.append((time.perf_counter() - start) * 1000)
            if repeat == 0:
                statuses.append(payload["quality"]["status"] if payload else "rejected")
                metrics += [m["status"] for m in payload["metrics"]] if payload else []

    mean = statistics.fmean(times)
    return BenchmarkSummary(
        target=target,
        view_type=view_type,
        n_inputs=len(inputs),
        n_accepted=statuses.count("accepted"),
        n_retry=statuses.count("retry"),
        n_rejected=statuses.count("rejected"),
        repeats=repeats,
        median_ms=round(statistics.median(times), 3),
        p95_ms=round(percentile(times, 0.95), 3),
        inputs_per_second=round(1000 / mean, 2) if mean else 0.0,
        valid_coverage=round(metrics.count("valid") / len(metrics), 4) if metrics else None,
        low_quality_share=round(metrics.count("low_quality") / len(metrics), 4) if metrics else None,
    )


def _share(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def format_markdown(s: BenchmarkSummary) -> str:
    machine = f"{platform.system()} {platform.machine()}, Python {platform.python_version()}"
    columns = {
        "Vista": s.view_type,
        "Entradas": s.n_inputs,
        "Aceitas": s.n_accepted,
        "Refazer": s.n_retry,
        "Rejeitadas": s.n_rejected,
        "Repetições": s.repeats,
        "Mediana (ms)": f"{s.median_ms:.3f}",
        "p95 (ms)": f"{s.p95_ms:.3f}",
        "Por segundo": f"{s.inputs_per_second:.2f}",
        "Válidas": _share(s.valid_coverage),
        "Baixa qualidade": _share(s.low_quality_share),
    }
    rows = (columns, ["---"] * len(columns), map(str, columns.values()))
    table = "\n".join(f"| {' | '.join(row)} |" for row in rows)
    return f"**{s.target}** · motor {ENGINE_VERSION} · {machine}\n\n{table}"


def _benchmark_images(args: argparse.Namespace) -> BenchmarkSummary:
    from dataclasses import replace

    from posturalab.capture.sources import load_image_rgb
    from posturalab.detectors.mediapipe_adapter import (
        CaptureRejectedError,
        MediaPipePersonDetector,
        MediaPipePoseAdapter,
        build_assessment_payload,
    )

    for flag, path in (("--model", args.model), ("--person-model", args.person_model)):
        if not path or not pathlib.Path(path).is_file():
            raise FileNotFoundError(f"informe um arquivo de modelo em {flag}.")
    folder = pathlib.Path(args.images)
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
    if not files:
        raise FileNotFoundError("a pasta não tem imagens JPG ou PNG.")
    images = [load_image_rgb(str(p))[0] for p in files]

    pose = MediaPipePoseAdapter(model_path=args.model, running_mode="IMAGE")
    people = MediaPipePersonDetector(model_path=args.person_model)

    def process(rgb: Any) -> dict[str, Any] | None:
        frame = replace(pose.estimate(rgb, 0), person_count=people.count(rgb))
        try:
            return build_assessment_payload([frame], args.view, "image_file", engine_version=ENGINE_VERSION)
        except CaptureRejectedError:
            return None

    try:
        pose.load()
        people.load()
        return run_benchmark("Imagem completa (MediaPipe)", args.view, images, process, args.repeats)
    finally:
        pose.close()
        people.close()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tempo de processamento e cobertura das medidas.")
    parser.add_argument("--view", choices=["frontal", "lateral_left", "lateral_right"], required=True)
    parser.add_argument("--images", help="Pasta com imagens locais. Sem ela, mede só o motor geométrico.")
    parser.add_argument("--model", default=str(models.MODELS_DIR / models.POSE.filename), help="Modelo MediaPipe Pose Landmarker (.task).")
    parser.add_argument("--person-model", default=str(models.MODELS_DIR / models.PERSON.filename), help="Modelo MediaPipe Object Detector (.tflite).")
    parser.add_argument("--repeats", type=int, default=5, help="Repetições por entrada (padrão: 5).")
    parser.add_argument("--json", action="store_true", help="Sai em JSON em vez de tabela.")
    args = parser.parse_args(argv)
    try:
        if args.images:
            summary = _benchmark_images(args)
        else:
            summary = run_benchmark(
                "Só o motor geométrico (pontos sintéticos)",
                args.view,
                list(range(200)),
                lambda _: build_synthetic_payload(args.view),
                args.repeats,
            )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(asdict(summary), indent=2, ensure_ascii=False) if args.json else format_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
