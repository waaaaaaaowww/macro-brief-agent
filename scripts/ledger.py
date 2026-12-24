#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ledger.py — 预测账本（DuckDB）

目的：把「每期预测区间 + 实际值 + 评分」落成本地库，复盘一条 SQL 出结果，
      不再每次加载/拼接 JSON（省 token，也省时间）。

表结构
  predictions(make_date, asset, band, low, high, actual, hit, effective, winkler, note)
    band: main（主区间，判命中）/ risk（风险区间，仅风控）
  actuals(make_date, asset, open, high, low, close)
  runs(run_date, on_time, note)
  events(make_date, event, probability, outcome, brier)

用法
  python3 ledger.py init
  python3 ledger.py pred --date 2026-11-18 --asset AU0 --low 823 --high 847 [--band main] [--actual 834.66]
  python3 ledger.py actual --date 2026-11-18 --asset AU0 --open 834 --high 840 --low 826 --close 835
  python3 ledger.py score --date 2026-11-18
  python3 ledger.py report --days 10
  python3 ledger.py event --date 2026-11-18 --event "FOMC hike" --p 0.45
  python3 ledger.py event-outcome --date 2026-11-18 --event "FOMC hike" --outcome 1
  python3 ledger.py calibration
输出均为紧凑单行/表格，避免把大段 JSON 灌进上下文。
"""

import argparse
import datetime
import json
import os
import sys

import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
# Support running this file directly, including from outside the repository.
sys.path.insert(0, os.path.dirname(BASE))
from briefscore.scoring import brier_score, event_calibration

DB = os.environ.get("BRIEF_LEDGER_DB", os.path.join(BASE, "ledger.duckdb"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
  make_date DATE, asset VARCHAR, band VARCHAR DEFAULT 'main',
  low DOUBLE, high DOUBLE, actual DOUBLE,
  hit BOOLEAN, effective BOOLEAN, winkler DOUBLE, note VARCHAR,
  PRIMARY KEY (make_date, asset, band)
);
CREATE TABLE IF NOT EXISTS actuals (
  make_date DATE, asset VARCHAR, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE,
  PRIMARY KEY (make_date, asset)
);
CREATE TABLE IF NOT EXISTS runs (
  run_date DATE PRIMARY KEY, on_time BOOLEAN, note VARCHAR
);
CREATE TABLE IF NOT EXISTS events (
  make_date DATE, event VARCHAR,
  probability DOUBLE NOT NULL CHECK (probability BETWEEN 0 AND 1),
  outcome INTEGER CHECK (outcome IN (0, 1)), brier DOUBLE,
  PRIMARY KEY (make_date, event)
);
"""


def conn():
    return duckdb.connect(DB)


def winkler(low, high, actual, alpha=0.2):
    s = high - low
    if actual < low:
        s += (2 / alpha) * (low - actual)
    if actual > high:
        s += (2 / alpha) * (actual - high)
    return round(s, 2)


def is_effective(low, high, actual, a_low, a_high):
    if a_high is None or a_low is None:
        return None
    r = a_high - a_low
    if r <= 0:
        return None
    w = high - low
    return bool(low <= actual <= high and w <= 1.5 * r
                and abs(low - a_low) <= 0.75 * r and abs(high - a_high) <= 0.75 * r)


def cmd_init(_):
    with conn() as c:
        c.execute(SCHEMA)
    print(f"OK {DB}")


def cmd_pred(a):
    with conn() as c:
        c.execute("DELETE FROM predictions WHERE make_date=? AND asset=? AND band=?", [a.date, a.asset, a.band])
        c.execute("INSERT INTO predictions(make_date,asset,band,low,high,actual) VALUES (?,?,?,?,?,?)",
                  [a.date, a.asset, a.band, a.low, a.high, a.actual])
    print(f"OK pred {a.date} {a.asset} {a.low}-{a.high} band={a.band}")


def cmd_actual(a):
    with conn() as c:
        c.execute("DELETE FROM actuals WHERE make_date=? AND asset=?", [a.date, a.asset])
        c.execute("INSERT INTO actuals VALUES (?,?,?,?,?,?)",
                  [a.date, a.asset, a.open, a.high, a.low, a.close])
    print(f"OK actual {a.date} {a.asset} O{a.open} H{a.high} L{a.low} C{a.close}")


def cmd_score(a):
    with conn() as c:
        rows = c.execute("""
          SELECT p.asset, p.low, p.high, COALESCE(p.actual, a.close), a.high, a.low
          FROM predictions p LEFT JOIN actuals a
            ON p.make_date=a.make_date AND p.asset=a.asset
          WHERE p.make_date=? AND p.band='main' ORDER BY p.asset
        """, [a.date]).fetchall()
        if not rows:
            print("NO DATA")
            return
        out = []
        for asset, low, high, actual, ah, al in rows:
            if actual is None:
                continue
            hit = low <= actual <= high
            eff = is_effective(low, high, actual, al, ah)
            w = winkler(low, high, actual)
            c.execute("""UPDATE predictions SET actual=?, hit=?, effective=?, winkler=?
                         WHERE make_date=? AND asset=? AND band='main'""",
                      [actual, hit, eff, w, a.date, asset])
            out.append(f"{asset}:{'H' if hit else '-'}{'E' if eff else '-'} W{w:g}")
        n = len(out)
        hits = sum(1 for x in out if x.split(':')[1][0] == 'H')
        effs = sum(1 for x in out if x.split(':')[1][1] == 'E')
        print(f"{a.date} 覆盖 {hits}/{n} 有效 {effs}/{n} | " + " ".join(out))


def cmd_report(a):
    with conn() as c:
        rows = c.execute("""
          SELECT asset, count(*) n,
                 sum(CASE WHEN hit THEN 1 ELSE 0 END) hits,
                 sum(CASE WHEN effective THEN 1 ELSE 0 END) effs,
                 round(avg((high-low)/actual*100),2) avg_w,
                 round(avg(winkler),0) avg_is
          FROM predictions
          WHERE band='main' AND actual IS NOT NULL AND make_date >= current_date - ?
          GROUP BY asset ORDER BY asset
        """, [a.days]).fetchall()
        if not rows:
            print("NO DATA")
            return
        print(f"近 {a.days} 天：asset n 覆盖 有效 宽度% Winkler")
        for asset, n, hits, effs, aw, ais in rows:
            print(f"{asset:<6} {n:>3} {hits:>3}/{n:<3} {effs:>3}/{n:<3} {aw:>6} {ais:>8}")


def cmd_event(a):
    with conn() as c:
        if c.execute("SELECT 1 FROM events WHERE make_date=? AND event=?",
                     [a.date, a.event]).fetchone():
            raise SystemExit("Event forecast already recorded for this date")
        c.execute("INSERT INTO events(make_date,event,probability) VALUES (?,?,?)",
                  [a.date, a.event, a.p])
    print(f"OK event {a.date} {a.event} p={a.p:g}")


def cmd_event_outcome(a):
    with conn() as c:
        row = c.execute("SELECT probability FROM events WHERE make_date=? AND event=?",
                        [a.date, a.event]).fetchone()
        if row is None:
            raise SystemExit("No event forecast recorded for this date")
        score = brier_score(row[0], a.outcome)
        c.execute("UPDATE events SET outcome=?, brier=? WHERE make_date=? AND event=?",
                  [a.outcome, score, a.date, a.event])
    print(f"OK event-outcome {a.date} {a.event} Brier={score:.4f}")


def cmd_calibration(_):
    with conn() as c:
        rows = c.execute("SELECT probability, outcome FROM events WHERE outcome IS NOT NULL").fetchall()
    summary = event_calibration(rows)

    def fmt(value):
        return "N/A" if value is None else f"{value:.4f}"

    print(f"n={summary['n']} Brier={fmt(summary['brier'])}")
    for lower, upper, n, predicted, actual in summary["bins"]:
        print(f"{lower:.1f}-{upper:.1f} n={n} predicted={fmt(predicted)} actual={fmt(actual)}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(func=cmd_init)
    for name, fn in (("pred", cmd_pred), ("actual", cmd_actual)):
        s = sub.add_parser(name)
        s.add_argument("--date", required=True)
        s.add_argument("--asset", required=True)
        if name == "pred":
            s.add_argument("--low", type=float, required=True)
            s.add_argument("--high", type=float, required=True)
            s.add_argument("--band", default="main")
            s.add_argument("--actual", type=float, default=None)
        else:
            for f in ("open", "high", "low", "close"):
                s.add_argument(f"--{f}", type=float, required=True)
        s.set_defaults(func=fn)
    s = sub.add_parser("score"); s.add_argument("--date", required=True); s.set_defaults(func=cmd_score)
    s = sub.add_parser("report"); s.add_argument("--days", type=int, default=10); s.set_defaults(func=cmd_report)
    for name, fn in (("event", cmd_event), ("event-outcome", cmd_event_outcome)):
        s = sub.add_parser(name)
        s.add_argument("--date", type=datetime.date.fromisoformat, required=True)
        s.add_argument("--event", required=True)
        if name == "event":
            s.add_argument("--p", type=float, required=True)
        else:
            s.add_argument("--outcome", type=int, choices=(0, 1), required=True)
        s.set_defaults(func=fn)
    sub.add_parser("calibration").set_defaults(func=cmd_calibration)
    a = p.parse_args()
    if a.cmd == "event" and not 0 <= a.p <= 1:
        p.error("--p must be between 0 and 1")
    with conn() as c:
        c.execute(SCHEMA)
    a.func(a)


if __name__ == "__main__":
    main()
