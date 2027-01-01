"""Captura por webcam: qualidade, dispersão, rejeição e códigos de saída (PL-04 / PL-07)."""

import contextlib
import io
import json
import pathlib
import statistics
import tempfile
import unittest
from unittest import mock

from posturalab.capture.preview import framing_problem
from posturalab.capture.sources import capture_webcam_frames
from posturalab.cli import main
from posturalab.detectors.mediapipe_adapter import (
    CaptureRejectedError,
    PoseFrame,
    build_assessment_payload,
)
from posturalab.metrics.metrics_engine import Landmark, compute_metrics

ADAPTER = "posturalab.detectors.mediapipe_adapter"
LATERAL = {
    "nose": Landmark(0.55, 0.19, 0.95),
    "right_ear": Landmark(0.51, 0.18, 0.94),
    "right_shoulder": Landmark(0.48, 0.30, 0.97),
    "right_hip": Landmark(0.47, 0.56, 0.95),
    "right_knee": Landmark(0.49, 0.75, 0.93),
    "right_ankle": Landmark(0.48, 0.91, 0.91),
}


def _frame(index, landmarks=None, people=1, step_ms=100):
    landmarks = LATERAL if landmarks is None else landmarks
    return PoseFrame(index * step_ms, 1280, 720, landmarks, "mediapipe_pose_landmarker", "full", "t", people)


def _build(frames, view="lateral_right", **kwargs):
    return build_assessment_payload(frames, view_type=view, source="webcam", **kwargs)


def _metric(payload, metric_id):
    return next(m for m in payload["metrics"] if m["id"] == metric_id)


def _ear_at(x):
    return {**LATERAL, "right_ear": Landmark(x, 0.18, 0.94)}


def _camera(count):
    """Câmera falsa a 10 frames por segundo."""
    yield from ((i * 100, None, 1280, 720) for i in range(count))


class TestWindowQuality(unittest.TestCase):
    def test_temporal_sd_is_the_sd_of_the_metric_across_frames(self) -> None:
        poses = [_ear_at(0.510 if i % 2 else 0.512) for i in range(20)]
        payload = _build([_frame(i, pose) for i, pose in enumerate(poses)])
        angles = [compute_metrics("lateral_right", p, 1280, 720)[0]["value"] for p in poses]
        metric = _metric(payload, "head_shoulder_angle")
        self.assertAlmostEqual(metric["temporal_sd"], statistics.stdev(angles), delta=0.006)
        self.assertGreater(metric["temporal_sd"], 0)
        self.assertEqual(metric["status"], "valid")
        self.assertEqual(payload["quality"]["status"], "accepted")

    def test_high_dispersion_is_flagged_and_kept(self) -> None:
        payload = _build([_frame(i, _ear_at(0.49 if i % 2 else 0.53)) for i in range(20)])
        metric = _metric(payload, "head_shoulder_angle")
        self.assertGreater(metric["temporal_sd"], 2.0)
        self.assertIsNotNone(metric["value"])
        self.assertEqual(metric["reason"], "HIGH_TEMPORAL_DISPERSION")
        self.assertIn("HIGH_TEMPORAL_DISPERSION", payload["quality"]["warnings"])
        self.assertEqual(_metric(payload, "trunk_sagittal_tilt")["status"], "valid")

    def test_second_person_rejects_above_20_percent(self) -> None:
        with self.assertRaisesRegex(CaptureRejectedError, "mais de uma pessoa"):
            _build([_frame(i, people=2 if i < 11 else 1) for i in range(50)])

    def test_few_frames_with_second_person_are_left_out(self) -> None:
        other = {name: Landmark(p.x - 0.2, p.y, p.visibility) for name, p in LATERAL.items()}
        frames = [_frame(i, other if i < 10 else None, 2 if i < 10 else 1) for i in range(50)]
        payload = _build(frames)
        self.assertEqual(payload["quality"]["frames_total"], 50)
        self.assertEqual(payload["quality"]["frames_valid"], 40)
        self.assertEqual(payload["quality"]["status"], "accepted")
        self.assertEqual(payload["landmarks"]["right_ear"]["x"], 0.51)
        self.assertEqual(_metric(payload, "head_shoulder_angle")["temporal_sd"], 0)

    def test_frames_without_pose_count_in_the_total(self) -> None:
        payload = _build([_frame(i, {} if i < 10 else None) for i in range(30)])
        self.assertEqual(payload["quality"]["frames_total"], 30)
        self.assertEqual(payload["quality"]["status"], "retry")

    def test_no_valid_frame_is_rejected(self) -> None:
        with self.assertRaisesRegex(CaptureRejectedError, "0 de 20 frames"):
            _build([_frame(i, {}) for i in range(20)])

    def test_wrong_lateral_view_asks_for_retry(self) -> None:
        turned = {name: Landmark(1 - p.x, p.y, p.visibility) for name, p in LATERAL.items()}
        quality = _build([_frame(i, turned) for i in range(20)])["quality"]
        self.assertEqual(quality["status"], "retry")
        self.assertIn("VIEW_ORIENTATION_MISMATCH", quality["warnings"])

    def test_settling_period_is_ignored(self) -> None:
        frames = [_frame(i, people=2 if i < 10 else 1) for i in range(40)]
        payload = _build(frames, drop_initial_ms=1000)
        self.assertEqual(payload["quality"]["frames_total"], 30)
        self.assertEqual(payload["quality"]["frames_valid"], 30)


class TestWebcamCommand(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.out = self.dir / "out.json"
        for name in ("pose.task", "person.tflite"):
            (self.dir / name).touch()

    def _run(self, *extra, landmarks=None, people=1, source=None, window=None):
        """Roda a CLI com câmera e modelos falsos; devolve (código, stderr)."""
        source = source or mock.Mock(side_effect=lambda **_: _camera(50))
        pose, person = mock.Mock(), mock.Mock()
        pose.estimate.side_effect = lambda _, ts: _frame(ts // 100, landmarks, None)
        person.count.return_value = people
        args = ["capture", "--webcam", "--view", "lateral_right", "--out", str(self.out), "--delay", "0",
                "--model", str(self.dir / "pose.task"), "--person-model", str(self.dir / "person.tflite")]
        err = io.StringIO()
        with (
            mock.patch("posturalab.cli.capture_webcam_frames", source),
            mock.patch("posturalab.capture.preview.has_display", return_value=window is not None),
            mock.patch("posturalab.capture.preview.Preview", return_value=window),
            mock.patch(f"{ADAPTER}.MediaPipePoseAdapter", return_value=pose),
            mock.patch(f"{ADAPTER}.MediaPipePersonDetector", return_value=person),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(err),
        ):
            code = main([*args, *extra])
        return code, err.getvalue()

    def test_accepted_capture_is_saved(self) -> None:
        code, _ = self._run()
        self.assertEqual(code, 0)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertEqual(data["source"], "webcam")
        self.assertEqual(data["quality"]["frames_total"], 40)
        self.assertEqual(_metric(data, "head_shoulder_angle")["temporal_sd"], 0)

    def test_countdown_frames_are_not_measured(self) -> None:
        source = mock.Mock(side_effect=lambda **_: _camera(70))
        window = mock.Mock()
        window.show.return_value = True
        code, _ = self._run("--delay", "2", source=source, window=window)
        self.assertEqual(code, 0)
        self.assertEqual(source.call_args.kwargs["duration_s"], 7)
        quality = json.loads(self.out.read_text(encoding="utf-8"))["quality"]
        self.assertEqual(quality["frames_total"], 40)  # 7 s, menos 2 s de contagem e 1 s de acomodação
        countdown = [call.args[2] for call in window.show.call_args_list]
        self.assertEqual(countdown, [2] * 10 + [1] * 10 + [0] * 50)
        window.close.assert_called_once()

    def test_closing_the_preview_cancels(self) -> None:
        window = mock.Mock()
        window.show.return_value = False
        code, _ = self._run(window=window)
        self.assertEqual(code, 130)
        self.assertFalse(self.out.exists())
        window.close.assert_called_once()

    def test_second_person_saves_nothing(self) -> None:
        code, err = self._run(people=2)
        self.assertEqual(code, 1)
        self.assertIn("mais de uma pessoa", err)
        self.assertFalse(self.out.exists())

    def test_retry_is_saved_with_its_own_exit_code(self) -> None:
        turned = {name: Landmark(1 - p.x, p.y, p.visibility) for name, p in LATERAL.items()}
        code, err = self._run(landmarks=turned)
        self.assertEqual(code, 3)
        self.assertIn("VIEW_ORIENTATION_MISMATCH", err)
        self.assertEqual(json.loads(self.out.read_text(encoding="utf-8"))["quality"]["status"], "retry")

    def test_camera_and_model_errors_are_reported(self) -> None:
        code, err = self._run(source=mock.Mock(side_effect=RuntimeError("sem câmera")))
        self.assertEqual((code, "sem câmera" in err), (2, True))
        code, err = self._run("--model", str(self.dir / "nao-existe.task"))
        self.assertEqual((code, "não encontrado" in err), (2, True))
        self.assertFalse(self.out.exists())


class TestFramingProblem(unittest.TestCase):
    def problem(self, landmarks, people=1, view="lateral_right", mirrored=False):
        return framing_problem(_frame(0, landmarks, people), view, mirrored)

    def test_good_framing(self) -> None:
        self.assertIsNone(self.problem(LATERAL))

    def test_names_what_is_missing(self) -> None:
        cut = {**LATERAL, "right_ankle": Landmark(0.48, 1.02, 0.9)}
        self.assertEqual(self.problem(cut), "Falta aparecer: tornozelo direito")
        hidden = {**cut, "right_ear": Landmark(0.5, 0.2, 0.3), "right_knee": Landmark(0.5, 0.7, 0.3)}
        self.assertEqual(self.problem(hidden), "Falta aparecer: orelha direita, joelho direito e mais 1")

    def test_people_and_side(self) -> None:
        self.assertIn("Nenhuma", self.problem({}))
        self.assertIn("Mais de uma", self.problem(LATERAL, people=2))
        turned = {name: Landmark(1 - p.x, p.y, p.visibility) for name, p in LATERAL.items()}
        self.assertIn("outro lado", self.problem(turned))

    def test_mirrored_camera_uses_anatomical_sides(self) -> None:
        seen = {n.replace("right", "left"): Landmark(1 - p.x, p.y, p.visibility) for n, p in LATERAL.items()}
        self.assertIsNone(self.problem(seen, mirrored=True))


class TestWebcamSource(unittest.TestCase):
    def test_camera_is_released_on_failure(self) -> None:
        for opened in (False, True):
            with self.subTest(opened=opened):
                cv2 = mock.Mock()
                cv2.VideoCapture.return_value.isOpened.return_value = opened
                cv2.VideoCapture.return_value.read.return_value = (False, None)
                with (
                    mock.patch("posturalab.capture.sources._require_cv2", return_value=cv2),
                    self.assertRaises(RuntimeError),
                ):
                    list(capture_webcam_frames())
                cv2.VideoCapture.return_value.release.assert_called_once()


if __name__ == "__main__":
    unittest.main()
