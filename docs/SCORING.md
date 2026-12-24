# Scoring — make the model compare itself with a dumb baseline

## Definitions

Given a predicted band `[low, high]`, the realised day range `[L, H]` and close `c`:

```
coverage      = low ≤ c ≤ high
effective     = coverage
                ∧ (high − low) ≤ 1.5 × (H − L)
                ∧ |low − L| ≤ 0.75 × (H − L)
                ∧ |high − H| ≤ 0.75 × (H − L)

Winkler(α)    = (high − low)
                + (2/α) × max(low − c, 0)
                + (2/α) × max(c − high, 0)          # α = 0.2 ⇒ 80% interval

baseline      = [prev_close − 0.75×ATR5, prev_close + 0.75×ATR5]
skill         = baseline Winkler − model Winkler      # positive = better than baseline
```

`effective` is the anti-gaming rule. Coverage alone rewards ever-wider intervals; requiring
the band to be no wider than 1.5× the realised range, with each edge within 0.75× of the
actual extreme, forces the interval to be *informative*.

## Worked examples (from real ledgers)

| Case | Prediction | Realised | Coverage | Effective | Winkler | Baseline Winkler |
| --- | --- | --- | --- | --- | --- | --- |
| Gold 2026-11-20 | 790–819 | close 768.56, range 757.80–803.74 | no | no | 243.4 | 245.7 |
| CSI 300 2026-12-02 | 3,635–3,671 | close 3,667.755, range 3,649.233–3,682.584 | yes | **yes** | 36.0 | 75.0 |
| Gold 2026-11-23 | 761–801 | close 780.80, range 757.06–783.60 | yes | **no** (width 40 > 1.5×26.54) | 40.0 | 27.98* |

\*Baseline on a quiet day is narrower, which is exactly the point: a "hit" with a wide band
can still lose to a naive baseline.

## Reading a report

```
近 30 天：asset  n  覆盖  有效  宽度%  Winkler
AU0      12  0.83 0.67  3.1    1180
```

- Coverage high, effective low → intervals are too wide.
- Effective high, skill negative → the baseline is choosing better bands.
- Both improve after a rule change → the change is validated, keep it.

## Reproduce

```python
from briefscore import score_predictions
res = score_predictions([{ "asset": "AU0", "low": 790, "high": 819, "actual": 768.56,
                           "actual_low": 757.8, "actual_high": 803.74,
                           "baseline_low": 790.33, "baseline_high": 818.31 }])
```

## Event probability calibration

Record a binary event forecast before the outcome is known, then record whether it
occurred (`1`) or did not (`0`):

```bash
python3 scripts/ledger.py event --date 2026-12-22 --event "FOMC hike" --p 0.45
python3 scripts/ledger.py event-outcome --date 2026-12-22 --event "FOMC hike" --outcome 1
python3 scripts/ledger.py calibration
```

These are illustrative inputs, not a historical forecast. Use the original forecast
date and event name for both commands. A forecast cannot be overwritten for the same
key; a corrected outcome can be recorded again. The `events` table is created
automatically alongside existing ledger tables.

Brier score is the mean squared error `(probability - outcome)²` over resolved events
only. Lower is better (0 is perfect, 1 is worst). The five reliability bins show the
sample count, mean predicted probability and observed event frequency. Each bin
includes its lower edge but excludes its upper edge, except the last includes 1.
Unresolved events do not count; empty bins (and an empty ledger's Brier score) show
`N/A`. Small samples are not reliable evidence of calibration.
