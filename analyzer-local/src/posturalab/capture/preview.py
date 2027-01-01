"""Prévia ao vivo da webcam, com esqueleto e aviso de enquadramento (PL-04).

Só mostra: não altera os frames medidos e não grava nada. As fontes do OpenCV não têm
acentos, por isso os textos da janela evitam palavras acentuadas.
"""

from __future__ import annotations

import os
import sys
from typing import Any

from posturalab.capture.sources import _require_cv2
from posturalab.detectors.mediapipe_adapter import (
    REQUIRED_BY_VIEW,
    PoseFrame,
    swap_anatomical_sides,
)
from posturalab.metrics.metrics_engine import (
    VISIBILITY_MIN_THRESHOLD,
    Landmark,
    ViewType,
    has_orientation_mismatch,
)

WINDOW = "AXIORA - captura"
MAX_WINDOW_PX = (1280, 720)
KEY_ESC = 27
PAPER_BGR = (233, 239, 242)
OBSIDIAN_BGR = (12, 10, 9)

BONES = (
    ("left_shoulder", "right_shoulder"), ("left_hip", "right_hip"),
    ("left_shoulder", "left_hip"), ("right_shoulder", "right_hip"),
    ("left_hip", "left_knee"), ("right_hip", "right_knee"),
    ("left_knee", "left_ankle"), ("right_knee", "right_ankle"),
    ("left_ear", "left_shoulder"), ("right_ear", "right_shoulder"),
)
PARTS = {
    "ear": ("orelha", "esquerda", "direita"),
    "shoulder": ("ombro", "esquerdo", "direito"),
    "hip": ("quadril", "esquerdo", "direito"),
    "knee": ("joelho", "esquerdo", "direito"),
    "ankle": ("tornozelo", "esquerdo", "direito"),
}


def has_display() -> bool:
    """Sem tela no Linux, o OpenCV encerra o programa ao abrir uma janela."""
    return not sys.platform.startswith("linux") or bool(
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    )


def _seen(point: Landmark | None) -> bool:
    """Mesma exigência da agregação: dentro do quadro e com visibilidade mínima."""
    return (
        point is not None
        and 0 <= point.x <= 1
        and 0 <= point.y <= 1
        and (point.visibility is None or point.visibility >= VISIBILITY_MIN_THRESHOLD)
    )


def _name(landmark: str) -> str:
    side, part = landmark.split("_")
    name, left, right = PARTS[part]
    return f"{name} {left if side == 'left' else right}"


def framing_problem(frame: PoseFrame, view: ViewType, mirrored: bool) -> str | None:
    """O que impede a captura agora, ou `None` se o enquadramento serve."""
    if (frame.person_count or 0) > 1:
        return "Mais de uma pessoa na imagem"
    if not frame.landmarks:
        return "Nenhuma pessoa na imagem"
    landmarks = swap_anatomical_sides(frame.landmarks) if mirrored else frame.landmarks
    missing = [_name(n) for n in REQUIRED_BY_VIEW[view] if not _seen(landmarks.get(n))]
    if missing:
        more = f" e mais {len(missing) - 2}" if len(missing) > 2 else ""
        return f"Falta aparecer: {', '.join(missing[:2])}{more}"
    if has_orientation_mismatch(view, landmarks, mirrored):
        return "Vire para o outro lado"
    return None


class Preview:
    def __init__(self, view: ViewType, mirrored: bool) -> None:
        self._cv2 = _require_cv2()
        self._view = view
        self._mirrored = mirrored
        try:
            self._cv2.namedWindow(WINDOW, self._cv2.WINDOW_AUTOSIZE)
        except self._cv2.error as exc:
            raise RuntimeError("não foi possível abrir a janela da prévia.") from exc

    def draw(self, rgb: Any, frame: PoseFrame, countdown: int) -> Any:
        """Imagem da janela, como em um espelho. `countdown` zero significa medindo."""
        cv2 = self._cv2
        height, width = rgb.shape[:2]
        bar = 80  # abaixo da imagem, para não cobrir os pés
        scale = min(MAX_WINDOW_PX[0] / width, (MAX_WINDOW_PX[1] - bar) / height)
        w, h = round(width * scale), round(height * scale)
        image = cv2.cvtColor(cv2.resize(rgb, (w, h)), cv2.COLOR_RGB2BGR)
        flip = not self._mirrored
        if flip:
            image = cv2.flip(image, 1)

        points = {
            name: (round((1 - p.x if flip else p.x) * w), round(p.y * h))
            for name, p in frame.landmarks.items()
            if _seen(p)
        }
        for a, b in BONES:
            if a in points and b in points:
                cv2.line(image, points[a], points[b], OBSIDIAN_BGR, 6, cv2.LINE_AA)
                cv2.line(image, points[a], points[b], PAPER_BGR, 2, cv2.LINE_AA)
        for point in points.values():
            cv2.circle(image, point, 5, PAPER_BGR, -1, cv2.LINE_AA)

        problem = framing_problem(frame, self._view, self._mirrored)
        text = problem or ("Enquadramento bom" if countdown else "Medindo: fique parado")
        image = cv2.copyMakeBorder(image, 0, bar, 0, 0, cv2.BORDER_CONSTANT, value=OBSIDIAN_BGR)
        self._text(image, text, (24, h + 54), 30, w - 48)
        if countdown:
            size = h * 0.2
            self._text(image, str(countdown), (24, round(size * 1.3)), size, w)
        return image

    def _text(self, image: Any, text: str, origin: tuple[int, int], height: float, max_width: int) -> None:
        cv2, font = self._cv2, self._cv2.FONT_HERSHEY_DUPLEX
        scale = height / cv2.getTextSize("H", font, 1, 1)[0][1]
        scale *= min(1.0, max_width / cv2.getTextSize(text, font, scale, 2)[0][0])
        thick = max(1, round(scale * 1.5))
        cv2.putText(image, text, origin, font, scale, OBSIDIAN_BGR, thick * 4, cv2.LINE_AA)
        cv2.putText(image, text, origin, font, scale, PAPER_BGR, thick, cv2.LINE_AA)

    def show(self, rgb: Any, frame: PoseFrame, countdown: int) -> bool:
        """Devolve `False` se a pessoa apertou Esc ou fechou a janela."""
        self._cv2.imshow(WINDOW, self.draw(rgb, frame, countdown))
        key = self._cv2.waitKey(1) & 0xFF
        return key != KEY_ESC and self._cv2.getWindowProperty(WINDOW, self._cv2.WND_PROP_VISIBLE) >= 1

    def close(self) -> None:
        self._cv2.destroyAllWindows()
        self._cv2.waitKey(1)
