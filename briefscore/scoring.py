#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Forecast scoring primitives.

Two things most finance-LLM projects never do:
  1. Score interval forecasts honestly (coverage alone is gameable).
  2. Compare against a dumb baseline so you know if the model adds anything.

Definitions
-----------
coverage_hit   : the realised close falls inside [low, high]
effective_hit  : coverage AND interval not wider than 1.5x the realised range
                 AND each edge within 0.75x the realised range of the actual
                 low/high. This kills "wide-band fake hits".
winkler(alpha) : interval score, alpha=0.2 (80% interval). Lower is better.
baseline       : prev_close +/- mult * ATR  (default mult=0.75)
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Iterable, Mapping, Optional


def winkler_interval_score(low: float, high: float, actual: float, alpha: float = 0.2) -> float:
    """Winkler interval score (lower is better). Penalty factor is 2/alpha."""
    width = high - low
    score = width
    if actual < low:
        score += (2.0 / alpha) * (low - actual)
    elif actual > high:
        score += (2.0 / alpha) * (actual - high)
    return round(score, 2)


def brier_score(prob: float, outcome: int) -> float:
    """Squared error of a binary event forecast (lower is better)."""
    if not 0 <= prob <= 1:
        raise ValueError("probability must be between 0 and 1")
    if outcome not in (0, 1):
        raise ValueError("outcome must be 0 or 1")
    return (prob - outcome) ** 2


def event_calibration(events: Iterable[tuple[float, int]]) -> dict:
    """Summarise resolved events: n, mean Brier, and five reliability bins.

    Each bin is (lower, upper, n, mean probability, observed frequency).
    Bins are left-inclusive, right-exclusive, except the last includes 1.
    Empty scores and frequencies are None.
    """
    rows = list(events)
    scores = [brier_score(prob, outcome) for prob, outcome in rows]
    edges = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
    bins = []
    for lower, upper in zip(edges, edges[1:]):
        members = [(p, y) for p, y in rows
                   if lower <= p < upper or (upper == 1.0 and p == 1.0)]
        bins.append((lower, upper, len(members),
                     mean(p for p, _ in members) if members else None,
                     mean(y for _, y in members) if members else None))
    return {"n": len(rows), "brier": mean(scores) if scores else None, "bins": bins}


def coverage_hit(low: float, high: float, actual: float) -> bool:
    return low <= actual <= high


def effective_hit(
    low: float,
    high: float,
    actual: float,
    actual_low: Optional[float],
    actual_high: Optional[float],
    width_ratio: float = 1.5,
    edge_ratio: float = 0.75,
) -> Optional[bool]:
    """Coverage + width + edge test. Returns None when the range is unknown."""
    if actual_low is None or actual_high is None:
        return None
    realised = actual_high - actual_low
    if realised <= 0:
        return None
    width = high - low
    if not coverage_hit(low, high, actual):
        return False
    return bool(
        width <= width_ratio * realised
        and abs(low - actual_low) <= edge_ratio * realised
        and abs(high - actual_high) <= edge_ratio * realised
    )


def baseline_interval(prev_close: float, atr: float, mult: float = 0.75) -> tuple[float, float]:
    return round(prev_close - mult * atr, 2), round(prev_close + mult * atr, 2)


@dataclass
class ForecastResult:
    asset: str
    low: float
    high: float
    actual: float
    hit: bool
    effective: Optional[bool]
    winkler: float
    width_pct: float
    baseline_low: Optional[float] = None
    baseline_high: Optional[float] = None
    baseline_winkler: Optional[float] = None


def score_predictions(predictions: Iterable[Mapping], alpha: float = 0.2) -> dict:
    """Aggregate a list of forecasts.

    Each mapping needs: asset, low, high, actual. Optional: actual_low,
    actual_high, baseline_low, baseline_high.
    """
    rows, w_sum, b_sum, widths = [], 0.0, 0.0, []
    hits = effs = n = 0
    for p in predictions:
        low, high, actual = float(p["low"]), float(p["high"]), float(p["actual"])
        hit = coverage_hit(low, high, actual)
        eff = effective_hit(low, high, actual, p.get("actual_low"), p.get("actual_high"))
        w = winkler_interval_score(low, high, actual, alpha=alpha)
        width_pct = (high - low) / actual * 100 if actual else 0.0
        b_w = None
        if p.get("baseline_low") is not None and p.get("baseline_high") is not None:
            b_w = winkler_interval_score(float(p["baseline_low"]), float(p["baseline_high"]), actual, alpha=alpha)
            b_sum += b_w
        r = ForecastResult(
            asset=str(p["asset"]), low=low, high=high, actual=actual, hit=hit, effective=eff,
            winkler=w, width_pct=round(width_pct, 2),
            baseline_low=p.get("baseline_low"), baseline_high=p.get("baseline_high"),
            baseline_winkler=b_w,
        )
        rows.append(r)
        n += 1
        hits += int(hit)
        effs += int(bool(eff))
        w_sum += w
        widths.append(width_pct)
    return {
        "n": n,
        "coverage_hit_rate": round(hits / n, 3) if n else 0.0,
        "effective_hit_rate": round(effs / n, 3) if n else 0.0,
        "avg_width_pct": round(sum(widths) / len(widths), 2) if widths else 0.0,
        "winkler_total": round(w_sum, 2),
        "baseline_winkler_total": round(b_sum, 2) if b_sum else None,
        "skill_vs_baseline": round(b_sum - w_sum, 2) if b_sum else None,
        "rows": rows,
    }
