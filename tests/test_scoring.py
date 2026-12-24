import unittest

from briefscore.scoring import (
    baseline_interval,
    brier_score,
    event_calibration,
    coverage_hit,
    effective_hit,
    score_predictions,
    winkler_interval_score,
)


class ScoringTests(unittest.TestCase):
    def test_brier_score(self):
        self.assertAlmostEqual(brier_score(0.9, 1), 0.01)
        self.assertAlmostEqual(brier_score(0.1, 0), 0.01)
        self.assertEqual(brier_score(0, 0), 0)
        self.assertEqual(brier_score(1, 0), 1)

    def test_brier_invalid_inputs(self):
        for prob in (-0.1, 1.1, float("nan"), float("inf")):
            with self.subTest(prob=prob), self.assertRaises(ValueError):
                brier_score(prob, 1)
        for outcome in (-1, 0.5, 2):
            with self.subTest(outcome=outcome), self.assertRaises(ValueError):
                brier_score(0.5, outcome)

    def test_event_calibration(self):
        result = event_calibration([(0.9, 1), (0.1, 0)])
        self.assertEqual(result["n"], 2)
        self.assertAlmostEqual(result["brier"], 0.01)
        self.assertEqual(result["bins"][0], (0.0, 0.2, 1, 0.1, 0.0))
        self.assertEqual(result["bins"][4], (0.8, 1.0, 1, 0.9, 1.0))
        self.assertEqual(result["bins"][1], (0.2, 0.4, 0, None, None))

    def test_event_calibration_boundaries(self):
        result = event_calibration([(0, 0), (0.2, 1), (0.4, 0),
                                    (0.6, 1), (0.8, 0), (1, 1)])
        self.assertEqual(result["n"], 6)
        self.assertAlmostEqual(result["brier"], 1.6 / 6)
        self.assertEqual([b[2] for b in result["bins"]], [1, 1, 1, 1, 2])
        self.assertEqual(result["bins"][-1], (0.8, 1.0, 2, 0.9, 0.5))

    def test_event_calibration_empty(self):
        result = event_calibration([])
        self.assertEqual(result["n"], 0)
        self.assertIsNone(result["brier"])
        self.assertEqual(len(result["bins"]), 5)
        self.assertTrue(all(b[2:] == (0, None, None) for b in result["bins"]))

    def test_winkler_inside(self):
        self.assertEqual(winkler_interval_score(100, 120, 110), 20.0)

    def test_winkler_breach(self):
        # width 29 + penalty 10 * (790 - 768.56) = 243.4  (2026-11-20 gold case)
        self.assertEqual(winkler_interval_score(790, 819, 768.56), 243.4)

    def test_coverage(self):
        self.assertTrue(coverage_hit(100, 120, 110))
        self.assertFalse(coverage_hit(100, 120, 99.9))

    def test_effective_accepts(self):
        # 2026-12-02 CSI300: pred 3635-3671, day range 3649.233-3682.584, close 3667.755
        self.assertTrue(effective_hit(3635, 3671, 3667.755, 3649.233, 3682.584))

    def test_effective_rejects_wide_band(self):
        # gold 2026-11-23: band 761-801, realised range 757.06-783.60 -> width 40 > 1.5*26.54
        self.assertFalse(effective_hit(761, 801, 780.80, 757.06, 783.60))

    def test_baseline(self):
        low, high = baseline_interval(804.32, 18.65)
        self.assertAlmostEqual(low, 790.33, places=2)
        self.assertAlmostEqual(high, 818.31, places=2)

    def test_aggregate(self):
        res = score_predictions([
            {"asset": "AU0", "low": 790, "high": 819, "actual": 768.56,
             "actual_low": 757.8, "actual_high": 803.74,
             "baseline_low": 790.33, "baseline_high": 818.31},
            {"asset": "LH0", "low": 9046, "high": 9294, "actual": 9215,
             "actual_low": 9155, "actual_high": 9265},
        ])
        self.assertEqual(res["n"], 2)
        self.assertEqual(res["coverage_hit_rate"], 0.5)
        # both bands are too wide to count as effective hits (248 > 1.5 * 110)
        self.assertEqual(res["effective_hit_rate"], 0.0)
        self.assertEqual(res["baseline_winkler_total"], 245.68)
        self.assertAlmostEqual(res["skill_vs_baseline"], 245.68 - (243.4 + 248.0), places=2)


if __name__ == "__main__":
    unittest.main()
