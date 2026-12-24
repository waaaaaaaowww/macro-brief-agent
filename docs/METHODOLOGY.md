# Methodology — the brief, and why each rule exists

The agent's daily output has a fixed shape. This is deliberate: structure is what makes a
forecast auditable.

## 1. Structure (forward-first)

| § | Section | Constraint |
| --- | --- | --- |
| 0 | Core calls (week / month) | Each call has direction, band, probability, **falsifier** |
| 0.5 | Holding view (position-aware) | Lockup / dilution / catalyst calendar; short–medium–long scenarios |
| 0.6 | Watchlist | Futures long/short + AI stocks A/H, each with 1w / 1m bands |
| 1 | Three layers | Surface ≤ 1/4 of the note; middle = readings; deep = what sustains the regime and what ends it |
| 2 | What changed | Three items only + two observation lines (safe-haven flow, equity–bond overlap) |
| 3 | Week / month scenarios | A/B/C with probability and triggers |
| 4 | Actions | Conditional orders first |
| 5 | Review | What was forecast, what happened, deviation type, **one** calibration action |
| 6 | Ops | Data quality flags, misses, open questions |
| 7 | Forecast log | The exact numbers the next review will score |

### Three layers

- **Surface** — price, news, sentiment. If it exceeds a quarter of the note, it is a recap.
- **Middle** — *who is doing it*: TIPS, 10Y, CME FedWatch, TLT/SPY, positioning, southbound flows, national-team ETF ratio.
- **Deep** — *what keeps this regime alive, what observable threshold ends it, and which asset reacts first.*

A deep view without a Kill-Switch is an opinion. A Kill-Switch without a number is a hope.

## 2. Rules and the misses that created them

| Rule | Statement | Originating failure |
| --- | --- | --- |
| R1 Effective hit | Coverage ∧ width ≤ 1.5R ∧ \|edge−extreme\| ≤ 0.75R | Wide bands "hit" daily |
| R2 Baseline skill | Winkler vs `prev ± 0.75×ATR` | Hit-rate looked fine while skill was negative |
| R3 Week/month horizon | Core = 1w/1m; 1% daily = appendix | 1% bands scored 0/7 on a payrolls day |
| R4 Event-day exception | Day before FOMC/NFP/CPI: reference only, two-sided triggers | Payrolls day 0/7 |
| R5 Sell-off warning priced | If the note warns of distribution, lower band = `prev − 2.5×ATR` | Warned of a top, still missed −13.9% |
| R6 Probabilities from data | Quote CME/FRED with timestamps | Wrote 45% when CME said 94.1% |
| R7 Self-optimisation log | Every parameter change: what/why/expected/verification | Rules drifted without audit |
| R8 Deep-dive 8 sections | Calibrate facts → backdrop → root cause → transmission chain → linkage → status → scenarios → Kill-Switches | Notes became recap |
| R9 Equity–bond overlap is a flag | Report corr20 / spread_z / drawdown; never a standalone buy signal until proven | A seductive untested "bottom signal" |
| R10 Holding view | Lockup calendar and dilution are dated risk, not a vibe | "Long-term hold" ignored a 36.6% unlock |
| R11 Event probabilities daily update | Three tracked events: policy decision, pivot, domestic easing | Probability updates went stale |

## 3. Horizons and bands

- 1 week: `close ± 1 × ATR5`
- 1 month: `close ± 3 × ATR5`
- Daily appendix: `close ± 0.5%` (a 1% band), **scored but never the core call**; on event days it is reference-only.
- Because width is part of the score, there is no incentive to widen silently: a wider band hurts the Winkler term and the effective-hit test.

## 4. The self-optimisation loop

Every forecast lands in the ledger. Every miss produces a deviation type:

`direction | width | baseline price | event probability | data error`

One calibration action is chosen per miss and written to the optimisation log with an
expected effect and a verification date. Rules are never changed silently.

## 5. What "probability" means here

Scenario probabilities are subjective, updated by observable data, and — after enough
samples — checked with Brier-style event scoring (roadmap). Until then they are honest
priors, not statistical estimates.
