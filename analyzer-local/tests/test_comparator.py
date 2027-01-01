"""Testes unitários para posturalab.metrics.comparator (PL-15)."""

import copy
import unittest

from posturalab.metrics.comparator import compare_assessments


def _base_assessment(view_type: str = "lateral_right", value: float = 61.4, cal_method: str = "none"):
    return {
        "view_type": view_type,
        "protocol_version": "static-1.0",
        "detector": {"name": "mediapipe_pose_landmarker"},
        "calibration": {"method": cal_method},
        "metrics": [
            {
                "id": "head_shoulder_angle",
                "side": "right",
                "unit": "deg",
                "method_version": "1.0.0",
                "status": "valid",
                "value": value,
            }
        ],
    }


class TestComparator(unittest.TestCase):
    def test_compatible_delta_and_mdc_95_flag(self):
        a = _base_assessment(value=61.4)
        b = _base_assessment(value=62.1)
        res = compare_assessments(a, b, mdc_95_by_metric={"head_shoulder_angle": 1.5})
        self.assertTrue(res.compatible_capture)
        m = res.metrics[0]
        self.assertTrue(m.comparable)
        self.assertAlmostEqual(m.delta, 0.7, places=4)
        self.assertTrue(m.within_mdc_95)
        self.assertIn("WITHIN_MDC_95", m.warnings)

    def test_blocks_mismatched_view_type(self):
        a = _base_assessment(view_type="lateral_right")
        b = _base_assessment(view_type="lateral_left")
        res = compare_assessments(a, b)
        self.assertFalse(res.compatible_capture)
        self.assertIn("VIEW_TYPE_MISMATCH", res.block_reasons)
        self.assertEqual(res.metrics, ())

    def test_blocks_method_major_version_mismatch(self):
        a = _base_assessment()
        b = copy.deepcopy(a)
        b["metrics"][0]["method_version"] = "2.0.0"
        res = compare_assessments(a, b)
        self.assertTrue(res.compatible_capture)
        self.assertFalse(res.metrics[0].comparable)
        self.assertIn("METHOD_VERSION_MISMATCH", res.metrics[0].reasons)

    def test_blocks_cm_without_calibration_and_warns_different_methods(self):
        a = _base_assessment(cal_method="none")
        a["metrics"][0]["unit"] = "cm"
        b = copy.deepcopy(a)
        b["calibration"]["method"] = "reference_object"
        res = compare_assessments(a, b)
        self.assertIn("CALIBRATION_REQUIRED_FOR_CM", res.metrics[0].reasons)

        a2 = _base_assessment(cal_method="reference_object", value=3.0)
        a2["metrics"][0]["unit"] = "cm"
        b2 = _base_assessment(cal_method="reported_height", value=4.2)
        b2["metrics"][0]["unit"] = "cm"
        res2 = compare_assessments(a2, b2)
        self.assertTrue(res2.metrics[0].comparable)
        self.assertAlmostEqual(res2.metrics[0].delta, 1.2, places=4)
        self.assertIn("CALIBRATION_METHOD_DIFFERS", res2.metrics[0].warnings)


if __name__ == "__main__":
    unittest.main()
