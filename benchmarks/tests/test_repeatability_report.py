"""Testes do relatório de repetibilidade (PL-18)."""

import contextlib
import io
import json
import math
import pathlib
import statistics
import tempfile
import unittest

from repeatability_report import analyze, chi2_quantile, condition_warnings, load_captures, main

from posturalab.cli import build_synthetic_payload


class TestRepeatabilityReport(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "piloto"

    def _save(self, name, tilt, status="accepted", metric_status="valid", **image):
        payload = build_synthetic_payload("frontal")
        payload["quality"]["status"] = status
        payload["image"].update(image)
        metric = next(m for m in payload["metrics"] if m["id"] == "shoulder_tilt")
        metric.update(value=tilt, status=metric_status)
        path = self.root / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def _tilt(self, **kwargs):
        results = analyze(load_captures(self.root), **kwargs)
        return next(r for r in results if r.metric_id == "shoulder_tilt")

    def _main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(self.root), *args])
        return code, out.getvalue(), err.getvalue()

    def test_chi2_matches_published_table(self) -> None:
        for df, expected in ((1, 0.00393), (2, 0.1026), (9, 3.325), (30, 18.493)):
            self.assertAlmostEqual(chi2_quantile(0.05, df), expected, delta=0.001)

    def test_single_person(self) -> None:
        for i, value in enumerate((1.0, 2.0, 3.0)):
            self._save(f"c{i}", value)
        result = self._tilt()
        self.assertEqual((result.n_subjects, result.n_captures, result.sd), (1, 3, 1.0))
        self.assertAlmostEqual(result.sd_upper_95, math.sqrt(2 / 0.10259), delta=0.001)
        self.assertAlmostEqual(result.mdc_95, 4.303 * math.sqrt(2), delta=0.001)
        self.assertEqual(result.verdict, "provável")

    def test_verdicts(self) -> None:
        for i, value in enumerate((1.0, 1.1, 1.2)):
            self._save(f"c{i}", value)
        self.assertEqual(self._tilt().verdict, "confirmada")
        self.assertEqual(self._tilt(target_deg=0.05).verdict, "acima")

    def test_difference_between_people_is_not_noise(self) -> None:
        people = {"a": (1.0, 2.0, 3.0), "b": (20.0, 20.5)}
        for person, values in people.items():
            for i, value in enumerate(values):
                self._save(f"{person}/c{i}", value)
        self._save("c/unica", 90.0)
        result = self._tilt()
        pooled = math.sqrt((2 * statistics.variance(people["a"]) + statistics.variance(people["b"])) / 3)
        self.assertEqual((result.n_subjects, result.n_captures), (2, 5))
        self.assertAlmostEqual(result.sd, pooled, delta=0.001)

    def test_retry_is_left_out_and_low_quality_is_kept(self) -> None:
        self._save("a", 1.0)
        self._save("b", 2.0, metric_status="low_quality")
        self._save("c", 50.0, status="retry")
        result = self._tilt()
        self.assertEqual((result.n_captures, result.n_low_quality), (2, 1))
        self.assertIn("2 accepted, 1 retry", self._main()[1])

    def test_changed_condition_is_reported(self) -> None:
        self._save("a", 1.0)
        self._save("b", 2.0, mirrored=True)
        warnings = condition_warnings(load_captures(self.root))
        self.assertEqual(len(warnings), 1)
        self.assertIn("espelhamento", warnings[0])

    def test_bad_input_is_refused(self) -> None:
        self.assertEqual(self._main()[0], 2)
        original = self._save("a", 1.0)
        self.assertEqual(self._main()[0], 1)
        copy = self.root / "copia.json"
        copy.write_bytes(original.read_bytes())
        code, _, err = self._main()
        self.assertEqual((code, "mesma captura" in err), (2, True))
        copy.write_text("{}", encoding="utf-8")
        code, _, err = self._main()
        self.assertEqual((code, "fora do contrato" in err), (2, True))

    def test_json_output_has_no_personal_folder_name(self) -> None:
        self._save("maria/a", 1.0)
        self._save("maria/b", 2.0)
        out = self.root.parent / "resultado.json"
        code, text, _ = self._main("--json", str(out))
        self.assertEqual(code, 0)
        saved = out.read_text(encoding="utf-8")
        self.assertNotIn("maria", saved + text)
        self.assertEqual(json.loads(saved)["target_sd_deg"], 2.0)


if __name__ == "__main__":
    unittest.main()
