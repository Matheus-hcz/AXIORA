"""Janela local para marcar as pontas da referência (PL-08). A imagem não é gravada."""

from __future__ import annotations

import os
import sys
from typing import Any

from posturalab.capture.sources import _require_cv2

Point = tuple[float, float]

WINDOW = "AXIORA - referencia"
MAX_WINDOW_PX = (1280, 720)
SIGNAL_BGR = (46, 72, 230)
KEY_ENTER = (10, 13)
KEY_ESC = 27


def require_display() -> None:
    """Sem tela, a janela do OpenCV encerra o programa; melhor avisar antes de capturar."""
    _require_cv2()
    if sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    ):
        raise RuntimeError("não há tela para marcar a referência. Informe --reference-points.")


class Selection:
    """Até dois cliques, guardados em pixels da imagem original."""

    def __init__(self, scale: float) -> None:
        self._scale = scale
        self.points: list[Point] = []

    def click(self, x: int, y: int) -> None:
        if len(self.points) == 2:
            self.points.clear()
        self.points.append((x / self._scale, y / self._scale))

    def on_screen(self) -> list[tuple[int, int]]:
        return [(round(x * self._scale), round(y * self._scale)) for x, y in self.points]


def pick_reference_points(frame_rgb: Any) -> tuple[Point, Point] | None:
    """Devolve as duas pontas, ou `None` se a pessoa desistir."""
    cv2 = _require_cv2()
    height, width = frame_rgb.shape[:2]
    scale = min(1.0, MAX_WINDOW_PX[0] / width, MAX_WINDOW_PX[1] / height)
    size = (round(width * scale), round(height * scale))
    image = cv2.cvtColor(cv2.resize(frame_rgb, size, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR)
    selection = Selection(scale)

    def on_mouse(event: int, x: int, y: int, *_: Any) -> None:
        if event == cv2.EVENT_LBUTTONDOWN:
            selection.click(x, y)

    try:
        cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(WINDOW, on_mouse)
        while True:
            shown = image.copy()
            points = selection.on_screen()
            if len(points) == 2:
                cv2.line(shown, points[0], points[1], SIGNAL_BGR, 1, cv2.LINE_AA)
            for point in points:
                cv2.drawMarker(shown, point, SIGNAL_BGR, cv2.MARKER_CROSS, 16, 1)
            cv2.imshow(WINDOW, shown)
            key = cv2.waitKey(30) & 0xFF
            if key in KEY_ENTER and len(points) == 2:
                return selection.points[0], selection.points[1]
            if key == KEY_ESC or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                return None
    except cv2.error as exc:
        raise RuntimeError(
            "não foi possível abrir a janela da referência. Informe --reference-points."
        ) from exc
    finally:
        try:
            cv2.destroyAllWindows()
            cv2.waitKey(1)
        except cv2.error:
            pass
