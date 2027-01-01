"""Fontes locais de imagem e webcam para o PosturaLab v2.0 (PL-04).

Regra de privacidade (LGPD / especificação):
- Nenhum frame bruto é gravado em disco ou enviado pela rede.
- Dependência `opencv-python` (`cv2`) é carregada sob demanda apenas quando
  uma captura real de imagem ou webcam é solicitada.
"""

from __future__ import annotations

import pathlib
import time
from collections.abc import Iterator
from typing import Any


def _require_cv2() -> Any:
    try:
        import cv2  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Dependência 'opencv-python' não instalada. "
            "Instale com `pip install .[mediapipe]` para ler imagens ou webcam."
        ) from exc
    return cv2


def load_image_rgb(path: str | pathlib.Path) -> tuple[Any, int, int]:
    """Carrega imagem local em memória no formato RGB `(frame_rgb, width_px, height_px)`."""
    img_path = pathlib.Path(path)
    if not img_path.is_file():
        raise FileNotFoundError(f"Arquivo de imagem não encontrado: {img_path}")

    cv2 = _require_cv2()
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise ValueError(f"Não foi possível decodificar a imagem: {img_path}")

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    height_px, width_px = int(rgb.shape[0]), int(rgb.shape[1])
    return rgb, width_px, height_px


def capture_webcam_frames(
    camera_index: int = 0,
    duration_s: float = 5.0,
    target_fps: float = 15.0,
    mirrored: bool = False,
) -> Iterator[tuple[int, Any, int, int]]:
    """Itera `(timestamp_ms, frame_rgb, width_px, height_px)` da webcam em memória.

    Libera a câmera automaticamente ao final ou em caso de exceção.
    """
    if duration_s <= 0.0:
        raise ValueError("duration_s deve ser > 0.")
    if target_fps <= 0.0:
        raise ValueError("target_fps deve ser > 0.")

    cv2 = _require_cv2()
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"Não foi possível abrir a webcam (índice {camera_index}). "
            "Verifique permissões de câmera e se outro aplicativo está usando o dispositivo."
        )

    # Sem pedir, o OpenCV abre em 640×480. A câmera usa o tamanho mais próximo que tiver.
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    min_interval_s = 1.0 / target_fps
    start_t = time.monotonic()
    last_yield_t = -min_interval_s

    try:
        while True:
            now = time.monotonic()
            elapsed = now - start_t
            if elapsed >= duration_s:
                break
            if (now - last_yield_t) < min_interval_s:
                time.sleep(0.005)
                continue

            ok, frame_bgr = cap.read()
            if not ok or frame_bgr is None:
                raise RuntimeError("Falha ao ler frame da webcam durante a captura.")

            if mirrored:
                frame_bgr = cv2.flip(frame_bgr, 1)

            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            height_px, width_px = int(frame_rgb.shape[0]), int(frame_rgb.shape[1])
            timestamp_ms = round(elapsed * 1000.0)
            last_yield_t = now
            yield timestamp_ms, frame_rgb, width_px, height_px
    finally:
        cap.release()
