"""Captura espelhada: lados anatômicos e sinais devem ser preservados (PL-05 / PL-06)."""

import unittest

from posturalab.detectors.mediapipe_adapter import (
    PoseFrame,
    build_assessment_payload,
    swap_anatomical_sides,
)
from posturalab.metrics.metrics_engine import Landmark

# Pose assimétrica: trocar os lados altera o resultado.
FRONTAL = {
    "nose": Landmark(0.50, 0.14, 0.96),
    "left_shoulder": Landmark(0.58, 0.26, 0.97),
    "right_shoulder": Landmark(0.42, 0.29, 0.97),
    "left_hip": Landmark(0.55, 0.55, 0.95),
    "right_hip": Landmark(0.45, 0.54, 0.95),
    "left_knee": Landmark(0.56, 0.74, 0.93),
    "right_knee": Landmark(0.36, 0.72, 0.92),
    "left_ankle": Landmark(0.56, 0.92, 0.90),
    "right_ankle": Landmark(0.44, 0.91, 0.90),
}
LATERAL_RIGHT = {
    "nose": Landmark(0.55, 0.19, 0.95),
    "right_ear": Landmark(0.51, 0.18, 0.94),
    "right_shoulder": Landmark(0.48, 0.30, 0.97),
    "right_hip": Landmark(0.47, 0.56, 0.95),
    "right_knee": Landmark(0.49, 0.75, 0.93),
    "right_ankle": Landmark(0.48, 0.91, 0.91),
}


def _detector_output_on_mirrored_image(landmarks):
    """O detector vê x' = 1 - x e rotula pela aparência, trocando os lados."""
    flipped = {n: Landmark(1.0 - p.x, p.y, p.visibility) for n, p in landmarks.items()}
    return swap_anatomical_sides(flipped)


def _payload(landmarks, view_type, mirrored):
    frame = PoseFrame(0, 1280, 720, landmarks, "mediapipe_pose_landmarker", "full", "test")
    return build_assessment_payload(
        [frame], view_type=view_type, source="image_file", mirrored=mirrored
    )


class TestMirroring(unittest.TestCase):
    def test_swap_only_renames_sides(self) -> None:
        nose, left = Landmark(0.5, 0.1), Landmark(0.6, 0.2)
        self.assertEqual(
            swap_anatomical_sides({"nose": nose, "left_ear": left}),
            {"nose": nose, "right_ear": left},
        )

    def test_mirrored_capture_matches_original(self) -> None:
        for view, landmarks in (("frontal", FRONTAL), ("lateral_right", LATERAL_RIGHT)):
            with self.subTest(view=view):
                original = _payload(landmarks, view, mirrored=False)
                mirrored = _payload(
                    _detector_output_on_mirrored_image(landmarks), view, mirrored=True
                )
                self.assertEqual(mirrored["metrics"], original["metrics"])
                self.assertEqual(mirrored["quality"], original["quality"])

    def test_payload_keeps_coordinates_of_the_mirrored_image(self) -> None:
        payload = _payload(_detector_output_on_mirrored_image(FRONTAL), "frontal", mirrored=True)
        self.assertAlmostEqual(payload["landmarks"]["right_knee"]["x"], 1.0 - 0.36)


if __name__ == "__main__":
    unittest.main()
