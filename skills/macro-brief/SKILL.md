---
name: macro-brief
description: Write a scored daily macro & derivatives brief — three-layer analysis, Kill-Switch thresholds, week/month forecast bands, watchlist predictions and a forecast-ledger review. Use for daily pre-open briefs, macro regime reads, futures/AI-stock watchlists, and weekly forecast reviews.
---

# Macro Brief (skill wrapper)

Follow `prompts/SYSTEM_PROMPT.md`. This file only maps the workflow to the repo tools.

## Workflow

1. **Gate** — `python3 scripts/check_trade_day.py`. If closed on both markets, reply one line
   and stop (no brief on holidays/weekends).
2. **Collect** — futures scan, safe-haven flow, equity–bond overlap, TIPS; prices from
   whichever free feed works (record the timestamp and any stale flag).
3. **Score yesterday** with `scripts/ledger.py score --date <yesterday>`; if the previous
   day was an event day, classify it as such (daily bands are reference-only).
4. **Write** using `prompts/SYSTEM_PROMPT.md` skeleton; 0.5 holding view if a position is
   tracked; 0.6 watchlist (2 long + 2 short futures; 2 A + 2 HK AI stocks).
5. **Record** tomorrow's bands with `scripts/ledger.py pred ...` so they are scoreable.
6. **Review weekly** with `scripts/ledger.py report --days 7`; write one calibration action
   and a "what failed this week" note.

## Rules to never break

- Week/month is the core; daily 1% is an appendix.
- If you write "possible top", the lower band must be `prev − 2.5×ATR`.
- Quote probabilities from CME/FRED/official data; no inference.
- Unproven signals are labelled research flags.
- End with: not investment advice.

## Example invocation

> "用 macro-brief 写今天的简报：重点看沪金、沪银、生猪，AI 股看智谱、寒武纪、中际旭创、阿里、腾讯。"
