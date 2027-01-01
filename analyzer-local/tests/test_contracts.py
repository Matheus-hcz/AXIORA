"""Validação automatizada de contratos JSON (PL-02) contra Draft 2020-12."""

import json
import pathlib
import unittest

import jsonschema

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "contracts" / "assessment-view.v1.schema.json"
VALID_DIR = REPO_ROOT / "contracts" / "fixtures" / "valid"
INVALID_DIR = REPO_ROOT / "contracts" / "fixtures" / "invalid"


class TestAssessmentViewContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(cls.schema)
        cls.validator = jsonschema.Draft202012Validator(cls.schema)

    def test_all_valid_fixtures_pass(self) -> None:
        valid_files = sorted(VALID_DIR.glob("*.json"))
        self.assertGreaterEqual(len(valid_files), 2)
        for path in valid_files:
            with self.subTest(fixture=path.name):
                payload = json.loads(path.read_text(encoding="utf-8"))
                self.validator.validate(payload)

    def test_all_invalid_fixtures_fail(self) -> None:
        invalid_files = sorted(INVALID_DIR.glob("*.json"))
        self.assertGreaterEqual(len(invalid_files), 4)
        for path in invalid_files:
            with self.subTest(fixture=path.name):
                payload = json.loads(path.read_text(encoding="utf-8"))
                errors = list(self.validator.iter_errors(payload))
                self.assertGreater(len(errors), 0, f"{path.name} deveria falhar no schema v1")


if __name__ == "__main__":
    unittest.main()
