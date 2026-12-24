"""Offline CLI integration tests using a temporary ledger."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


LEDGER = Path(__file__).resolve().parents[1] / "scripts" / "ledger.py"
DATE = "2026-12-22"


@unittest.skipUnless(importlib.util.find_spec("duckdb"), "requires the existing duckdb dependency")
class EventLedgerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = temp.name
        self.db = str(Path(self.cwd) / "ledger.duckdb")
        self.env = {**os.environ, "BRIEF_LEDGER_DB": self.db}

    def cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(LEDGER), *args],
            cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=30,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def event(self, name, prob, ok=True):
        return self.cli("event", "--date", DATE, "--event", name, "--p", str(prob), ok=ok)

    def outcome(self, name, outcome, ok=True):
        return self.cli("event-outcome", "--date", DATE, "--event", name,
                        "--outcome", str(outcome), ok=ok)

    def test_calibration_resolved_events_only(self):
        self.event("FOMC hike", 0.9)
        self.event("Event B", 0.1)
        self.event("Unresolved", 0.6)
        self.outcome("FOMC hike", 1)
        self.outcome("Event B", 0)
        self.assertEqual(self.cli("calibration").stdout.splitlines(), [
            "n=2 Brier=0.0100",
            "0.0-0.2 n=1 predicted=0.1000 actual=0.0000",
            "0.2-0.4 n=0 predicted=N/A actual=N/A",
            "0.4-0.6 n=0 predicted=N/A actual=N/A",
            "0.6-0.8 n=0 predicted=N/A actual=N/A",
            "0.8-1.0 n=1 predicted=0.9000 actual=1.0000",
        ])
        import duckdb
        with duckdb.connect(self.db) as c:
            rows = c.execute("SELECT outcome,brier FROM events ORDER BY event").fetchall()
        self.assertEqual([row[0] for row in rows], [0, 1, None])
        self.assertAlmostEqual(rows[0][1], 0.01)
        self.assertAlmostEqual(rows[1][1], 0.01)
        self.assertIsNone(rows[2][1])

    def test_empty_calibration(self):
        lines = self.cli("calibration").stdout.splitlines()
        self.assertEqual(lines[0], "n=0 Brier=N/A")
        self.assertEqual(len(lines), 6)
        self.assertTrue(all("n=0 predicted=N/A actual=N/A" in line for line in lines[1:]))

    def test_duplicate_unknown_and_corrected_outcome(self):
        self.event("Event A", 0.8)
        result = self.event("Event A", 0.1, ok=False)
        self.assertIn("already recorded", result.stderr)
        result = self.outcome("Unknown", 1, ok=False)
        self.assertIn("No event forecast", result.stderr)
        self.outcome("Event A", 1)
        self.outcome("Event A", 0)
        self.assertIn("n=1 Brier=0.6400", self.cli("calibration").stdout)

    def test_invalid_inputs(self):
        for prob in ("nan", "inf", "-0.1", "1.1"):
            with self.subTest(prob=prob):
                self.assertIn("between 0 and 1", self.event("Event A", prob, ok=False).stderr)
        self.assertIn("invalid choice", self.outcome("Event A", 2, ok=False).stderr)

    def test_existing_ledger_preserved(self):
        import duckdb
        with duckdb.connect(self.db) as c:
            c.execute("CREATE TABLE runs (run_date DATE PRIMARY KEY, on_time BOOLEAN, note VARCHAR)")
            c.execute("INSERT INTO runs VALUES (?, ?, ?)", [DATE, True, "existing run"])
        self.event("Event A", 0.5)
        with duckdb.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT on_time,note FROM runs").fetchall(),
                             [(True, "existing run")])
            self.assertEqual(c.execute("SELECT probability,outcome,brier FROM events").fetchall(),
                             [(0.5, None, None)])


if __name__ == "__main__":
    unittest.main()
