#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_us_treasury.py — US Treasury par yield curve (2Y/5Y/10Y/30Y) with fallback.

Free, no API key required, curl via subprocess (no vendor SDKs):
  Primary : U.S. Dept. of the Treasury daily yield curve CSV (home.treasury.gov)
  Fallback: FRED constant-maturity Treasury CSV (DGS2, DGS5, DGS10, DGS30)

Usage:
  python3 scripts/fetch_us_treasury.py           # print 1 line and write us_treasury.json
  python3 scripts/fetch_us_treasury.py --check   # print 1 line only, do not write file
"""

import csv
import datetime
import io
import json
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "us_treasury.json")

TREASURY_CSV_URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all"
    "?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv"
)
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}"

TREASURY_COLUMNS = {
    "US2Y": "2 Yr",
    "US5Y": "5 Yr",
    "US10Y": "10 Yr",
    "US30Y": "30 Yr",
}
FRED_SERIES = {
    "US2Y": "DGS2",
    "US5Y": "DGS5",
    "US10Y": "DGS10",
    "US30Y": "DGS30",
}

STALE_AFTER_DAYS = 3  # Friday close read on Monday is 3 calendar days old.


def curl(url, timeout=20):
    """Fetch URL with curl. Returns (text, error_or_None)."""
    try:
        proc = subprocess.run(
            ["curl", "-sfSL", "--max-time", str(timeout), url],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "", "curl not found on PATH"
    if proc.returncode != 0:
        msg = (proc.stderr or "").strip().splitlines()
        detail = msg[-1][:120] if msg else f"curl exit {proc.returncode}"
        return "", detail
    if not proc.stdout.strip():
        return "", "empty response"
    return proc.stdout, None


def parse_treasury_csv(text):
    """Parse U.S. Treasury daily yield curve CSV; return newest valid row."""
    rows = []
    reader = csv.DictReader(io.StringIO(text))
    for raw in reader:
        # Normalize BOM/whitespace in header names and cell values.
        row = {(k or "").lstrip("\ufeff").strip(): (v or "").strip() for k, v in raw.items()}
        date_str = row.get("Date", "")
        if not date_str:
            continue
        try:
            obs_date = datetime.datetime.strptime(date_str, "%m/%d/%Y").date().isoformat()
        except ValueError:
            continue
        yields = {}
        try:
            for key, col in TREASURY_COLUMNS.items():
                val = row.get(col, "")
                if not val:
                    raise ValueError(f"missing {col}")
                yields[key] = round(float(val), 4)
        except ValueError:
            continue
        rows.append((obs_date, yields))
    if not rows:
        return None
    obs_date, yields = max(rows, key=lambda item: item[0])
    return {"source": "treasury.gov", "date": obs_date, "yields": yields}


def parse_fred_csv(text):
    """Parse FRED CSV into {iso_date: float}, skipping holiday '.' entries."""
    out = {}
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if not header or len(header) < 2:
        return out
    for row in reader:
        if len(row) < 2:
            continue
        obs_date, raw_val = row[0].strip(), row[1].strip()
        try:
            datetime.date.fromisoformat(obs_date)
            out[obs_date] = round(float(raw_val), 4)
        except ValueError:
            continue
    return out


def fetch_from_treasury(today):
    """Try current year CSV, falling back to previous year for early-January rollover."""
    last_err = None
    for year in (today.year, today.year - 1):
        txt, err = curl(TREASURY_CSV_URL.format(year=year))
        if err:
            last_err = err
            continue
        parsed = parse_treasury_csv(txt)
        if parsed:
            return parsed, None
        last_err = f"no valid rows for {year}"
    return None, last_err or "unavailable"


def fetch_from_fred(today):
    """Fetch DGS2/5/10/30 from FRED and align on the latest common observation date."""
    start = (today - datetime.timedelta(days=30)).isoformat()
    series_data = {}
    for key, series_id in FRED_SERIES.items():
        txt, err = curl(FRED_CSV_URL.format(series_id=series_id, start=start))
        if err:
            return None, f"{series_id}: {err}"
        parsed = parse_fred_csv(txt)
        if not parsed:
            return None, f"{series_id}: no valid rows"
        series_data[key] = parsed

    common_dates = set.intersection(*(set(d.keys()) for d in series_data.values()))
    if not common_dates:
        return None, "no common observation date across DGS2/5/10/30"
    latest = max(common_dates)
    yields = {key: series_data[key][latest] for key in FRED_SERIES}
    return {"source": "fred", "date": latest, "yields": yields}, None


def build_record(obs, today, fetched_at, fallback_used, primary_error=None):
    lag_days = (today - datetime.date.fromisoformat(obs["date"])).days
    yields = obs["yields"]
    spread = round(yields["US10Y"] - yields["US2Y"], 4)
    rec = {
        "ok": True,
        "stale": lag_days > STALE_AFTER_DAYS,
        "source": obs["source"],
        "fallback_used": fallback_used,
        "date": obs["date"],
        "lag_days": lag_days,
        "fetched_at": fetched_at,
        "yields": yields,
        "spread_10y_2y_pp": spread,
    }
    if primary_error:
        rec["primary_error"] = primary_error
    return rec


def format_line(rec):
    y = rec["yields"]
    stale_tag = "stale" if rec["stale"] else "fresh"
    return (
        f"US Treasury {rec['date']} [{rec['source']}] "
        f"2Y={y['US2Y']:.2f}% 5Y={y['US5Y']:.2f}% 10Y={y['US10Y']:.2f}% 30Y={y['US30Y']:.2f}% "
        f"10Y-2Y={rec['spread_10y_2y_pp']:+.2f}pp lag={rec['lag_days']}d ({stale_tag})"
    )


def main(argv=None, out_path=None):
    args = sys.argv[1:] if argv is None else argv
    check_only = "--check" in args
    target = OUT if out_path is None else out_path

    now = datetime.datetime.now().astimezone()
    today = now.date()
    fetched_at = now.isoformat(timespec="seconds")

    obs, primary_err = fetch_from_treasury(today)
    fallback_used = False
    if obs is None:
        obs, fallback_err = fetch_from_fred(today)
        if obs is None:
            print(
                f"FAIL: US Treasury yields unavailable "
                f"(treasury.gov: {primary_err}; fred: {fallback_err})"
            )
            return 1
        fallback_used = True

    rec = build_record(obs, today, fetched_at, fallback_used, primary_err if fallback_used else None)
    if not check_only:
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(format_line(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())
