"""Adaptador MediaPipe Tasks Pose Landmarker e pipeline estático (PL-04 / PL-05).

Segue o contrato `PoseEstimator` da Seção 4.3 de `PosturaLab_v2.0_Especificacao.md`,
mantendo `MetricEngine` totalmente desacoplado de MediaPipe e OpenCV.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from posturalab.filtering.filtering_and_aggregation import (
    MIN_VALID_RATIO_WEBCAM,
    FrameSample,
    aggregate_static_window,
    metric_temporal_sds,
)
from posturalab.metrics.metrics_engine import (
    Calibration,
    Landmark,
    ViewType,
    compute_metrics,
    has_orientation_mismatch,
)

MEDIAPIPE_TO_CANONICAL: Mapping[int, str] = {
    0: "nose",
    7: "left_ear",
    8: "right_ear",
    11: "left_shoulder",
    12: "right_shoulder",
    23: "left_hip",
    24: "right_hip",
    25: "left_knee",
    26: "right_knee",
    27: "left_ankle",
    28: "right_ankle",
}

REQUIRED_BY_VIEW: Mapping[ViewType, tuple[str, ...]] = {
    "frontal": (
        "left_shoulder",
        "right_shoulder",
        "left_hip",
        "right_hip",
        "left_knee",
        "right_knee",
        "left_ankle",
        "right_ankle",
    ),
    "lateral_right": (
        "right_ear",
        "right_shoulder",
        "right_hip",
        "right_knee",
        "right_ankle",
    ),
    "lateral_left": (
        "left_ear",
        "left_shoulder",
        "left_hip",
        "left_knee",
        "left_ankle",
    ),
}


# Menor confiança para contar alguém. Em testes com a pessoa extra cortada ao meio na
# borda, o escore ficou em 0,50–0,59; com uma só pessoa, nunca houve segunda detecção.
PERSON_SCORE_THRESHOLD = 0.40


class CaptureRejectedError(ValueError):
    """A captura não atende aos requisitos mínimos e não deve gerar resultado."""


@dataclass(frozen=True)
class PoseFrame:
    """Saída do detector em um frame. `landmarks` vazio = nenhuma pose encontrada."""

    timestamp_ms: int
    width_px: int
    height_px: int
    landmarks: dict[str, Landmark]
    detector_name: str
    model_variant: str
    model_version: str
    person_count: int | None = None  # None = não verificado


def swap_anatomical_sides(landmarks: Mapping[str, Landmark]) -> dict[str, Landmark]:
    """Troca os rótulos `left_*` e `right_*`, mantendo as coordenadas.

    Em imagem espelhada o detector rotula pela aparência: o lado direito da pessoa
    parece o esquerdo. O motor exige rótulos anatômicos (`metric-catalog.md`, §1.1).
    """
    swapped: dict[str, Landmark] = {}
    for name, lm in landmarks.items():
        if name.startswith("left_"):
            name = "right_" + name.removeprefix("left_")
        elif name.startswith("right_"):
            name = "left_" + name.removeprefix("right_")
        swapped[name] = lm
    return swapped


class PoseEstimator(Protocol):
    def estimate(self, frame: Any, timestamp_ms: int) -> PoseFrame: ...


class MediaPipePoseAdapter:
    """Adaptador para MediaPipe Tasks PoseLandmarker (CPU-first).

    Observação científica (`docs/validation-protocol.md`):
    mantém `smooth_landmarks` desativado/controlado externamente via
    `OneEuroFilter` ou mediana estática para garantir reprodutibilidade.
    """

    def __init__(
        self,
        model_path: str,
        model_variant: str = "full",
        model_version: str = "unpinned-local",
        min_detection_confidence: float = 0.70,
        min_tracking_confidence: float = 0.70,
        running_mode: str = "IMAGE",
    ) -> None:
        self.model_path = model_path
        self.model_variant = model_variant
        self.model_version = model_version
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self.running_mode = running_mode
        self._landmarker: Any = None

    def load(self) -> None:
        """Carrega o modelo; chame antes de abrir a câmera para não gastar a janela."""
        if self._landmarker is not None:
            return
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
        except ImportError as exc:
            raise RuntimeError(
                "Dependência 'mediapipe' não instalada. "
                "Instale no ambiente local antes de rodar inferência real."
            ) from exc

        mode_enum = (
            vision.RunningMode.VIDEO
            if self.running_mode.upper() == "VIDEO"
            else vision.RunningMode.IMAGE
        )
        base_options = mp_python.BaseOptions(model_asset_path=self.model_path)
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=mode_enum,
            num_poses=1,
            min_pose_detection_confidence=self.min_detection_confidence,
            min_pose_presence_confidence=self.min_detection_confidence,
            min_tracking_confidence=self.min_tracking_confidence,
            output_segmentation_masks=False,
        )
        self._mp = mp
        self._landmarker = vision.PoseLandmarker.create_from_options(options)

    def estimate(self, frame_rgb: Any, timestamp_ms: int) -> PoseFrame:
        self.load()
        height_px, width_px = int(frame_rgb.shape[0]), int(frame_rgb.shape[1])
        mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=frame_rgb)

        if self.running_mode.upper() == "VIDEO":
            result = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        else:
            result = self._landmarker.detect(mp_image)

        raw_lms = result.pose_landmarks[0] if result.pose_landmarks else []
        canonical: dict[str, Landmark] = {}
        for idx, name in MEDIAPIPE_TO_CANONICAL.items():
            if idx < len(raw_lms):
                pt = raw_lms[idx]
                vis = getattr(pt, "visibility", None)
                canonical[name] = Landmark(
                    x=float(pt.x),
                    y=float(pt.y),
                    visibility=float(vis) if vis is not None else None,
                )

        return PoseFrame(
            timestamp_ms=timestamp_ms,
            width_px=width_px,
            height_px=height_px,
            landmarks=canonical,
            detector_name="mediapipe_pose_landmarker",
            model_variant=self.model_variant,
            model_version=self.model_version,
        )

    def close(self) -> None:
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None


class MediaPipePersonDetector:
    """Conta pessoas no frame com o MediaPipe Object Detector (EfficientDet-Lite0).

    O Pose Landmarker não serve para isso: mesmo com `num_poses=2`, quase sempre
    devolve só uma pose quando há duas pessoas.
    """

    def __init__(self, model_path: str, score_threshold: float = PERSON_SCORE_THRESHOLD) -> None:
        self.model_path = model_path
        self.score_threshold = score_threshold
        self._detector: Any = None

    def load(self) -> None:
        if self._detector is not None:
            return
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
        except ImportError as exc:
            raise RuntimeError(
                "Dependência 'mediapipe' não instalada. "
                "Instale no ambiente local antes de rodar inferência real."
            ) from exc

        options = vision.ObjectDetectorOptions(
            base_options=mp_python.BaseOptions(model_asset_path=self.model_path),
            running_mode=vision.RunningMode.IMAGE,
            score_threshold=self.score_threshold,
            category_allowlist=["person"],
            max_results=5,
        )
        self._mp = mp
        self._detector = vision.ObjectDetector.create_from_options(options)

    def count(self, frame_rgb: Any) -> int:
        self.load()
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=frame_rgb)
        return len(self._detector.detect(image).detections)

    def close(self) -> None:
        if self._detector is not None:
            self._detector.close()
            self._detector = None


def build_assessment_payload(
    frames: Sequence[PoseFrame],
    view_type: ViewType,
    source: str = "webcam",
    mirrored: bool = False,
    calibration: Calibration | None = None,
    assessment_id: str | None = None,
    drop_initial_ms: int = 0,
    engine_version: str = "0.1.0",
) -> dict[str, Any]:
    """Executa agregação estática + motor geométrico e retorna dict compatível com v1.0.0.

    `frames` traz os rótulos como o detector os emitiu. Se `mirrored`, os lados são
    corrigidos aqui; as coordenadas continuam no espaço da imagem original.

    Frames com mais de uma pessoa não são usados nas medidas. Lança
    `CaptureRejectedError` se eles passarem do limite ou se faltarem frames válidos.
    """
    if not frames:
        raise ValueError("É necessário ao menos um PoseFrame para gerar o payload.")

    cal = calibration or Calibration()
    first = frames[0]

    # Descarta a acomodação antes de tudo: quem saiu de cena a tempo não conta.
    window = [f for f in frames if f.timestamp_ms - first.timestamp_ms >= drop_initial_ms]
    if not window:
        raise CaptureRejectedError("a captura terminou antes do fim da acomodação inicial.")

    crowded = sum(1 for f in window if (f.person_count or 0) > 1)
    if (len(window) - crowded) / len(window) < MIN_VALID_RATIO_WEBCAM:
        raise CaptureRejectedError(
            f"mais de uma pessoa na imagem ({crowded} de {len(window)} frames)."
        )

    samples = []
    for f in window:
        landmarks: Mapping[str, Landmark] = {} if (f.person_count or 0) > 1 else f.landmarks
        if mirrored:
            landmarks = swap_anatomical_sides(landmarks)
        samples.append(FrameSample(timestamp_ms=f.timestamp_ms, landmarks=landmarks))
    agg = aggregate_static_window(
        samples,
        required_landmarks=REQUIRED_BY_VIEW[view_type],
        source=source,
    )

    if agg.status == "rejected":
        raise CaptureRejectedError(
            f"só {agg.frames_valid} de {agg.frames_total} frames com os pontos exigidos "
            f"visíveis na vista {view_type}. Confira enquadramento, luz e a vista escolhida."
        )

    status = agg.status
    warnings = list(agg.warnings)
    if has_orientation_mismatch(view_type, agg.landmarks, mirrored):
        status = "retry"
        warnings.append("VIEW_ORIENTATION_MISMATCH")
    if not cal.is_valid_metric_scale and "UNCALIBRATED" not in warnings:
        warnings.append("UNCALIBRATED")

    metrics = compute_metrics(
        view_type=view_type,
        landmarks=agg.landmarks,
        width_px=first.width_px,
        height_px=first.height_px,
        mirrored=mirrored,
        calibration=cal,
        temporal_sds=metric_temporal_sds(
            agg.valid_frames, view_type, first.width_px, first.height_px, mirrored, cal
        ),
    )
    if any(m["reason"] == "HIGH_TEMPORAL_DISPERSION" for m in metrics):
        warnings.append("HIGH_TEMPORAL_DISPERSION")

    return {
        "schema_version": "1.0.0",
        "assessment_id": assessment_id,
        "client_capture_id": str(uuid.uuid4()),
        "captured_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "view_type": view_type,
        "protocol_version": "static-1.0",
        "source": source,
        "image": {
            "width_px": first.width_px,
            "height_px": first.height_px,
            "mirrored": mirrored,
        },
        "coordinate_space": "image_normalized_xy",
        "detector": {
            "name": first.detector_name,
            "model_variant": first.model_variant,
            "model_version": first.model_version,
            "engine_version": engine_version,
        },
        "calibration": {
            "method": cal.method,
            "scale_cm_per_px": cal.scale_cm_per_px if cal.is_valid_metric_scale else None,
            "reference_length_cm": cal.reference_length_cm if cal.is_valid_metric_scale else None,
            "reference_length_px": cal.reference_length_px if cal.is_valid_metric_scale else None,
        },
        "quality": {
            "status": status,
            "frames_total": agg.frames_total,
            "frames_valid": agg.frames_valid,
            "warnings": warnings,
        },
        "landmarks": {
            name: {"x": round(lm.x, 6), "y": round(lm.y, 6), "visibility": lm.visibility}
            for name, lm in agg.landmarks.items()
        },
        "metrics": metrics,
    }
