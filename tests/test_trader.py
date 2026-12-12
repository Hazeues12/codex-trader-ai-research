import unittest
from trader import score

F = dict(event="test", revision="r1", issued_at="2026-01-01T10:00:00Z",
         closes_at="2026-01-01T11:00:00Z", probability=.8, baseline=.5)
S = dict(event="test", revision="r1", settled_at="2026-01-01T12:00:00Z",
         status="final", outcome=1)

class ScoreTests(unittest.TestCase):
    def test_brier(self):
        r = score([F], [S])
        self.assertAlmostEqual(r["model_brier_paired"], .04)
        self.assertEqual(r["baseline_brier_paired"], .25)
    def test_unpaired(self):
        r = score([{k:v for k,v in F.items() if k != "baseline"}], [S])
        self.assertEqual((r["scored"], r["paired"]), (1, 0))
        self.assertIsNone(r["baseline_brier_paired"])
    def test_late(self):
        self.assertEqual(score([dict(F, issued_at=F["closes_at"])], [S])["excluded"]["late"], 1)
    def test_exact_revision(self):
        self.assertEqual(score([F], [dict(S, revision="r2")])["excluded"]["unmatched"], 1)
    def test_early_final(self):
        self.assertEqual(score([F], [dict(S, settled_at=F["issued_at"])])["excluded"]["early_result"], 1)
    def test_still_open_and_void(self):
        for status in ("pending", "void"):
            s = dict(S, status=status)
            del s["outcome"]
            self.assertEqual(score([F], [s])["excluded"][status], 1)
    def test_timezone(self):
        self.assertEqual(score([dict(F, issued_at="2026-01-01T05:00:00-05:00")], [S])["scored"], 1)
    def test_bad_probability(self):
        for v in (True, float("nan"), float("inf"), -0.1, 1.01):
            with self.assertRaises(ValueError):
                score([dict(F, probability=v)], [S])
    def test_duplicates(self):
        with self.assertRaises(ValueError):
            score([F, F], [S])
        with self.assertRaises(ValueError):
            score([F], [S, S])
    def test_metadata_rejected(self):
        with self.assertRaises(ValueError):
            score([dict(F, extra="not part of schema")], [S])
    def test_final_outcome_rejects_bool(self):
        with self.assertRaises(ValueError):
            score([F], [dict(S, outcome=True)])

if __name__ == "__main__":
    unittest.main()
