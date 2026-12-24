"""briefscore — forecast accountability primitives for the Macro Brief Agent."""
from .scoring import (
    winkler_interval_score,
    coverage_hit,
    effective_hit,
    baseline_interval,
    brier_score,
    event_calibration,
    score_predictions,
)

__all__ = [
    "winkler_interval_score",
    "coverage_hit",
    "effective_hit",
    "baseline_interval",
    "brier_score",
    "event_calibration",
    "score_predictions",
]
