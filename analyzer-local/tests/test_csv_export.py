"""Exportação local em CSV (PL-16)."""

import contextlib
import csv
import io
import json
import pathlib
import re
import tempfile
import unittest

from posturalab.cli import build_synthetic_payload, main
from posturalab.integration.csv_export import COLUMNS, write_csv

WEB_EXPORT = pathlib.Path(__file__).resolve().parents[2] / "web/app/src/lib/export.ts"


class TestCsvExport(unittest.TestCase):
    def test_same_columns_as_the_website(self) -> None:
        block = re.search(r"const COLUMNS = \[(.*?)\]", WEB_EXPORT.read_text(encoding="utf-8"), re.DOTALL)
        self.assertEqual(tuple(re.findall(r"'(\w+)'", block[1])), COLUMNS)

    def test_formulas_become_text_and_numbers_stay(self) -> None:
        payload = build_synthetic_payload("frontal")
        payload["metrics"][0]["value"] = -1.5
        out = io.StringIO()
        write_csv(out, [("=1+1", payload)])
        row = next(csv.DictReader(io.StringIO(out.getvalue().lstrip("\ufeff"))))
        self.assertEqual(row["assessment_label"], "'=1+1")
        self.assertEqual(row["value"], "-1.5")

    def run_export(self, folder: pathlib.Path) -> tuple[int, str]:
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            return main(["export", str(folder), "--out", str(folder / "saida.csv")]), err.getvalue()

    def test_folder_with_one_subfolder_per_person(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            for person in ("P01", "P02"):
                (folder / person).mkdir()
                payload = build_synthetic_payload("frontal")
                (folder / person / "a.json").write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(self.run_export(folder)[0], 0)
            with (folder / "saida.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual({r["assessment_label"] for r in rows}, {"P01", "P02"})
            self.assertEqual(len(rows), 2 * len(payload["metrics"]))
            empty = [r for r in rows if r["metric_status"] == "unavailable"]
            self.assertTrue(empty)
            self.assertTrue(all(r["value"] == "" for r in empty))
            self.assertEqual(self.run_export(folder)[0], 2)  # não sobrescreve

    def test_invalid_file_stops_the_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            (folder / "x.json").write_text("{}", encoding="utf-8")
            code, err = self.run_export(folder)
            self.assertEqual(code, 1)
            self.assertIn("x.json", err)
            self.assertFalse((folder / "saida.csv").exists())


if __name__ == "__main__":
    unittest.main()
