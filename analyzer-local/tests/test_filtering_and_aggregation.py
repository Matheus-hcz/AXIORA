"""Testes unitários para 1€ Filter e agregação estática (PL-07)."""

from __future__ import annotations

import math
import unittest

from posturalab.filtering.filtering_and_aggregation import (
    FrameSample,
    OneEuroFilter,
    aggregate_static_window,
)
from posturalab.metrics.metrics_engine import Landmark


class TestFilteringAndAggregation(unittest.TestCase):
    def test_one_euro_reduces_stationary_jitter(self) -> None:
        filt = OneEuroFilter(min_cutoff=1.0, beta=0.007, d_cutoff=1.0)
        raw = [10.0 + (0.5 if i % 2 == 0 else -0.5) for i in range(60)]
        filtered = [filt.update(v, i / 60.0) for i, v in enumerate(raw)]
        raw_amp = max(raw[20:]) - min(raw[20:])
        filt_amp = max(filtered[20:]) - min(filtered[20:])
        self.assertLess(filt_amp, raw_amp * 0.25)

    def test_one_euro_unwraps_circular_angle(self) -> None:
        filt = OneEuroFilter(min_cutoff=1.5, beta=0.01, d_cutoff=1.0, is_angle_deg=True)
        out1 = filt.update(179.0, 0.0)
        out2 = filt.update(-179.0, 0.033)
        self.assertGreater(out2, out1)
        self.assertLess(abs(out2 - 179.0), 3.0)

    def test_one_euro_rejects_non_monotonic_timestamp(self) -> None:
        filt = OneEuroFilter()
        filt.update(1.0, 1.0)
        with self.assertRaises(ValueError):
            filt.update(1.1, 1.0)

    def test_aggregate_static_window_accepts_and_rejects_outliers(self) -> None:
        req = ("right_ear", "right_shoulder")
        frames = [
            FrameSample(
                timestamp_ms=i * 33,
                landmarks={
                    "right_ear": Landmark(0.512, 0.184, 0.95),
                    "right_shoulder": Landmark(0.478, 0.295, 0.95),
                },
            )
            for i in range(18)
        ]
        # Adiciona 2 frames com baixa visibilidade (devem ser descartados)
        frames.append(
            FrameSample(
                timestamp_ms=600,
                landmarks={
                    "right_ear": Landmark(0.99, 0.99, 0.20),
                    "right_shoulder": Landmark(0.478, 0.295, 0.95),
                },
            )
        )
        frames.append(
            FrameSample(
                timestamp_ms=633,
                landmarks={
                    "right_ear": Landmark(0.512, 0.184, 0.95),
                    "right_shoulder": Landmark(0.478, 0.295, 0.10),
                },
            )
        )
        res = aggregate_static_window(frames, req, source="webcam")
        self.assertEqual(res.status, "accepted")
        self.assertEqual(res.frames_total, 20)
        self.assertEqual(res.frames_valid, 18)
        self.assertAlmostEqual(res.landmarks["right_ear"].x, 0.512, delta=1e-6)
        self.assertEqual(res.warnings, [])

    def test_aggregate_static_window_retry_when_ratio_low(self) -> None:
        req = ("right_ear", "right_shoulder")
        frames = [
            FrameSample(
                timestamp_ms=i * 33,
                landmarks={
                    "right_ear": Landmark(0.5, 0.2, 0.9 if i < 10 else 0.2),
                    "right_shoulder": Landmark(0.5, 0.3, 0.9),
                },
            )
            for i in range(20)
        ]
        res = aggregate_static_window(frames, req, source="webcam")
        self.assertEqual(res.status, "retry")
        self.assertIn("INSUFFICIENT_FRAMES", res.warnings)

    def test_aggregate_image_file_accepts_single_valid_frame(self) -> None:
        req = ("right_ear", "right_shoulder")
        frames = [
            FrameSample(
                timestamp_ms=0,
                landmarks={
                    "right_ear": Landmark(0.512, 0.184, 0.95),
                    "right_shoulder": Landmark(0.478, 0.295, 0.95),
                },
            )
        ]
        res = aggregate_static_window(frames, req, source="image_file")
        self.assertEqual(res.status, "accepted")
        self.assertEqual(res.frames_valid, 1)


if __name__ == "__main__":
    unittest.main()
