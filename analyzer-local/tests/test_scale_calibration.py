"""Testes unitários para posturalab.calibration.scale_calibration (PL-08)."""

import unittest

from posturalab.calibration.scale_calibration import (
    calibrate_from_reference_object,
    calibrate_from_reported_height,
    uncalibrated,
)


class TestScaleCalibration(unittest.TestCase):
    def test_mode_a_uncalibrated(self):
        cal = uncalibrated()
        d = cal.to_contract_dict()
        self.assertEqual(d["method"], "none")
        self.assertIsNone(d["scale_cm_per_px"])
        self.assertIsNone(d["reference_length_cm"])
        self.assertIsNone(d["reference_length_px"])
        self.assertIn("UNCALIBRATED", cal.warnings)

    def test_mode_b_reference_object_valid(self):
        cal = calibrate_from_reference_object((100.0, 100.0), (100.0, 300.0), 50.0)
        d = cal.to_contract_dict()
        self.assertEqual(d["method"], "reference_object")
        self.assertAlmostEqual(d["reference_length_px"], 200.0, places=3)
        self.assertAlmostEqual(d["scale_cm_per_px"], 0.25, places=6)
        self.assertEqual(cal.warnings, ())

    def test_mode_b_reference_object_failures(self):
        short_px = calibrate_from_reference_object((10.0, 10.0), (15.0, 10.0), 50.0)
        self.assertEqual(short_px.method, "none")
        self.assertIn("CALIBRATION_FAILED", short_px.warnings)
        bad_cm = calibrate_from_reference_object((0.0, 0.0), (0.0, 200.0), -10.0)
        self.assertEqual(bad_cm.method, "none")
        self.assertIn("CALIBRATION_FAILED", bad_cm.warnings)

    def test_mode_c_reported_height_valid_and_failure(self):
        cal = calibrate_from_reported_height(80.0, 600.0, 175.0)
        self.assertEqual(cal.method, "reported_height")
        self.assertAlmostEqual(cal.reference_length_px, 520.0, places=3)
        self.assertAlmostEqual(cal.scale_cm_per_px, 175.0 / 520.0, places=6)
        fail = calibrate_from_reported_height(100.0, 140.0, 175.0)
        self.assertEqual(fail.method, "none")
        self.assertIn("CALIBRATION_FAILED", fail.warnings)


if __name__ == "__main__":
    unittest.main()
