"""Testes determinísticos V1 (PL-06) para metrics_engine.py."""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

from posturalab.metrics.metrics_engine import Calibration, Landmark, compute_metrics

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None


def _by_key(metrics: list[dict]) -> dict[tuple[str, str], dict]:
    return {(m["id"], m["side"]): m for m in metrics}


class TestMetricsEngineV1(unittest.TestCase):
    def test_lateral_fixture_section_6_angle(self) -> None:
        lms = {
            "right_ear": Landmark(0.512, 0.184, 0.96),
            "right_shoulder": Landmark(0.478, 0.295, 0.95),
            "right_hip": Landmark(0.471, 0.562, 0.94),
            "right_knee": Landmark(0.482, 0.748, 0.93),
            "right_ankle": Landmark(0.469, 0.921, 0.93),
        }
        res = _by_key(compute_metrics("lateral_right", lms, 1280, 720, mirrored=False))
        self.assertAlmostEqual(res[("head_shoulder_angle", "right")]["value"], 61.43, delta=0.01)
        self.assertEqual(res[("head_shoulder_offset", "right")]["status"], "unavailable")
        self.assertEqual(res[("head_shoulder_offset", "right")]["reason"], "UNCALIBRATED")

    def test_lateral_left_right_symmetry(self) -> None:
        cal = Calibration(
            method="reference_object",
            scale_cm_per_px=0.25,
            reference_length_cm=40.0,
            reference_length_px=160.0,
        )
        right_lms = {
            "right_ear": Landmark(0.52, 0.20, 0.95),
            "right_shoulder": Landmark(0.48, 0.30, 0.95),
            "right_hip": Landmark(0.46, 0.56, 0.95),
        }
        left_lms = {
            "left_ear": Landmark(1.0 - 0.52, 0.20, 0.95),
            "left_shoulder": Landmark(1.0 - 0.48, 0.30, 0.95),
            "left_hip": Landmark(1.0 - 0.46, 0.56, 0.95),
        }
        r = _by_key(compute_metrics("lateral_right", right_lms, 1280, 720, calibration=cal))
        l = _by_key(compute_metrics("lateral_left", left_lms, 1280, 720, calibration=cal))
        self.assertAlmostEqual(
            r[("head_shoulder_angle", "right")]["value"],
            l[("head_shoulder_angle", "left")]["value"],
            delta=0.01,
        )
        self.assertAlmostEqual(
            r[("head_shoulder_offset", "right")]["value"],
            l[("head_shoulder_offset", "left")]["value"],
            delta=0.01,
        )
        self.assertAlmostEqual(
            r[("trunk_sagittal_tilt", "right")]["value"],
            l[("trunk_sagittal_tilt", "left")]["value"],
            delta=0.01,
        )

    def test_non_square_known_angles_and_mirroring(self) -> None:
        w, h = 1920, 1080
        # Inclinação exata de +30° (ombro esquerdo anatômico mais alto)
        dist_px = 200.0
        dx = dist_px * math.cos(math.radians(30.0))
        dy = dist_px * math.sin(math.radians(30.0))
        rs = Landmark(0.45, 0.35, 0.95)
        ls = Landmark(0.45 + dx / w, 0.35 - dy / h, 0.95)

        unmir = _by_key(compute_metrics("frontal", {"left_shoulder": ls, "right_shoulder": rs}, w, h, mirrored=False))
        mir = _by_key(
            compute_metrics(
                "frontal",
                {
                    "left_shoulder": Landmark(1.0 - ls.x, ls.y, ls.visibility),
                    "right_shoulder": Landmark(1.0 - rs.x, rs.y, rs.visibility),
                },
                w,
                h,
                mirrored=True,
            )
        )
        self.assertAlmostEqual(unmir[("shoulder_tilt", "none")]["value"], 30.0, delta=0.01)
        self.assertAlmostEqual(mir[("shoulder_tilt", "none")]["value"], 30.0, delta=0.01)

    def test_knee_internal_angles(self) -> None:
        lms = {
            "left_hip": Landmark(0.5, 0.2, 0.9),
            "left_knee": Landmark(0.5, 0.5, 0.9),
            "left_ankle": Landmark(0.5, 0.8, 0.9),
            "right_hip": Landmark(0.3, 0.5, 0.9),
            "right_knee": Landmark(0.3, 0.7, 0.9),
            "right_ankle": Landmark(0.3 + 0.2 * (720 / 1280), 0.7, 0.9),
        }
        res = _by_key(compute_metrics("frontal", lms, 1280, 720))
        self.assertAlmostEqual(res[("knee_projected_angle", "left")]["value"], 180.0, delta=0.01)
        self.assertAlmostEqual(res[("knee_projected_angle", "right")]["value"], 90.0, delta=0.01)

    def test_degenerations_and_quality_gates(self) -> None:
        lms = {
            "left_shoulder": Landmark(0.5, 0.3, 0.9),
            "right_shoulder": Landmark(0.5, 0.3, 0.9),  # vetor nulo
            "left_hip": Landmark(1.2, 0.6, 0.9),  # fora do quadro
            "right_hip": Landmark(0.4, 0.6, 0.9),
            "left_knee": Landmark(0.5, 0.7, 0.4),  # baixa visibilidade
            "left_ankle": Landmark(0.5, 0.9, 0.9),
        }
        res = _by_key(compute_metrics("frontal", lms, 1280, 720))
        self.assertEqual(res[("shoulder_tilt", "none")]["reason"], "DEGENERATE_VECTOR")
        self.assertIsNone(res[("shoulder_tilt", "none")]["value"])
        self.assertEqual(res[("hip_line_tilt", "none")]["reason"], "OUT_OF_FRAME")
        self.assertEqual(res[("knee_projected_angle", "left")]["reason"], "OUT_OF_FRAME")

    def test_low_quality_on_marginal_visibility_and_high_sd(self) -> None:
        lms = {
            "right_ear": Landmark(0.512, 0.184, 0.65),
            "right_shoulder": Landmark(0.478, 0.295, 0.95),
            "right_hip": Landmark(0.471, 0.562, 0.94),
        }
        res = _by_key(
            compute_metrics(
                "lateral_right",
                lms,
                1280,
                720,
                temporal_sds={("trunk_sagittal_tilt", "right"): 2.6},
            )
        )
        self.assertEqual(res[("head_shoulder_angle", "right")]["status"], "low_quality")
        self.assertEqual(res[("head_shoulder_angle", "right")]["reason"], "LOW_VISIBILITY")
        self.assertEqual(res[("trunk_sagittal_tilt", "right")]["status"], "low_quality")
        self.assertEqual(res[("trunk_sagittal_tilt", "right")]["reason"], "HIGH_TEMPORAL_DISPERSION")

    def test_matches_json_schema_if_installed(self) -> None:
        if jsonschema is None:
            self.skipTest("jsonschema indisponível")
        contracts = Path(__file__).resolve().parents[2] / "contracts"
        schema = json.loads((contracts / "assessment-view.v1.schema.json").read_text(encoding="utf-8"))
        fixture = json.loads((contracts / "fixtures" / "valid" / "fixture-lateral-right-valid.json").read_text(encoding="utf-8"))
        lms = {k: Landmark(**v) for k, v in fixture["landmarks"].items()}
        fixture["metrics"] = compute_metrics(
            fixture["view_type"],
            lms,
            fixture["image"]["width_px"],
            fixture["image"]["height_px"],
            mirrored=fixture["image"]["mirrored"],
        )
        jsonschema.Draft202012Validator(schema).validate(fixture)


if __name__ == "__main__":
    unittest.main()
