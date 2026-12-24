import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
import fetch_us_treasury as fut


SAMPLE_TREASURY_CSV = (
    '\ufeffDate,"1 Mo","2 Mo","3 Mo","6 Mo","1 Yr","2 Yr","3 Yr","5 Yr","7 Yr","10 Yr","20 Yr","30 Yr"\n'
    "12/23/2026,4.35,4.46,4.46,4.66,4.75,4.86,4.86,4.87,4.93,5.03,5.45,5.42\n"
    "12/22/2026,4.34,4.45,4.45,4.65,4.74,4.85,4.85,4.86,4.92,5.02,5.44,5.41\n"
)

SAMPLE_FRED = {
    "DGS2": "observation_date,DGS2\n2026-12-21,4.86\n2026-12-22,4.85\n2026-12-23,.\n",
    "DGS5": "observation_date,DGS5\n2026-12-21,4.86\n2026-12-22,4.86\n",
    "DGS10": "observation_date,DGS10\n2026-12-21,5.02\n2026-12-22,5.02\n",
    "DGS30": "observation_date,DGS30\n2026-12-21,5.41\n2026-12-22,5.41\n",
}


class UsTreasuryTests(unittest.TestCase):
    def test_parse_treasury_csv_picks_newest(self):
        parsed = fut.parse_treasury_csv(SAMPLE_TREASURY_CSV)
        self.assertEqual(parsed["source"], "treasury.gov")
        self.assertEqual(parsed["date"], "2026-12-23")
        self.assertEqual(parsed["yields"]["US2Y"], 4.86)
        self.assertEqual(parsed["yields"]["US10Y"], 5.03)
        self.assertEqual(parsed["yields"]["US30Y"], 5.42)

    def test_parse_treasury_csv_rejects_empty(self):
        self.assertIsNone(fut.parse_treasury_csv("Date,2 Yr,5 Yr,10 Yr,30 Yr\n"))

    def test_parse_fred_csv_skips_dot(self):
        parsed = fut.parse_fred_csv(SAMPLE_FRED["DGS2"])
        self.assertEqual(parsed, {"2026-12-21": 4.86, "2026-12-22": 4.85})

    def test_stale_flag(self):
        obs = {"source": "fred", "date": "2026-12-18", "yields": {"US2Y": 4.8, "US5Y": 4.8, "US10Y": 5.0, "US30Y": 5.4}}
        rec = fut.build_record(obs, datetime.date(2026, 12, 24), "2026-12-24T12:00:00+00:00", False)
        self.assertTrue(rec["stale"])
        self.assertEqual(rec["lag_days"], 6)
        fresh = fut.build_record(obs, datetime.date(2026, 12, 21), "2026-12-21T12:00:00+00:00", False)
        self.assertFalse(fresh["stale"])
        self.assertEqual(fresh["lag_days"], 3)

    def test_main_uses_primary_and_writes_one_line(self):
        def fake_curl(url, timeout=20):
            if "home.treasury.gov" in url:
                return SAMPLE_TREASURY_CSV, None
            raise AssertionError("fallback should not be called")

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "us_treasury.json")
            buf = io.StringIO()
            with mock.patch.object(fut, "curl", side_effect=fake_curl), contextlib.redirect_stdout(buf):
                rc = fut.main([], out_path=out)
            self.assertEqual(rc, 0)
            lines = buf.getvalue().strip().splitlines()
            self.assertEqual(len(lines), 1)
            self.assertIn("treasury.gov", lines[0])
            with open(out, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertTrue(data["ok"])
            self.assertFalse(data["fallback_used"])
            self.assertEqual(data["source"], "treasury.gov")
            self.assertEqual(data["date"], "2026-12-23")
            self.assertIn("stale", data)
            self.assertIn("fetched_at", data)
            self.assertAlmostEqual(data["spread_10y_2y_pp"], 0.17)

    def test_main_falls_back_to_fred(self):
        def fake_curl(url, timeout=20):
            if "home.treasury.gov" in url:
                return "", "curl exit 22"
            for sid, body in SAMPLE_FRED.items():
                if f"id={sid}&" in url:
                    return body, None
            return "", "unexpected url"

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "us_treasury.json")
            buf = io.StringIO()
            with mock.patch.object(fut, "curl", side_effect=fake_curl), contextlib.redirect_stdout(buf):
                rc = fut.main([], out_path=out)
            self.assertEqual(rc, 0)
            lines = buf.getvalue().strip().splitlines()
            self.assertEqual(len(lines), 1)
            self.assertIn("[fred]", lines[0])
            with open(out, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertTrue(data["ok"])
            self.assertTrue(data["fallback_used"])
            self.assertEqual(data["source"], "fred")
            self.assertEqual(data["date"], "2026-12-22")
            self.assertEqual(data["primary_error"], "curl exit 22")

    def test_main_both_fail_exits_nonzero_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "us_treasury.json")
            buf = io.StringIO()
            with mock.patch.object(fut, "curl", return_value=("", "timeout")), contextlib.redirect_stdout(buf):
                rc = fut.main([], out_path=out)
            self.assertNotEqual(rc, 0)
            self.assertFalse(os.path.exists(out))
            msg = buf.getvalue().strip()
            self.assertTrue(msg.startswith("FAIL:"))
            self.assertIn("treasury.gov", msg)
            self.assertIn("fred", msg)


if __name__ == "__main__":
    unittest.main()
