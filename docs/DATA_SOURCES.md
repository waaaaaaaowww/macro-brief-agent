# Data sources

All scripts intentionally use free, keyless endpoints via `curl` (no vendor SDKs) and write
compact, timestamped JSON next to the script so an LLM brief can cite the exact observation
date and source.

| Script | Output JSON | Primary | Fallback | API key |
| --- | --- | --- | --- | --- |
| `scripts/fetch_us_treasury.py` | `scripts/us_treasury.json` | U.S. Treasury daily par yield curve CSV (`home.treasury.gov`) | FRED CSV (`DGS2`, `DGS5`, `DGS10`, `DGS30`) | None |
| `scripts/fetch_tips.py` | `scripts/tips.json` | Trading Economics page scrape | FRED CSV (`DFII10`, ref `T10YIE`) | None |
| `scripts/fetch_rates.py` | `scripts/rates.json` | Sina via `akshare` | None | None |
| `scripts/fetch_safehaven.py` | `scripts/safehaven.json` | Sina US quotes/daily K | None | None |
| `scripts/fetch_capital_flow.py` | `scripts/capital_flow.json` | Eastmoney via `akshare` | None | None |
| `scripts/fetch_equity_bond_overlap.py` | `scripts/overlap.json` | CSI index via `akshare` | None | None |

## `fetch_us_treasury.py`

Fetches U.S. nominal Treasury constant-maturity/par yields (`US2Y`, `US5Y`, `US10Y`, `US30Y`)
and computes the `10Y - 2Y` spread (`spread_10y_2y_pp`).

- Output records `ok`, `stale`, `source`, `fallback_used`, `date`, `lag_days`, `fetched_at`,
  `yields`, and `spread_10y_2y_pp` (plus `primary_error` when the fallback was used).
- `stale` is `true` when `lag_days > 3` (calendar days from local date to `date`).
- When both sources fail, the script prints one `FAIL:` line, does **not** write a JSON file
  with placeholder values, and exits with code `1`.

## Known limits

- **Publication lag & weekends/holidays:** U.S. Treasury publishes end-of-day par yields around
  15:30 ET on business days; FRED `DGS*` series typically lag 1–2 business days behind
  `home.treasury.gov`. A 3-day holiday weekend (e.g. Thanksgiving, Christmas, MLK Day) can
  push `lag_days` to 4 and flag `stale: true` even when no newer observation exists yet.
- **Timezone mismatch:** `lag_days` compares `datetime.date.today()` in the runner's local
  timezone against the U.S. observation date, so a morning run in Asia (UTC+8/+5:30) sees
  `lag_days >= 1` for the prior U.S. session.
- **Endpoint breakage:** Free endpoints can rate-limit, rotate paths, return HTML error pages,
  or time out (e.g. SSL/404/host changes). Always inspect `ok`, `stale`, `source`, and `date`
  before quoting a reading in a brief — never fill a failed fetch with a guess.
- **Par vs. constant-maturity rounding:** `home.treasury.gov` and FRED `DGS*` normally agree
  to the basis point (FRED republishes Treasury's H.15 CMT series), but revisions can cause
  brief differences.
- **Requires `curl`:** Scripts shell out to `curl` on `PATH`; if missing, they fail cleanly
  with a non-zero exit code.
