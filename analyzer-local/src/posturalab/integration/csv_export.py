"""CSV de capturas locais, com as mesmas colunas do site (`web/app/src/lib/export.ts`)."""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable, Mapping
from typing import Any, TextIO

COLUMNS = (
    "assessment_label", "assessment_id", "client_capture_id", "captured_at", "view_type",
    "protocol_version", "schema_version", "source", "detector", "model_version", "engine_version",
    "calibration_method", "capture_status", "frames_valid", "frames_total", "capture_warnings",
    "metric_id", "side", "value", "unit", "metric_status", "reason", "temporal_sd",
    "estimated_error", "method_version",
)
FORMULA = re.compile(r"\s*[=+\-@\t\r\n]")


def _cell(value: Any) -> Any:
    """Texto que planilhas leriam como fórmula recebe um apóstrofo; números passam intactos."""
    return f"'{value}" if isinstance(value, str) and FORMULA.match(value) else value


def _rows(label: str, p: Mapping[str, Any]) -> Iterable[tuple[Any, ...]]:
    detector, quality = p["detector"], p["quality"]
    for m in p["metrics"]:
        yield (
            label, p["assessment_id"], p["client_capture_id"], p["captured_at"], p["view_type"],
            p["protocol_version"], p["schema_version"], p["source"], detector["name"],
            detector["model_version"], detector["engine_version"], p["calibration"]["method"],
            quality["status"], quality["frames_valid"], quality["frames_total"],
            " ".join(quality["warnings"]), m["id"], m["side"], m["value"], m["unit"], m["status"],
            m["reason"], m["temporal_sd"], m["estimated_error"], m["method_version"],
        )


def write_csv(out: TextIO, captures: Iterable[tuple[str, Mapping[str, Any]]]) -> None:
    """Uma linha por captura, métrica e lado. Valor indisponível fica vazio, nunca zero."""
    out.write("\ufeff")
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    for label, payload in captures:
        writer.writerows([_cell(v) for v in row] for row in _rows(label, payload))
