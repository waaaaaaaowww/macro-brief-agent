# Macro Brief Agent

**A daily macro & derivatives brief agent that keeps score.**

Most "AI reads the market" projects stop at a pretty summary. This one does the boring part that actually compounds: every forecast is written down, scored against a dumb baseline, and every rule change is traced to a specific miss. Three-layer analysis, explicit Kill-Switches, week/month horizons — not a news recap.

[![CI](https://github.com/waaaaaaaowww/macro-brief-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/waaaaaaaowww/macro-brief-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-v0.1%20preview-orange)

> Not investment advice. It is an accountability framework for an LLM agent that writes a daily pre-open brief.

![sample charts](examples/charts.png)

## What you get

- **Three-layer analysis** — surface (what moved, ≤1/4 of the note) / middle (flows, positioning, policy, FedWatch, TIPS) / deep (what keeps the regime alive and what ends it).
- **Week/month forecasts + Kill-Switches** — direction, band, probability, falsifier. Daily 1% windows are demoted to an appendix after they failed on event days.
- **A forecast ledger (DuckDB)** — coverage, *effective hits*, average width, Winkler score, and skill vs a `prev_close ± 0.75×ATR` baseline.
- **Candour rules derived from real misses** — e.g. "when you warn of a sell-off, the lower band must price it in" (`prev_close − 2.5×ATR`).
- **Position-aware view** — for a tracked position, a lockup/dilution/catalyst calendar; short/medium/long scenarios before and after the unlock.
- **Regime signals** — safe-haven bond flow (TLT/SPY), equity–bond overlap (coverage-tested, not oversold), real 10Y TIPS, China national-team ETF ratio.
- **Watchlists with predictions** — futures trend/volume scan (long/short) and an AI-stock A/H watchlist, each with 1-week / 1-month bands computed from ATR.
- **Agent-native** — one portable system prompt; works with DeepSeek Harness (DSH), Claude Code, Codex or any tool-using agent.

## Why another finance repo?

| Project | What it is great at | What it does **not** do |
| --- | --- | --- |
| OpenBB (76k★) | Open data platform, many asset classes | No forecast accountability loop |
| daily_stock_analysis (77k★) | LLM analysis dashboard + push | No scored forecasts / no calibration |
| TradingAgents / -CN (33k★) | Multi-agent debate | Debate ≠ measurable accuracy; no ledger |
| FinGPT (22k★) | Financial LLM fine-tuning | Not a daily workflow |
| **Macro Brief Agent** | **Forecast ledger, effective-hit scoring, Kill-Switches, candour rules, holding view** | Not a data platform; bring your own feeds |

The wedge is **accountability**: this repo is small, but it answers "was the agent right, and did the rule change make it better?"

## The rules that make it honest

Every rule comes from a specific failure (the whole point):

| Rule | What it says | Failure that created it |
| --- | --- | --- |
| **Effective hit** | Coverage **and** width ≤1.5× realised range **and** each edge within 0.75× realised range | Wide bands were "hitting" every day |
| **Baseline skill** | Report Winkler vs `prev_close ± 0.75×ATR` | Hit-rate alone hides a useless forecaster |
| **Week/month horizons** | Core output is 1 week / 1 month; daily 1% band is only a pre-open appendix | 1% daily bands scored 0/7 on a payrolls day |
| **Event-day exception** | The day before FOMC/NFP/CPI: pre-open reference only + both-direction triggers | 0/7 on 2026-12-04 (US payrolls) |
| **Kill-Switch** | Each deep view has an observable threshold that kills it | Narrative survived contradicting data |
| **Sell-off warning must be priced** | If the note says "distribution risk", lower band = `prev_close − 2.5×ATR` | Warned of a top, kept a too-high lower band, missed −13.9% |
| **Event probability from data** | Quote CME/FRED; never infer | Wrote 45% for a December hike when CME said 94.1% |
| **Self-optimisation log** | Every rule change records: what/why/expected/verification | Rules drifted with no audit trail |
| **Three-layer structure** | Surface ≤1/4; deep layer answers "what ends this?" | Notes became a recap of yesterday |

## Quickstart

```bash
git clone https://github.com/waaaaaaaowww/macro-brief-agent
cd macro-brief-agent
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests      # 7 tests, ~0.01s

# 1) Forecast ledger
python3 scripts/ledger.py init
python3 scripts/ledger.py pred --date 2026-12-22 --asset AU0 --low 765 --high 820
python3 scripts/ledger.py actual --date 2026-12-22 --asset AU0 --open 786.84 --high 795.9 --low 777.8 --close 778.32
python3 scripts/ledger.py score --date 2026-12-22
python3 scripts/ledger.py report --days 30

# 2) Signals (free feeds, no key)
python3 scripts/check_calendar.py            # weekday / trading-day self-check (CN)
python3 scripts/check_trade_day.py           # dual-market gate: mainland / HK
python3 scripts/futures_trend_scan.py 5      # long/short futures by trend + volume
python3 scripts/fetch_safehaven.py           # TLT/SPY safe-haven flow flag
python3 scripts/fetch_equity_bond_overlap.py # CSI300 TR vs bond-fund index overlap
python3 scripts/fetch_tips.py                # 10Y TIPS (real rate), TE primary + FRED fallback

# 3) Charts from your own raw files
python3 scripts/make_charts.py ./out         # expects data/raw/au0_daily.json etc.
```

Minimal Python: 3.11+. Core scoring uses only the standard library; `duckdb`, `matplotlib`, `numpy`, `pandas` are for the ledger/charts.

## Layout

```
briefscore/        scoring primitives (coverage, effective hit, Winkler, baseline)
scripts/           data + signal + ledger + chart tools (curl-based, free feeds)
prompts/           portable system prompt, deep-dive template
skills/macro-brief/  agent skill wrapper (DSH / Claude Code compatible SKILL.md)
docs/              methodology, scoring, holding view, publishing & launch kit
watchlist.yaml     futures + AI-stock watchlists (edit to taste)
tests/             unit tests for the scoring rules
examples/          sample brief, chart
```

## Scoring (the part to steal)

For prediction `[low, high]` vs realised `[L, H]` and close `c`:

- `coverage = low ≤ c ≤ high`
- `effective = coverage ∧ (high−low) ≤ 1.5(H−L) ∧ |low−L| ≤ 0.75(H−L) ∧ |high−H| ≤ 0.75(H−L)`
- `Winkler(α=0.2) = (high−low) + (2/α)·max(low−c, 0) + (2/α)·max(c−high, 0)`
- `baseline = prev_close ± 0.75 × ATR5`; report `baseline Winkler − model Winkler` as skill (positive = beats baseline)

Example from the ledger: 2026-11-20 gold predicted `790–819`, realised close `768.56` → Winkler `243.4`, baseline `790.33–818.31` → `245.7`; both fail — but the numbers make the failure comparable instead of a vibe.

## Watchlists

`watchlist.yaml` ships a starting set:

- **Futures** — long: urea, soda ash, glass, PVC, butadiene rubber; short: eggs, apples, hogs, nickel, rapeseed oil; macro/new: copper, crude, tin, lithium carbonate, polysilicon, corrugated paper.
- **AI equities** — A: Cambricon, Hygon, Zhongji Innolight, Eoptolink, iFlytek, Kingsoft Office, Foxconn Industrial, Inspur, SMIC, Hua Hong; HK: Zhipu, Alibaba, Tencent, Baidu, SenseTime, SMIC, Hua Hong, Xiaomi, Lenovo, Phancy.

Predictions are derived as ±1×ATR5 (1 week) / ±3×ATR5 (1 month) — raw inputs, not recommendations.

## Use it with your agent

1. Paste `prompts/SYSTEM_PROMPT.md` into your agent's instructions, or drop `skills/macro-brief/SKILL.md` into `~/.dsh/skills/` (DSH) / your Claude Code skills folder.
2. Optional skill pack: [anthropics/financial-services](https://github.com/anthropics/financial-services) (MIT) — `/dcf`, `/earnings`, `/comps`, `/one-pager`. We renamed them `fin-*` in DSH.
3. Ask for today's brief. The prompt forces the structure, the ledger call and the appendix.

## Data sources & honesty

| Need | Free source | Notes |
| --- | --- | --- |
| CN futures / indices | Sina (`hq.sinajs.cn`, `stock2.finance.sina.com.cn`) | Referer header required; GBK |
| HK quotes / K-lines | Tencent (`web.ifzq.gtimg.cn`) | |
| US macro | Trading Economics scrape + FRED CSV fallback | TIPS can lag 1–2 days — surface `lag_days` |
| CN official futures data | [HiThink Financial API](https://github.com/Hithink-Tech-Org/Financial-API) | Optional; bring your own key; see script |

Known limits, stated up front: free endpoints break (we saw SSL/404/host-rotation issues); the equity–bond overlap signal is **unproven** (6 episodes; 20-day forward mean negative) — it is a research flag, not a trading rule; 1% daily bands fail on event days by construction.

## Roadmap

- [ ] Intraday time-stamped snapshots for event days
- [ ] Multi-asset ledger export (CSV/Parquet) + Grafana/Notion template
- [ ] Calibration curves (PIT) for event probabilities
- [ ] Optional LLM provider adapters (DeepSeek / Claude / OpenAI) with cost accounting
- [ ] Agent-friendly MCP server exposing `scan`, `score`, `signals`

## Contributing

Issues and PRs welcome — especially: new free data sources with fallbacks, more unit tests on scoring, and post-mortems where the framework failed. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributors

- **[@bhumika-231206](https://github.com/bhumika-231206)** — event probability scoring: Brier score + five reliability bins ([#5](https://github.com/waaaaaaaowww/macro-brief-agent/pull/5)). First external contribution.

## License

MIT. See [LICENSE](LICENSE). Use it, fork it, rename it — a link back is appreciated.
