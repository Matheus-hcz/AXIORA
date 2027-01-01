"""Testes unitários para benchmarks/scripts/run_benchmark.py (PL-18)."""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from run_benchmark import format_markdown, main, percentile, run_benchmark


def payload(status: str, *metrics: str) -> dict:
    return {"quality": {"status": status}, "metrics": [{"status": m} for m in metrics]}


class TestRunBenchmark(unittest.TestCase):
    def test_counts_each_input_once_and_separates_low_quality(self) -> None:
        outputs = {
            1: payload("accepted", "valid", "valid"),
            2: payload("retry", "low_quality", "unavailable"),
            3: None,
        }
        calls = []

        def process(item):
            calls.append(item)
            return outputs[item]

        summary = run_benchmark("x", "frontal", [1, 2, 3], process, repeats=4)
        self.assertEqual(len(calls), 1 + 3 * 4)  # aquecimento + repetições
        self.assertEqual((summary.n_accepted, summary.n_retry, summary.n_rejected), (1, 1, 1))
        self.assertEqual(summary.valid_coverage, 0.5)
        self.assertEqual(summary.low_quality_share, 0.25)
        self.assertIn("50.0%", format_markdown(summary))

    def test_all_rejected_has_no_coverage(self) -> None:
        summary = run_benchmark("x", "frontal", [1], lambda _: None)
        self.assertIsNone(summary.valid_coverage)
        self.assertIn("—", format_markdown(summary))

    def test_percentile_is_an_observed_value(self) -> None:
        self.assertEqual(percentile(range(1, 101), 0.95), 95)
        self.assertEqual(percentile([7.0], 0.95), 7.0)

    def test_rejects_empty_inputs(self) -> None:
        with self.assertRaises(ValueError):
            run_benchmark("x", "frontal", [], lambda _: None)

    def test_engine_only_run(self) -> None:
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--view", "frontal", "--repeats", "1", "--json"]), 0)
        data = json.loads(out.getvalue())
        self.assertIn("sintéticos", data["target"])
        self.assertEqual(data["n_accepted"], data["n_inputs"])


if __name__ == "__main__":
    unittest.main()
