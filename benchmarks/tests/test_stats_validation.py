"""Testes unitários para benchmarks/scripts/stats_validation.py (PL-18)."""

import math
import unittest

from stats_validation import (
    compute_agreement_repeated,
    compute_repeatability_matrix,
    t_critical_95,
)


class TestStatsValidation(unittest.TestCase):
    def test_t_critical_conservative(self):
        self.assertAlmostEqual(t_critical_95(10), 2.228, places=3)
        self.assertEqual(t_critical_95(150), 1.96)
        # Para df intermediário (ex.: 22), usa o menor tabelado (20) de forma conservadora
        self.assertEqual(t_critical_95(22), t_critical_95(20))
        with self.assertRaises(ValueError):
            t_critical_95(0)

    def test_repeatability_balanced_matrix_and_icc_ci(self):
        trials = [
            [61.2, 61.6, 61.4],
            [54.8, 55.4, 55.1],
            [67.0, 66.5, 67.3],
            [58.5, 59.0, 58.2],
            [63.9, 64.2, 63.5],
            [51.7, 52.1, 51.9],
        ]
        res = compute_repeatability_matrix(trials)
        self.assertEqual(res.n_subjects, 6)
        self.assertEqual(res.n_trials, 3)
        self.assertGreater(res.icc_2_1, 0.99)
        self.assertAlmostEqual(res.mdc_95, res.t_used * math.sqrt(2.0) * res.tem_sem, places=3)
        if res.icc_2_1_ci_95 is not None:
            lo, hi = res.icc_2_1_ci_95
            self.assertLessEqual(lo, res.icc_2_1)
            self.assertGreaterEqual(hi, res.icc_2_1)

    def test_repeatability_rejects_unbalanced(self):
        with self.assertRaises(ValueError):
            compute_repeatability_matrix([[1.0, 2.0], [1.0]])

    def test_agreement_unbalanced_with_zou_ci(self):
        pairs = [
            [(61.2, 60.0), (61.6, 60.2), (61.4, 60.1)],
            [(54.8, 56.0), (55.4, 55.8)],
            [(67.0, 65.5), (66.5, 65.9), (67.3, 66.0)],
            [(58.5, 58.0), (59.0, 58.1), (58.2, 57.9)],
            [(63.9, 62.7), (64.2, 63.0), (63.5, 62.9)],
            [(51.7, 52.2), (52.1, 52.5)],
        ]
        res = compute_agreement_repeated(pairs)
        self.assertEqual(res.n_subjects, 6)
        self.assertEqual(res.n_pairs, 16)
        self.assertLess(res.bias_ci_95[0], res.bias)
        self.assertGreater(res.bias_ci_95[1], res.bias)
        self.assertLess(res.loa_lower, res.loa_upper)
        self.assertLess(res.loa_lower_ci_95[0], res.loa_lower)
        self.assertGreater(res.loa_lower_ci_95[1], res.loa_lower)
        self.assertLess(res.loa_upper_ci_95[0], res.loa_upper)
        self.assertGreater(res.loa_upper_ci_95[1], res.loa_upper)

    def test_agreement_requires_repeated_measures(self):
        with self.assertRaises(ValueError):
            compute_agreement_repeated([[(1.0, 1.0)], [(2.0, 2.0)]])


if __name__ == "__main__":
    unittest.main()
