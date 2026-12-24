# scripts/

Run from the repo root. All scripts write compact JSON next to themselves (gitignored) and
print one-line summaries designed for an LLM context window.

| script | purpose | key env |
| --- | --- | --- |
| `check_calendar.py` | weekday / CN trading-day self-check | `BRIEF_TRADE_DAYS_CACHE` |
| `check_trade_day.py` | dual-market gate (mainland & HK) | `BRIEF_TRADE_DAYS_CACHE` |
| `futures_trend_scan.py [topN]` | futures trend + volume scan, long/short | — |
| `fetch_safehaven.py` | safe-haven bond flow (TLT/SPY, rule AE) | — |
| `fetch_equity_bond_overlap.py` | CSI300 total return vs bond-fund index (rule AD) | — |
| `fetch_tips.py` | 10Y TIPS real rate (TE primary, FRED fallback) | — |
| `fetch_us_treasury.py` | US 2/5/10/30Y yields (Treasury.gov primary, FRED fallback) | — |
| `fetch_rates.py` | US 2/5/10/30Y (akshare) | — |
| `fetch_capital_flow.py` | southbound flow (HK) | — |
| `ledger.py` | DuckDB forecast ledger: init/pred/actual/score/report | `BRIEF_LEDGER_DB` |
| `make_charts.py [outdir]` | charts from `data/raw/*.json` | `BRIEF_RAW_DIR` |

Notes
- `curl` must be on PATH (the scripts shell out to it; no vendor SDKs).
- `fetch_safehaven.py` / `fetch_tips.py` use `tips.json` and `rates.json` in the same folder
  if present; run `fetch_tips.py` and `fetch_rates.py` first for richer output.
- `fetch_equity_bond_overlap.py` uses the CSI index API; if it times out it raises —
  treat that as a data-quality flag, not a signal.
- Docs and charts assume UTF-8; Chinese labels may need a CJK font on Linux (`fc-list`).
