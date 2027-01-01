"""Filtragem temporal (1€ Filter) e agregação estática do PosturaLab v2.0 (PL-07).

Implementa:
1. `OneEuroFilter` (Casiez, Roussel & Vogel, 2012 — ACM CHI '12), com suporte
   a taxa de quadros variável (timestamps reais em segundos) e *unwrap* opcional
   para ângulos circulares.
2. `StaticWindowAggregator`: filtra frames inválidos por qualidade/visibilidade,
   descarta opcionalmente instantes iniciais de acomodação (Ferraris et al., 2025)
   e agrega landmarks via mediana temporal, reportando `frames_total`,
   `frames_valid`, dispersão temporal (SD / MAD) e status da captura
   (`accepted`, `retry`, `rejected`).
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from posturalab.metrics.metrics_engine import (
    VISIBILITY_MIN_THRESHOLD,
    Calibration,
    Landmark,
    SideType,
    ViewType,
    compute_metrics,
)

MIN_VALID_FRAMES_WEBCAM = 15
MIN_VALID_RATIO_WEBCAM = 0.80


def _smoothing_factor(dt: float, cutoff_hz: float) -> float:
    r = 2.0 * math.pi * cutoff_hz * dt
    return r / (r + 1.0)


def _exp_smooth(alpha: float, value: float, prev_value: float) -> float:
    return alpha * value + (1.0 - alpha) * prev_value


class OneEuroFilter:
    """Filtro passa-baixa adaptativo 1€ (Casiez et al., 2012).

    Calibração recomendada em 2 passos:
      1) Fixar `beta = 0.0` e ajustar `min_cutoff` para remover jitter em repouso.
      2) Aumentar `beta` até reduzir o atraso em movimentos rápidos.
    """

    def __init__(
        self,
        min_cutoff: float = 1.0,
        beta: float = 0.007,
        d_cutoff: float = 1.0,
        is_angle_deg: bool = False,
    ) -> None:
        if min_cutoff <= 0 or d_cutoff <= 0 or beta < 0:
            raise ValueError("min_cutoff e d_cutoff devem ser > 0; beta deve ser >= 0.")
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.is_angle_deg = is_angle_deg
        self._x_prev: float | None = None
        self._dx_prev: float = 0.0
        self._t_prev: float | None = None

    def reset(self) -> None:
        self._x_prev = None
        self._dx_prev = 0.0
        self._t_prev = None

    def update(self, value: float, timestamp_s: float) -> float:
        if not math.isfinite(value) or not math.isfinite(timestamp_s):
            raise ValueError("value e timestamp_s devem ser finitos.")

        if self._t_prev is None or self._x_prev is None:
            self._x_prev = value
            self._dx_prev = 0.0
            self._t_prev = timestamp_s
            return value

        dt = timestamp_s - self._t_prev
        if dt <= 0:
            raise ValueError("timestamp_s deve ser estritamente crescente.")

        if self.is_angle_deg:
            # Unwrap contínuo para evitar saltos em -180° / +180°
            raw_diff = (value - self._x_prev + 180.0) % 360.0 - 180.0
            value = self._x_prev + raw_diff

        dx = (value - self._x_prev) / dt
        a_d = _smoothing_factor(dt, self.d_cutoff)
        dx_hat = _exp_smooth(a_d, dx, self._dx_prev)

        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = _smoothing_factor(dt, cutoff)
        x_hat = _exp_smooth(a, value, self._x_prev)

        self._x_prev = x_hat
        self._dx_prev = dx_hat
        self._t_prev = timestamp_s
        return x_hat


@dataclass(frozen=True)
class FrameSample:
    timestamp_ms: int
    landmarks: Mapping[str, Landmark]


@dataclass(frozen=True)
class AggregationResult:
    status: str  # "accepted" | "retry" | "rejected"
    frames_total: int
    frames_valid: int
    landmarks: dict[str, Landmark]
    warnings: list[str]
    dispersion_xy_px_note: dict[str, float]
    valid_frames: tuple[FrameSample, ...] = ()


def aggregate_static_window(
    frames: Sequence[FrameSample],
    required_landmarks: Sequence[str],
    source: str = "webcam",
    drop_initial_ms: int = 0,
    min_visibility: float = VISIBILITY_MIN_THRESHOLD,
) -> AggregationResult:
    """Agrega uma janela estática de frames usando mediana das coordenadas válidas.

    Para `source == "image_file"`, exige apenas 1 frame válido (sem regra de >= 15 frames).
    """
    if not frames:
        return AggregationResult(
            status="rejected",
            frames_total=0,
            frames_valid=0,
            landmarks={},
            warnings=["INSUFFICIENT_FRAMES"],
            dispersion_xy_px_note={},
        )

    ordered = sorted(frames, key=lambda f: f.timestamp_ms)
    if drop_initial_ms > 0 and source == "webcam":
        t0 = ordered[0].timestamp_ms
        kept = [f for f in ordered if (f.timestamp_ms - t0) >= drop_initial_ms]
        ordered = kept if kept else ordered

    frames_total = len(ordered)
    valid_frames: list[FrameSample] = []

    for frame in ordered:
        frame_ok = True
        for name in required_landmarks:
            lm = frame.landmarks.get(name)
            if lm is None or not (0.0 <= lm.x <= 1.0 and 0.0 <= lm.y <= 1.0):
                frame_ok = False
                break
            if lm.visibility is not None and lm.visibility < min_visibility:
                frame_ok = False
                break
        if frame_ok:
            valid_frames.append(frame)

    frames_valid = len(valid_frames)
    warnings: list[str] = []

    if frames_valid == 0:
        return AggregationResult(
            status="rejected",
            frames_total=frames_total,
            frames_valid=0,
            landmarks={},
            warnings=["INSUFFICIENT_FRAMES", "LOW_VISIBILITY"],
            dispersion_xy_px_note={},
        )

    # Coleta todos os nomes presentes nos frames válidos
    all_names = sorted({k for f in valid_frames for k in f.landmarks})
    aggregated: dict[str, Landmark] = {}
    dispersion: dict[str, float] = {}

    for name in all_names:
        xs = [f.landmarks[name].x for f in valid_frames if name in f.landmarks]
        ys = [f.landmarks[name].y for f in valid_frames if name in f.landmarks]
        vis = [
            f.landmarks[name].visibility
            for f in valid_frames
            if name in f.landmarks and f.landmarks[name].visibility is not None
        ]
        if not xs or not ys:
            continue
        med_x = statistics.median(xs)
        med_y = statistics.median(ys)
        med_v = statistics.median(vis) if vis else None
        aggregated[name] = Landmark(x=med_x, y=med_y, visibility=med_v)
        if len(xs) >= 2:
            dispersion[name] = round(
                math.hypot(statistics.stdev(xs), statistics.stdev(ys)), 6
            )

    if source == "image_file":
        status = "accepted" if frames_valid >= 1 else "rejected"
    else:
        ratio = frames_valid / frames_total
        if frames_valid >= MIN_VALID_FRAMES_WEBCAM and ratio >= MIN_VALID_RATIO_WEBCAM:
            status = "accepted"
        elif frames_valid >= 5:
            status = "retry"
            warnings.append("INSUFFICIENT_FRAMES")
        else:
            status = "rejected"
            warnings.append("INSUFFICIENT_FRAMES")

    return AggregationResult(
        status=status,
        frames_total=frames_total,
        frames_valid=frames_valid,
        landmarks=aggregated,
        warnings=warnings,
        dispersion_xy_px_note=dispersion,
        valid_frames=tuple(valid_frames),
    )


def metric_temporal_sds(
    frames: Sequence[FrameSample],
    view_type: ViewType,
    width_px: int,
    height_px: int,
    mirrored: bool = False,
    calibration: Calibration | None = None,
) -> dict[tuple[str, SideType], float]:
    """Desvio-padrão amostral de cada métrica entre os frames, por `(id, side)`.

    Mede a oscilação dentro da janela, não o erro nem a repetibilidade entre capturas.
    Métricas com menos de 2 valores ficam de fora.
    """
    values: dict[tuple[str, SideType], list[float]] = {}
    for frame in frames:
        for metric in compute_metrics(
            view_type, frame.landmarks, width_px, height_px, mirrored, calibration
        ):
            if metric["value"] is not None:
                values.setdefault((metric["id"], metric["side"]), []).append(metric["value"])
    return {key: statistics.stdev(vals) for key, vals in values.items() if len(vals) >= 2}
