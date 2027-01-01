"""Comparador compatível de avaliações do PosturaLab v2.0 (PL-15).

Implementa integralmente a Seção 6 de `docs/metric-catalog.md`:
Duas capturas A (referência/anterior) e B (nova/comparada) só são comparadas
quando TODOS os critérios abaixo forem compatíveis:
1. `metric.id`
2. `metric.side`
3. `metric.unit`
4. `metric.method_version` (mesma versão principal `major`, ex.: `1.x`)
5. `view_type`
6. `protocol_version`
7. Para métricas em `cm`: ambas exigem `calibration.method != "none"`
   (com aviso explícito se os métodos de calibração diferirem).

Não calcula percentuais enganosos quando |valor_A| é próximo de zero, não
classifica variações como "melhora clínica" e, quando `mdc_95_by_metric` for
fornecido (pós `PL-18`), sinaliza `|delta| < MDC_95` como compatível com ruído.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


def _major_version(version: str) -> str:
    return version.split(".", 1)[0].strip()


def _metric_key(metric: Mapping[str, Any]) -> tuple[str, str]:
    return (str(metric.get("id", "")), str(metric.get("side", "none")))


@dataclass(frozen=True)
class MetricComparison:
    metric_id: str
    side: str
    unit: str | None
    comparable: bool
    status: str  # "compared" | "blocked" | "unavailable"
    value_a: float | None
    value_b: float | None
    delta: float | None  # value_b - value_a
    within_mdc_95: bool | None
    mdc_95_used: float | None
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class AssessmentComparison:
    view_type_a: str
    view_type_b: str
    protocol_a: str
    protocol_b: str
    compatible_capture: bool
    block_reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    metrics: tuple[MetricComparison, ...]


def compare_assessments(
    assessment_a: Mapping[str, Any],
    assessment_b: Mapping[str, Any],
    *,
    mdc_95_by_metric: Mapping[str, float] | None = None,
) -> AssessmentComparison:
    """Compara dois payloads `AssessmentView v1` (delta = B - A)."""
    view_a = str(assessment_a.get("view_type", ""))
    view_b = str(assessment_b.get("view_type", ""))
    proto_a = str(assessment_a.get("protocol_version", ""))
    proto_b = str(assessment_b.get("protocol_version", ""))

    block_reasons: list[str] = []
    global_warnings: list[str] = []

    if view_a != view_b:
        block_reasons.append("VIEW_TYPE_MISMATCH")
    if proto_a != proto_b:
        block_reasons.append("PROTOCOL_VERSION_MISMATCH")

    cal_a = assessment_a.get("calibration") or {}
    cal_b = assessment_b.get("calibration") or {}
    cal_method_a = str(cal_a.get("method", "none"))
    cal_method_b = str(cal_b.get("method", "none"))
    if cal_method_a != cal_method_b and cal_method_a != "none" and cal_method_b != "none":
        global_warnings.append("CALIBRATION_METHOD_DIFFERS")

    det_a = (assessment_a.get("detector") or {}).get("name")
    det_b = (assessment_b.get("detector") or {}).get("name")
    if det_a and det_b and det_a != det_b:
        global_warnings.append("DETECTOR_DIFFERS")

    if block_reasons:
        return AssessmentComparison(
            view_type_a=view_a,
            view_type_b=view_b,
            protocol_a=proto_a,
            protocol_b=proto_b,
            compatible_capture=False,
            block_reasons=tuple(block_reasons),
            warnings=tuple(global_warnings),
            metrics=(),
        )

    metrics_a_list: Sequence[Mapping[str, Any]] = assessment_a.get("metrics") or []
    metrics_b_list: Sequence[Mapping[str, Any]] = assessment_b.get("metrics") or []
    map_a = {_metric_key(m): m for m in metrics_a_list}
    map_b = {_metric_key(m): m for m in metrics_b_list}
    all_keys = sorted(set(map_a.keys()) | set(map_b.keys()))

    results: list[MetricComparison] = []
    mdc_map = mdc_95_by_metric or {}

    for key in all_keys:
        metric_id, side = key
        m_a = map_a.get(key)
        m_b = map_b.get(key)
        reasons: list[str] = []
        warnings: list[str] = list(global_warnings)

        if m_a is None or m_b is None:
            results.append(
                MetricComparison(
                    metric_id=metric_id,
                    side=side,
                    unit=(m_a or m_b or {}).get("unit"),
                    comparable=False,
                    status="blocked",
                    value_a=m_a.get("value") if m_a else None,
                    value_b=m_b.get("value") if m_b else None,
                    delta=None,
                    within_mdc_95=None,
                    mdc_95_used=None,
                    reasons=("METRIC_MISSING_IN_ONE_CAPTURE",),
                    warnings=tuple(warnings),
                )
            )
            continue

        unit_a = m_a.get("unit")
        unit_b = m_b.get("unit")
        if unit_a != unit_b:
            reasons.append("UNIT_MISMATCH")

        mv_a = str(m_a.get("method_version", ""))
        mv_b = str(m_b.get("method_version", ""))
        if _major_version(mv_a) != _major_version(mv_b):
            reasons.append("METHOD_VERSION_MISMATCH")

        if unit_a == "cm" and (cal_method_a == "none" or cal_method_b == "none"):
            reasons.append("CALIBRATION_REQUIRED_FOR_CM")

        if reasons:
            results.append(
                MetricComparison(
                    metric_id=metric_id,
                    side=side,
                    unit=unit_a,
                    comparable=False,
                    status="blocked",
                    value_a=m_a.get("value"),
                    value_b=m_b.get("value"),
                    delta=None,
                    within_mdc_95=None,
                    mdc_95_used=None,
                    reasons=tuple(reasons),
                    warnings=tuple(warnings),
                )
            )
            continue

        status_a = str(m_a.get("status", "unavailable"))
        status_b = str(m_b.get("status", "unavailable"))
        val_a = m_a.get("value")
        val_b = m_b.get("value")

        if status_a == "unavailable" or status_b == "unavailable" or val_a is None or val_b is None:
            results.append(
                MetricComparison(
                    metric_id=metric_id,
                    side=side,
                    unit=unit_a,
                    comparable=False,
                    status="unavailable",
                    value_a=val_a,
                    value_b=val_b,
                    delta=None,
                    within_mdc_95=None,
                    mdc_95_used=None,
                    reasons=("METRIC_UNAVAILABLE",),
                    warnings=tuple(warnings),
                )
            )
            continue

        if status_a == "low_quality" or status_b == "low_quality":
            warnings.append("LOW_QUALITY_INPUT")

        delta = round(float(val_b) - float(val_a), 4)
        mdc_val = mdc_map.get(metric_id)
        within_mdc: bool | None = None
        if mdc_val is not None:
            within_mdc = abs(delta) < float(mdc_val)
            if within_mdc:
                warnings.append("WITHIN_MDC_95")

        results.append(
            MetricComparison(
                metric_id=metric_id,
                side=side,
                unit=unit_a,
                comparable=True,
                status="compared",
                value_a=float(val_a),
                value_b=float(val_b),
                delta=delta,
                within_mdc_95=within_mdc,
                mdc_95_used=float(mdc_val) if mdc_val is not None else None,
                reasons=(),
                warnings=tuple(dict.fromkeys(warnings)),
            )
        )

    return AssessmentComparison(
        view_type_a=view_a,
        view_type_b=view_b,
        protocol_a=proto_a,
        protocol_b=proto_b,
        compatible_capture=True,
        block_reasons=(),
        warnings=tuple(dict.fromkeys(global_warnings)),
        metrics=tuple(results),
    )
