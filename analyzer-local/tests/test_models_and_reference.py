"""Download dos modelos e calibração pela CLI (PL-05 / PL-08)."""

import contextlib
import dataclasses
import hashlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

from posturalab import models
from posturalab.calibration.reference_picker import Selection
from posturalab.cli import main
from posturalab.detectors.mediapipe_adapter import PoseFrame
from posturalab.metrics.metrics_engine import Landmark

ADAPTER = "posturalab.detectors.mediapipe_adapter"
LATERAL = {
    "nose": Landmark(0.55, 0.19, 0.95),
    "right_ear": Landmark(0.51, 0.18, 0.94),
    "right_shoulder": Landmark(0.48, 0.30, 0.97),
    "right_hip": Landmark(0.47, 0.56, 0.95),
    "right_knee": Landmark(0.49, 0.75, 0.93),
    "right_ankle": Landmark(0.48, 0.91, 0.91),
}


class TempDir(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)


class TestModels(TempDir):
    model = dataclasses.replace(models.POSE, sha256=hashlib.sha256(b"modelo").hexdigest())

    def download(self, data: bytes) -> bool:
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(data)):
            return models.download(self.model, self.dir)

    def test_downloads_once(self) -> None:
        self.assertTrue(self.download(b"modelo"))
        self.assertFalse(self.download(b"modelo"))
        self.assertEqual([p.name for p in self.dir.iterdir()], ["pose.task"])

    def test_wrong_content_is_not_saved(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "incompleto"):
            self.download(b"pagina de erro")
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_keeps_a_different_model(self) -> None:
        (self.dir / "pose.task").write_bytes(b"outro")
        with self.assertRaises(FileExistsError):
            self.download(b"modelo")
        self.assertEqual((self.dir / "pose.task").read_bytes(), b"outro")


class TestReference(TempDir):
    def run_cli(self, *extra: str, people: int = 1, picked=None):
        for name in ("pose.task", "person.tflite"):
            (self.dir / name).touch()
        pose, person = mock.Mock(), mock.Mock()
        pose.estimate.return_value = PoseFrame(0, 1280, 720, LATERAL, "mediapipe_pose_landmarker", "full", "t")
        person.count.return_value = people
        out, err = self.dir / "out.json", io.StringIO()
        with (
            mock.patch("posturalab.cli.load_image_rgb", return_value=("frame", 1280, 720)),
            mock.patch("posturalab.cli.reference_picker.require_display"),
            mock.patch("posturalab.cli.reference_picker.pick_reference_points", return_value=picked) as pick,
            mock.patch(f"{ADAPTER}.MediaPipePoseAdapter", return_value=pose),
            mock.patch(f"{ADAPTER}.MediaPipePersonDetector", return_value=person),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(err),
        ):
            code = main(["capture", "--image", "x.jpg", "--view", "lateral_right", "--out", str(out),
                         "--model", str(self.dir / "pose.task"),
                         "--person-model", str(self.dir / "person.tflite"), *extra])
        data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        return code, data, err.getvalue(), pick

    def offset(self, data):
        return next(m for m in data["metrics"] if m["id"] == "head_shoulder_offset")

    def test_points_give_centimeters(self) -> None:
        code, data, _, pick = self.run_cli("--reference-cm", "100", "--reference-points", "10,100,10,600")
        self.assertEqual(code, 0)
        pick.assert_not_called()
        self.assertEqual(data["calibration"]["method"], "reference_object")
        self.assertEqual(data["calibration"]["scale_cm_per_px"], 0.2)
        # 0,03 da largura de 1280 px = 38,4 px; a 0,2 cm por pixel, 7,68 cm.
        self.assertAlmostEqual(self.offset(data)["value"], 7.68, places=2)
        self.assertNotIn("UNCALIBRATED", data["quality"]["warnings"])

    def test_short_reference_warns(self) -> None:
        _, _, err, _ = self.run_cli("--reference-cm", "10", "--reference-points", "10,100,10,150")
        self.assertIn("50 px", err)
        self.assertIn("2.0%", err)

    def test_clicks_give_the_same_result(self) -> None:
        _, data, _, pick = self.run_cli("--reference-cm", "100", picked=((10, 100), (10, 600)))
        pick.assert_called_once_with("frame")
        self.assertAlmostEqual(self.offset(data)["value"], 7.68, places=2)

    def test_giving_up_keeps_the_angles(self) -> None:
        code, data, err, _ = self.run_cli("--reference-cm", "100", picked=None)
        self.assertEqual(code, 0)
        self.assertIn("Sem calibração", err)
        self.assertIn("CALIBRATION_FAILED", data["quality"]["warnings"])
        self.assertIsNone(self.offset(data)["value"])

    def test_rejected_capture_does_not_ask_for_clicks(self) -> None:
        code, data, _, pick = self.run_cli("--reference-cm", "100", people=2)
        self.assertEqual((code, data), (1, None))
        pick.assert_not_called()

    def test_never_overwrites(self) -> None:
        (self.dir / "out.json").write_text('{"a": 1}', encoding="utf-8")
        code, data, err, _ = self.run_cli()
        self.assertEqual((code, data), (2, {"a": 1}))
        self.assertIn("já existe", err)

    def test_clicks_return_to_original_pixels(self) -> None:
        selection = Selection(scale=0.5)
        selection.click(10, 20)
        selection.click(30, 40)
        self.assertEqual(selection.points, [(20, 40), (60, 80)])
        selection.click(5, 5)
        self.assertEqual(selection.points, [(10, 10)])


if __name__ == "__main__":
    unittest.main()
