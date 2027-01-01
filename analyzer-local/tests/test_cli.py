"""Testes unitários para posturalab.cli e posturalab.capture.sources (PL-04 / PL-11)."""

import json
import pathlib
import tempfile
import unittest

from posturalab.capture.sources import load_image_rgb
from posturalab.cli import main

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
VALID_FRONTAL = REPO_ROOT / "contracts" / "fixtures" / "valid" / "fixture-frontal-valid.json"
INVALID_MEDIA = REPO_ROOT / "contracts" / "fixtures" / "invalid" / "invalid-media-field.json"


class TestCLIAndSources(unittest.TestCase):
    def test_validate_command_accepts_valid_and_rejects_invalid(self) -> None:
        self.assertEqual(main(["validate", str(VALID_FRONTAL)]), 0)
        self.assertEqual(main(["validate", str(INVALID_MEDIA)]), 1)

    def test_capture_synthetic_writes_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for view in ("frontal", "lateral_right", "lateral_left"):
                out_file = pathlib.Path(tmp) / f"{view}.json"
                code = main(["capture", "--synthetic", "--view", view, "--out", str(out_file)])
                self.assertEqual(code, 0)
                self.assertTrue(out_file.is_file())
                data = json.loads(out_file.read_text(encoding="utf-8"))
                self.assertEqual(data["view_type"], view)
                self.assertEqual(data["source"], "synthetic_fixture")
                self.assertIsNone(data["assessment_id"])
                self.assertEqual(main(["validate", str(out_file)]), 0)

    def test_load_image_missing_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_image_rgb("/tmp/posturalab-nao-existe-12345.png")


if __name__ == "__main__":
    unittest.main()
