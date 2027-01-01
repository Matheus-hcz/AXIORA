"""Relatório de repetibilidade entre capturas independentes (PL-18, etapa V3).

Uso, com as capturas de uma pessoa em uma pasta:

    python benchmarks/scripts/repeatability_report.py local-output/piloto

Para várias pessoas, use uma subpasta por pessoa. O desvio-padrão (SD) é sempre
calculado dentro de cada pessoa e depois combinado; diferenças entre pessoas não entram.

Só capturas `accepted` entram no cálculo; as demais são contadas no relatório. Métricas
`low_quality` entram, para não selecionar apenas os melhores ensaios.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from stats_validation import t_critical_95

from posturalab.cli import validate_payload

TARGET_SD_DEG = 2.0  # docs/validation-protocol.md, §6


@dataclass(frozen=True)
class Capture:
    subject: str
    path: pathlib.Path
    payload: Mapping[str, Any]


@dataclass(frozen=True)
class MetricRepeatability:
    view_type: str
    metric_id: str
    side: str
    unit: str
    n_subjects: int
    n_captures: int
    n_low_quality: int
    mean: float
    sd: float
    sd_upper_95: float
    mdc_95: float
    verdict: str | None  # None para `cm`: a meta do protocolo é angular


def chi2_quantile(p: float, df: int) -> float:
    """Quantil da qui-quadrado, por bisseção da série da gama incompleta inferior."""

    def cdf(x: float) -> float:
        a, half = df / 2.0, x / 2.0
        term = total = 1.0
        n = 0
        while term > total * 1e-15:
            n += 1
            term *= half / (a + n)
            total += term
        return total * math.exp(a * math.log(half) - half - math.lgamma(a + 1.0))

    low, high = 0.0, df + 20.0 * math.sqrt(2.0 * df)
    for _ in range(100):
        middle = (low + high) / 2.0
        if cdf(middle) < p:
            low = middle
        else:
            high = middle
    return (low + high) / 2.0


def load_captures(root: pathlib.Path) -> list[Capture]:
    """Lê e valida os JSONs; a pasta relativa a `root` identifica a pessoa."""
    captures: list[Capture] = []
    seen: dict[str, pathlib.Path] = {}
    for path in sorted(root.rglob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"{path}: não é um JSON válido ({exc})") from exc
        errors = validate_payload(payload)
        if errors:
            raise ValueError(f"{path}: fora do contrato AssessmentView v1 ({errors[0]})")
        capture_id = payload["client_capture_id"].lower()
        if capture_id in seen:
            raise ValueError(f"{path}: mesma captura de {seen[capture_id]}; remova a cópia")
        seen[capture_id] = path
        captures.append(Capture(path.parent.relative_to(root).as_posix(), path, payload))
    if not captures:
        raise ValueError(f"nenhum arquivo .json em {root}")
    return captures


def condition_warnings(captures: Iterable[Capture]) -> list[str]:
    """Aponta condições que mudaram entre capturas da mesma vista."""
    conditions: dict[tuple[str, str], set[str]] = defaultdict(set)
    for capture in captures:
        p = capture.payload
        fields = {
            "origem": p["source"],
            "resolução": f"{p['image']['width_px']}x{p['image']['height_px']}",
            "espelhamento": p["image"]["mirrored"],
            "modelo": "/".join(p["detector"][k] for k in ("name", "model_variant", "model_version")),
            "versão do analisador": p["detector"]["engine_version"],
            "protocolo": p["protocol_version"],
            "calibração": p["calibration"]["method"],
        }
        for name, value in fields.items():
            conditions[(p["view_type"], name)].add(str(value))
    return [
        f"{view}: {name} mudou entre capturas ({', '.join(sorted(values))})"
        for (view, name), values in conditions.items()
        if len(values) > 1
    ]


def analyze(
    captures: Iterable[Capture], target_deg: float = TARGET_SD_DEG
) -> list[MetricRepeatability]:
    """SD entre capturas por métrica; ignora métricas sem nenhuma pessoa com 2 capturas."""
    groups: dict[tuple[str, str, str, str], dict[str, list[Mapping[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for capture in captures:
        if capture.payload["quality"]["status"] != "accepted":
            continue
        view = capture.payload["view_type"]
        for metric in capture.payload["metrics"]:
            if metric["value"] is not None:
                key = (view, metric["id"], metric["side"], metric["unit"])
                groups[key][capture.subject].append(metric)

    results = []
    for (view, metric_id, side, unit), by_subject in groups.items():
        repeated = [metrics for metrics in by_subject.values() if len(metrics) >= 2]
        if not repeated:
            continue
        values = [[m["value"] for m in metrics] for metrics in repeated]
        df = sum(len(v) - 1 for v in values)
        sum_squares = sum(statistics.variance(v) * (len(v) - 1) for v in values)
        sd = math.sqrt(sum_squares / df)
        # Limite superior unilateral de 95% do SD verdadeiro
        sd_upper = math.sqrt(sum_squares / chi2_quantile(0.05, df))
        verdict = None
        if unit == "deg":
            if sd > target_deg:
                verdict = "acima"
            else:
                verdict = "confirmada" if sd_upper <= target_deg else "provável"
        results.append(
            MetricRepeatability(
                view_type=view,
                metric_id=metric_id,
                side=side,
                unit=unit,
                n_subjects=len(values),
                n_captures=sum(len(v) for v in values),
                n_low_quality=sum(m["status"] == "low_quality" for ms in repeated for m in ms),
                mean=round(statistics.fmean(x for v in values for x in v), 2),
                sd=round(sd, 3),
                sd_upper_95=round(sd_upper, 3),
                mdc_95=round(t_critical_95(df) * math.sqrt(2.0) * sd, 3),
                verdict=verdict,
            )
        )
    return results


def format_report(
    captures: Sequence[Capture], results: Sequence[MetricRepeatability], target_deg: float
) -> str:
    statuses = Counter(c.payload["quality"]["status"] for c in captures)
    lines = [
        f"Capturas lidas: {len(captures)} ("
        + ", ".join(f"{count} {status}" for status, count in sorted(statuses.items()))
        + f") · pessoas: {len({c.subject for c in captures})}",
        "Capturas rejeitadas pela CLI não geram arquivo: anote-as à parte.",
    ]
    if any(c.payload["source"] == "synthetic_fixture" for c in captures):
        lines.append("AVISO: há dados sintéticos; o resultado não descreve o sistema real.")
    lines += [f"AVISO: {warning}" for warning in condition_warnings(captures)]

    view = None
    for r in results:
        if r.view_type != view:
            view = r.view_type
            lines += ["", view, f"  {'métrica':<30}{'n':>3}{'média':>9}{'SD':>7}{'SD máx*':>9}{'MDC95':>8}  meta"]
        name = r.metric_id if r.side == "none" else f"{r.metric_id} ({r.side})"
        flag = f" [{r.n_low_quality} low_quality]" if r.n_low_quality else ""
        lines.append(
            f"  {name:<30}{r.n_captures:>3}{r.mean:>9.2f}{r.sd:>7.2f}{r.sd_upper_95:>9.2f}"
            f"{r.mdc_95:>8.2f}  {r.verdict or '—'}{flag}"
        )
    lines += [
        "",
        f"Meta: SD <= {target_deg:g} graus entre capturas independentes.",
        "  confirmada = até o SD máx* cumpre a meta · provável = o SD cumpre, mas faltam capturas",
        "  acima = o SD não cumpre a meta",
        "* Limite superior de 95% para o SD verdadeiro. MDC95 = menor mudança distinguível do ruído.",
        "Repetibilidade não é exatidão: um erro constante não aparece aqui.",
    ]
    return "\n".join(lines)


def _positive(text: str) -> float:
    value = float(text)
    if not (math.isfinite(value) and value > 0):
        raise argparse.ArgumentTypeError("use um número maior que zero")
    return value


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Repetibilidade entre capturas do PosturaLab.")
    parser.add_argument("folder", type=pathlib.Path, help="Pasta com os JSONs (uma subpasta por pessoa).")
    parser.add_argument("--target", type=_positive, default=TARGET_SD_DEG, help="Meta de SD em graus (padrão: 2).")
    parser.add_argument("--json", type=pathlib.Path, help="Salva os resultados agregados (fora da pasta lida).")
    args = parser.parse_args(argv)

    if args.json and args.json.resolve().is_relative_to(args.folder.resolve()):
        parser.error("--json deve ficar fora da pasta de capturas")
    try:
        captures = load_captures(args.folder)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    results = analyze(captures, args.target)
    if not results:
        print("Erro: faça ao menos 2 capturas aceitas da mesma pessoa e vista.", file=sys.stderr)
        return 1
    print(format_report(captures, results, args.target))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        data = {"target_sd_deg": args.target, "metrics": [asdict(r) for r in results]}
        args.json.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
