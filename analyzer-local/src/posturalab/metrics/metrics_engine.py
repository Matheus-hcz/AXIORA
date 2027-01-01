"""Motor geométrico e de métricas estáticas do PosturaLab v2.0 (PL-06).

Implementa integralmente `docs/metric-catalog.md` (protocolo `static-1.0`)
sem depender de MediaPipe, YOLO, OpenCV UI ou Supabase.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

ViewType = Literal["frontal", "lateral_left", "lateral_right"]
SideType = Literal["none", "left", "right"]
StatusType = Literal["valid", "low_quality", "unavailable"]

METHOD_VERSION = "1.0.0"
MIN_VECTOR_LENGTH_PX = 5.0
VISIBILITY_VALID_THRESHOLD = 0.70
VISIBILITY_MIN_THRESHOLD = 0.50
TEMPORAL_SD_WARN_DEG = 2.0


@dataclass(frozen=True)
class Point2D:
    x: float
    y: float


@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    visibility: float | None = None


@dataclass(frozen=True)
class Calibration:
    method: Literal["none", "reference_object", "reported_height"] = "none"
    scale_cm_per_px: float | None = None
    reference_length_cm: float | None = None
    reference_length_px: float | None = None

    @property
    def is_valid_metric_scale(self) -> bool:
        return (
            self.method != "none"
            and self.scale_cm_per_px is not None
            and math.isfinite(self.scale_cm_per_px)
            and self.scale_cm_per_px > 0
        )


def _is_finite(value: float | None) -> bool:
    return value is not None and math.isfinite(value)


def _in_frame(lm: Landmark) -> bool:
    return _is_finite(lm.x) and _is_finite(lm.y) and 0.0 <= lm.x <= 1.0 and 0.0 <= lm.y <= 1.0


def to_cartesian_px(
    lm: Landmark,
    width_px: int,
    height_px: int,
    mirrored: bool = False,
) -> Point2D:
    """Converte coordenada normalizada [0, 1] para cartesiano em pixels (+x direita, +y cima)."""
    if width_px <= 0 or height_px <= 0:
        raise ValueError("width_px e height_px devem ser positivos.")
    x_norm = (1.0 - lm.x) if mirrored else lm.x
    return Point2D(x=x_norm * width_px, y=-(lm.y * height_px))


def midpoint(a: Point2D, b: Point2D) -> Point2D:
    return Point2D(x=(a.x + b.x) / 2.0, y=(a.y + b.y) / 2.0)


def vector_norm(ax: float, ay: float) -> float:
    return math.hypot(ax, ay)


def internal_angle_deg(a: Point2D, b: Point2D, c: Point2D) -> float | None:
    """Ângulo interno A-B-C em graus no intervalo [0, 180], ou None se degenerado."""
    ux, uy = a.x - b.x, a.y - b.y
    vx, vy = c.x - b.x, c.y - b.y
    if (
        vector_norm(ux, uy) < MIN_VECTOR_LENGTH_PX
        or vector_norm(vx, vy) < MIN_VECTOR_LENGTH_PX
    ):
        return None
    cross_abs = abs(ux * vy - uy * vx)
    dot = ux * vx + uy * vy
    return math.degrees(math.atan2(cross_abs, dot))


def _check_landmarks(
    landmarks: Mapping[str, Landmark],
    required: tuple[str, ...],
) -> tuple[bool, str | None, bool]:
    """Retorna (pode_calcular, reason_se_bloqueado, visibilidade_marginal)."""
    marginal = False
    for name in required:
        if name not in landmarks:
            return False, "OUT_OF_FRAME", False
        lm = landmarks[name]
        if not _in_frame(lm):
            return False, "OUT_OF_FRAME", False
        if lm.visibility is not None:
            if not _is_finite(lm.visibility) or not (0.0 <= lm.visibility <= 1.0):
                return False, "LOW_VISIBILITY", False
            if lm.visibility < VISIBILITY_MIN_THRESHOLD:
                return False, "LOW_VISIBILITY", False
            if lm.visibility < VISIBILITY_VALID_THRESHOLD:
                marginal = True
    return True, None, marginal


def _metric_payload(
    metric_id: str,
    side: SideType,
    unit: Literal["deg", "cm"],
    value: float | None,
    status: StatusType,
    reason: str | None = None,
    temporal_sd: float | None = None,
    estimated_error: float | None = None,
) -> dict:
    if status == "unavailable":
        return {
            "id": metric_id,
            "side": side,
            "value": None,
            "unit": unit,
            "status": "unavailable",
            "temporal_sd": None,
            "estimated_error": estimated_error,
            "reason": reason,
            "method_version": METHOD_VERSION,
        }
    assert value is not None and math.isfinite(value)
    return {
        "id": metric_id,
        "side": side,
        "value": round(value, 2),
        "unit": unit,
        "status": status,
        "temporal_sd": round(temporal_sd, 2) if temporal_sd is not None else None,
        "estimated_error": estimated_error,
        "reason": reason,
        "method_version": METHOD_VERSION,
    }


def _resolve_status(
    marginal_visibility: bool,
    temporal_sd: float | None = None,
    warning_reason: str | None = None,
) -> tuple[StatusType, str | None]:
    if temporal_sd is not None and temporal_sd > TEMPORAL_SD_WARN_DEG:
        return "low_quality", "HIGH_TEMPORAL_DISPERSION"
    if warning_reason is not None:
        return "low_quality", warning_reason
    if marginal_visibility:
        return "low_quality", "LOW_VISIBILITY"
    return "valid", None


def has_orientation_mismatch(
    view_type: ViewType,
    landmarks: Mapping[str, Landmark],
    mirrored: bool = False,
) -> bool:
    """True se nariz e orelha indicarem direção anterior oposta à da vista lateral (§1.2)."""
    if view_type == "frontal":
        return False
    nose = landmarks.get("nose")
    ear = landmarks.get("right_ear" if view_type == "lateral_right" else "left_ear")
    if nose is None or ear is None or not (_in_frame(nose) and _in_frame(ear)):
        return False
    anterior_sign = 1.0 if view_type == "lateral_right" else -1.0
    if mirrored:
        anterior_sign = -anterior_sign
    return (nose.x - ear.x) * anterior_sign < 0


def compute_metrics(
    view_type: ViewType,
    landmarks: Mapping[str, Landmark],
    width_px: int,
    height_px: int,
    mirrored: bool = False,
    calibration: Calibration | None = None,
    temporal_sds: Mapping[tuple[str, SideType], float | None] | None = None,
) -> list[dict]:
    """Calcula todas as métricas aplicáveis à vista informada conforme v1.0.0."""
    cal = calibration or Calibration()
    sds = temporal_sds or {}

    def pt(name: str) -> Point2D:
        return to_cartesian_px(landmarks[name], width_px, height_px, mirrored=mirrored)

    results: list[dict] = []

    if view_type == "frontal":
        # 1) shoulder_tilt & shoulder_height_difference
        ok, err, marg = _check_landmarks(landmarks, ("left_shoulder", "right_shoulder"))
        if not ok:
            results.append(_metric_payload("shoulder_tilt", "none", "deg", None, "unavailable", err))
            results.append(_metric_payload("shoulder_height_difference", "none", "cm", None, "unavailable", err))
        else:
            p_l, p_r = pt("left_shoulder"), pt("right_shoulder")
            dx, dy = p_l.x - p_r.x, p_l.y - p_r.y
            if vector_norm(dx, dy) < MIN_VECTOR_LENGTH_PX:
                results.append(_metric_payload("shoulder_tilt", "none", "deg", None, "unavailable", "DEGENERATE_VECTOR"))
                results.append(_metric_payload("shoulder_height_difference", "none", "cm", None, "unavailable", "DEGENERATE_VECTOR"))
            else:
                warn = "INVALID_GEOMETRY" if dx <= 0 else None
                angle = math.degrees(math.atan2(dy, dx))
                if warn is None and abs(angle) > 30.0:
                    warn = "EXTREME_VALUE"
                sd = sds.get(("shoulder_tilt", "none"))
                st, rs = _resolve_status(marg, sd, warn)
                results.append(_metric_payload("shoulder_tilt", "none", "deg", angle, st, rs, sd))

                if not cal.is_valid_metric_scale:
                    results.append(_metric_payload("shoulder_height_difference", "none", "cm", None, "unavailable", "UNCALIBRATED"))
                else:
                    assert cal.scale_cm_per_px is not None
                    sd_cm = sds.get(("shoulder_height_difference", "none"))
                    st_cm, rs_cm = _resolve_status(marg, None, warn)
                    results.append(_metric_payload("shoulder_height_difference", "none", "cm", cal.scale_cm_per_px * dy, st_cm, rs_cm, sd_cm))

        # 2) hip_line_tilt & hip_height_difference
        ok, err, marg = _check_landmarks(landmarks, ("left_hip", "right_hip"))
        if not ok:
            results.append(_metric_payload("hip_line_tilt", "none", "deg", None, "unavailable", err))
            results.append(_metric_payload("hip_height_difference", "none", "cm", None, "unavailable", err))
        else:
            p_l, p_r = pt("left_hip"), pt("right_hip")
            dx, dy = p_l.x - p_r.x, p_l.y - p_r.y
            if vector_norm(dx, dy) < MIN_VECTOR_LENGTH_PX:
                results.append(_metric_payload("hip_line_tilt", "none", "deg", None, "unavailable", "DEGENERATE_VECTOR"))
                results.append(_metric_payload("hip_height_difference", "none", "cm", None, "unavailable", "DEGENERATE_VECTOR"))
            else:
                warn = "INVALID_GEOMETRY" if dx <= 0 else None
                angle = math.degrees(math.atan2(dy, dx))
                sd = sds.get(("hip_line_tilt", "none"))
                st, rs = _resolve_status(marg, sd, warn)
                results.append(_metric_payload("hip_line_tilt", "none", "deg", angle, st, rs, sd))

                if not cal.is_valid_metric_scale:
                    results.append(_metric_payload("hip_height_difference", "none", "cm", None, "unavailable", "UNCALIBRATED"))
                else:
                    assert cal.scale_cm_per_px is not None
                    sd_cm = sds.get(("hip_height_difference", "none"))
                    st_cm, rs_cm = _resolve_status(marg, None, warn)
                    results.append(_metric_payload("hip_height_difference", "none", "cm", cal.scale_cm_per_px * dy, st_cm, rs_cm, sd_cm))

        # 3) trunk_lateral_tilt
        ok, err, marg = _check_landmarks(
            landmarks, ("left_shoulder", "right_shoulder", "left_hip", "right_hip")
        )
        if not ok:
            results.append(_metric_payload("trunk_lateral_tilt", "none", "deg", None, "unavailable", err))
        else:
            m_sh = midpoint(pt("left_shoulder"), pt("right_shoulder"))
            m_hip = midpoint(pt("left_hip"), pt("right_hip"))
            dx, dy = m_sh.x - m_hip.x, m_sh.y - m_hip.y
            if vector_norm(dx, dy) < MIN_VECTOR_LENGTH_PX:
                results.append(_metric_payload("trunk_lateral_tilt", "none", "deg", None, "unavailable", "DEGENERATE_VECTOR"))
            else:
                angle = math.degrees(math.atan2(dx, dy))
                sd = sds.get(("trunk_lateral_tilt", "none"))
                st, rs = _resolve_status(marg, sd)
                results.append(_metric_payload("trunk_lateral_tilt", "none", "deg", angle, st, rs, sd))

        # 4) shoulder_ankle_offset
        ok, err, marg = _check_landmarks(
            landmarks, ("left_shoulder", "right_shoulder", "left_ankle", "right_ankle")
        )
        if not ok:
            results.append(_metric_payload("shoulder_ankle_offset", "none", "cm", None, "unavailable", err))
        elif not cal.is_valid_metric_scale:
            results.append(_metric_payload("shoulder_ankle_offset", "none", "cm", None, "unavailable", "UNCALIBRATED"))
        else:
            assert cal.scale_cm_per_px is not None
            m_sh = midpoint(pt("left_shoulder"), pt("right_shoulder"))
            m_ank = midpoint(pt("left_ankle"), pt("right_ankle"))
            offset_cm = cal.scale_cm_per_px * (m_sh.x - m_ank.x)
            sd_cm = sds.get(("shoulder_ankle_offset", "none"))
            st, rs = _resolve_status(marg)
            results.append(_metric_payload("shoulder_ankle_offset", "none", "cm", offset_cm, st, rs, sd_cm))

        # 5) knee_projected_angle (left e right)
        for side in ("left", "right"):
            req = (f"{side}_hip", f"{side}_knee", f"{side}_ankle")
            ok, err, marg = _check_landmarks(landmarks, req)
            if not ok:
                results.append(_metric_payload("knee_projected_angle", side, "deg", None, "unavailable", err))
            else:
                ang = internal_angle_deg(pt(req[0]), pt(req[1]), pt(req[2]))
                if ang is None:
                    results.append(_metric_payload("knee_projected_angle", side, "deg", None, "unavailable", "DEGENERATE_VECTOR"))
                else:
                    sd = sds.get(("knee_projected_angle", side))
                    st, rs = _resolve_status(marg, sd)
                    results.append(_metric_payload("knee_projected_angle", side, "deg", ang, st, rs, sd))

    elif view_type in ("lateral_right", "lateral_left"):
        side: SideType = "right" if view_type == "lateral_right" else "left"
        anterior_sign = 1.0 if view_type == "lateral_right" else -1.0

        orient_warn = (
            "VIEW_ORIENTATION_MISMATCH"
            if has_orientation_mismatch(view_type, landmarks, mirrored)
            else None
        )

        # 1) head_shoulder_angle & head_shoulder_offset
        ok, err, marg = _check_landmarks(landmarks, (f"{side}_ear", f"{side}_shoulder"))
        if not ok:
            results.append(_metric_payload("head_shoulder_angle", side, "deg", None, "unavailable", err))
            results.append(_metric_payload("head_shoulder_offset", side, "cm", None, "unavailable", err))
        else:
            p_ear, p_sh = pt(f"{side}_ear"), pt(f"{side}_shoulder")
            dx, dy = p_ear.x - p_sh.x, p_ear.y - p_sh.y
            if vector_norm(dx, dy) < MIN_VECTOR_LENGTH_PX:
                results.append(_metric_payload("head_shoulder_angle", side, "deg", None, "unavailable", "DEGENERATE_VECTOR"))
                results.append(_metric_payload("head_shoulder_offset", side, "cm", None, "unavailable", "DEGENERATE_VECTOR"))
            else:
                angle = math.degrees(math.atan2(dy, anterior_sign * dx))
                sd = sds.get(("head_shoulder_angle", side))
                st, rs = _resolve_status(marg, sd, orient_warn)
                results.append(_metric_payload("head_shoulder_angle", side, "deg", angle, st, rs, sd))

                if not cal.is_valid_metric_scale:
                    results.append(_metric_payload("head_shoulder_offset", side, "cm", None, "unavailable", "UNCALIBRATED"))
                else:
                    assert cal.scale_cm_per_px is not None
                    offset_cm = cal.scale_cm_per_px * anterior_sign * dx
                    sd_cm = sds.get(("head_shoulder_offset", side))
                    st_cm, rs_cm = _resolve_status(marg, None, orient_warn)
                    results.append(_metric_payload("head_shoulder_offset", side, "cm", offset_cm, st_cm, rs_cm, sd_cm))

        # 2) trunk_sagittal_tilt
        ok, err, marg = _check_landmarks(landmarks, (f"{side}_shoulder", f"{side}_hip"))
        if not ok:
            results.append(_metric_payload("trunk_sagittal_tilt", side, "deg", None, "unavailable", err))
        else:
            p_sh, p_hip = pt(f"{side}_shoulder"), pt(f"{side}_hip")
            dx, dy = p_sh.x - p_hip.x, p_sh.y - p_hip.y
            if vector_norm(dx, dy) < MIN_VECTOR_LENGTH_PX:
                results.append(_metric_payload("trunk_sagittal_tilt", side, "deg", None, "unavailable", "DEGENERATE_VECTOR"))
            else:
                angle = math.degrees(math.atan2(anterior_sign * dx, dy))
                sd = sds.get(("trunk_sagittal_tilt", side))
                st, rs = _resolve_status(marg, sd, orient_warn)
                results.append(_metric_payload("trunk_sagittal_tilt", side, "deg", angle, st, rs, sd))
    else:
        raise ValueError(f"view_type inválido: {view_type}")

    return results
