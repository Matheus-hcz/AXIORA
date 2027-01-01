"""Calibração espacial 2D para o PosturaLab v2.0 (PL-08).

Converte comprimentos em pixels para centímetros no plano de interesse,
respeitando integralmente o contrato `contracts/assessment-view.v1.schema.json`:
- Modo A (`uncalibrated`): `method="none"`, campos numéricos `null` + `UNCALIBRATED`.
- Modo B (`calibrate_from_reference_object`): `method="reference_object"`,
  usando segmento rígido de comprimento físico conhecido no plano da câmera.
- Modo C (`calibrate_from_reported_height`): `method="reported_height"`,
  fallback pela estatura declarada em pé (menor precisão que Modo B).

Em qualquer falha geométrica ou valor inválido, degrada explicitamente para
`method="none"` com campos `null` e aviso `CALIBRATION_FAILED` (nunca inventa escala).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

MIN_REFERENCE_PX = 20.0
MIN_HEIGHT_CM = 50.0
MAX_HEIGHT_CM = 250.0
MIN_REFERENCE_CM = 5.0
MAX_REFERENCE_CM = 300.0


@dataclass(frozen=True)
class CalibrationOutput:
    method: str
    scale_cm_per_px: float | None
    reference_length_cm: float | None
    reference_length_px: float | None
    warnings: tuple[str, ...]

    def to_contract_dict(self) -> dict[str, Any]:
        """Retorna exatamente o objeto `calibration` esperado pelo schema v1."""
        return {
            "method": self.method,
            "scale_cm_per_px": self.scale_cm_per_px,
            "reference_length_cm": self.reference_length_cm,
            "reference_length_px": self.reference_length_px,
        }


def uncalibrated(extra_warnings: tuple[str, ...] = ()) -> CalibrationOutput:
    """Modo A: sem calibração métrica (apenas ângulos e razões adimensionais)."""
    warnings = tuple(dict.fromkeys(("UNCALIBRATED", *extra_warnings)))
    return CalibrationOutput(
        method="none",
        scale_cm_per_px=None,
        reference_length_cm=None,
        reference_length_px=None,
        warnings=warnings,
    )


def _pixel_distance(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def calibrate_from_reference_object(
    point_a_px: tuple[float, float],
    point_b_px: tuple[float, float],
    reference_length_cm: float,
    *,
    min_reference_px: float = MIN_REFERENCE_PX,
) -> CalibrationOutput:
    """Modo B: calibração por objeto de referência no mesmo plano do participante."""
    if not (math.isfinite(reference_length_cm) and MIN_REFERENCE_CM <= reference_length_cm <= MAX_REFERENCE_CM):
        return uncalibrated(("CALIBRATION_FAILED",))

    dist_px = _pixel_distance(point_a_px, point_b_px)
    if not math.isfinite(dist_px) or dist_px < min_reference_px:
        return uncalibrated(("CALIBRATION_FAILED",))

    scale = reference_length_cm / dist_px
    if not math.isfinite(scale) or scale <= 0.0:
        return uncalibrated(("CALIBRATION_FAILED",))

    return CalibrationOutput(
        method="reference_object",
        scale_cm_per_px=round(scale, 6),
        reference_length_cm=round(reference_length_cm, 3),
        reference_length_px=round(dist_px, 3),
        warnings=(),
    )


def calibrate_from_reported_height(
    top_y_px: float,
    bottom_y_px: float,
    reported_height_cm: float,
    *,
    min_height_px: float = 100.0,
) -> CalibrationOutput:
    """Modo C: fallback pela estatura declarada (extensão vertical cabeça–apoio).

    Recomenda-se registrar nas notas experimentais que este modo tem menor
    exatidão que `reference_object` (variação de postura, calçado e vértice craniano).
    """
    if not (math.isfinite(reported_height_cm) and MIN_HEIGHT_CM <= reported_height_cm <= MAX_HEIGHT_CM):
        return uncalibrated(("CALIBRATION_FAILED",))

    span_px = abs(bottom_y_px - top_y_px)
    if not math.isfinite(span_px) or span_px < min_height_px:
        return uncalibrated(("CALIBRATION_FAILED",))

    scale = reported_height_cm / span_px
    if not math.isfinite(scale) or scale <= 0.0:
        return uncalibrated(("CALIBRATION_FAILED",))

    return CalibrationOutput(
        method="reported_height",
        scale_cm_per_px=round(scale, 6),
        reference_length_cm=round(reported_height_cm, 3),
        reference_length_px=round(span_px, 3),
        warnings=(),
    )
