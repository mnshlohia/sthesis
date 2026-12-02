# Forecasts, probabilities & the trade plan — how to read and talk about them

## What the numbers are
- `forecast.portfolio[h]`: distribution of the portfolio's value change over 1M / 3M / 1Y **if nothing is traded**. Built from 10,000 resampled paths of real history (correlations and fat tails kept), with returns demeaned and replaced by conservative long-run expectations (`targets.yaml: expected_returns`) plus a small ±4%/yr tilt from each holding's score.
- `p5 … p95`: 5% of paths end below p5 ("bad case, 1-in-20"), 50% between p25 and p75 ("likely range"), p50 is the median.
- `p_up`: share of paths ending positive. For a diversified equity portfolio expect ~55–60% at 1M, ~60–65% at 3M, ~70% at 1Y. These are **base rates**: time in the market, not signal.
- `expected_shortfall_5pct_inr`: average loss *within* the worst 5% — the "how bad is bad" number.
- `holdings[x]["1M"]`: same per holding, with a price range. Use for "where can TCS be in a month".
- `stress`: worst historical 1M/3M windows at today's weights, plus factor shocks (Nifty −10%, Nasdaq −15%, rupee −5%, BTC −30%) via weekly betas.
- `risk_gate.status = too_risky_for_profile` → the 3M bad case exceeds Manish's tolerance; the brief must lead with de-risking.

## How to say it (and how not to)
- ✅ "Model odds: 58% the portfolio is up in a month; likely range −₹19k to +₹31k; 1-in-20 bad case −₹53k."
- ✅ "NVDA's 1-month range is $108–$218 (90% band) — wide; that's the point: it's a volatile position at 26% weight."
- ❌ "The portfolio will go up." ❌ "NVDA will hit $200." ❌ Treating 55% as a strong signal.
- Single-stock P(up) between 0.45 and 0.60 is **noise-level**; say "no edge either way" rather than inventing direction. Sizing, not prediction, is what changes outcomes.
- Wide bands are information: they tell Manish how much a position can hurt.

## Trade plan rules (from `decide.py`, Claude explains — never adds trades or changes quantities)
- Order of priority: 0 exit candidates → 1 cap breaches → 2 weak-score trims → 3 asset-class drift → 4 adds/redeploys.
- Cap breaches > 5pp are **staged** (half now, half next month): reduces timing regret and spreads tax.
- Adds require score ≥ 65, ≥ 2 strong pillars, valuation pillar ≥ 40 (never add to "Rich"), ≤ +3pp per day, asset class not over target.
- Sells show estimated tax (STCG/LTCG; ₹1.25L LTCG exemption note). If `defer_suggestion` exists, present it — waiting for LTCG often beats a marginal trim.
- Buys are **limit orders** near support; sells near resistance unless it's a cap breach (then near market).
- `before_vs_after` is the justification: show how the bad case and P(loss > 10%) change, and that the median barely moves. Trimming concentration is the one "free lunch".
- `parked_cash_note` → suggest a liquid fund / index fund until a qualified setup appears; never force a buy.
- `deferred_trades` → mention as "tomorrow's queue".
- Claude may **challenge** a trade in one line when news/context the engine can't see contradicts it (e.g. results tomorrow, a known corporate action). Say so explicitly; don't silently drop it.

## Sizing beats prediction (why the plan looks like this)
- Kelly/Tharp: with a small edge (55%), the optimal bet is small; with no edge, it's zero. Concentration > 10% in one stock needs exceptional, documented conviction.
- Most portfolio blow-ups come from one oversized position falling 50%, not from mediocre picks.
- Rebalancing harvests volatility (sell what ran, buy what lagged) only within an asset-class plan; it is not stock-picking.

## Calibration (journal) — read on Fridays
- `forecast_bands.coverage_25_75` should be ≈ 0.50 and `coverage_5_95` ≈ 0.90 over ≥ 30 resolved bands. Much lower → bands too narrow (raise vol); much higher → too wide.
- `recommendations.win_rate_1m/3m` (vs benchmark): > 0.55 over ≥ 20 trades = the engine adds value; < 0.45 = review pillar weights in `decide.py:WEIGHTS`. SELL win rate is the "avoided underperformance" rate.
- `brier_all` for explicit calls: < 0.20 good, 0.25 coin flip.
- Log any model change in `memory/decisions.md` with the evidence.
