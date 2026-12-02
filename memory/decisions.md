# Decisions

## 2026-12-02 — Deterministic data layer + LLM synthesis
**Decision:** Python scripts compute all numbers into one context JSON; Claude only interprets.
**Why:** LLMs mis-compute indicators and hallucinate prices; traceability builds trust.
**Alternatives:** Pure-LLM with web search (fast to build, unreliable numbers); full app with DB (overkill for MVP).
**Outcome:** _tbd after 2 weeks of briefs_

## 2026-12-02 — Free data sources first
**Decision:** yfinance + mfapi.in + screener.in + RSS. NSE/SEC blocked from cloud → degrade gracefully.
**Why:** Validate usefulness before paying. Provider isolated in `common.py` for a later swap.
**Upgrade path:** Kite Connect (₹2k/mo) or a fundamentals API once a specific gap hurts.

## 2026-12-02 — Probabilistic, scored predictions
**Decision:** Every call = symbol, level, horizon, probability; logged and Brier-scored.
**Why:** Price prediction is unreliable; calibration feedback is the only honest way to learn where the skill has edge.

## 2026-12-02 — Holdings via INDmoney screenshots
**Decision:** Manual screenshot → holdings.yaml. INDmoney has no public API.
**Next:** Parse monthly NSDL/CDSL CAS email PDF (covers all Indian stocks + MFs) via Gmail; US stocks via INDmoney export.

## 2026-12-02 — Probability forecasts via correlated block bootstrap
**Decision:** 10k-path, 7-day block bootstrap of 3y INR daily returns; history demeaned and replaced by conservative asset-class priors (`targets.yaml: expected_returns`) + ±4%/yr score tilt; vol blended 50/50 recent EWMA and long-run.
**Why:** Keeps fat tails and cross-asset correlation (normal/Monte-Carlo with a covariance matrix understates crashes); demeaning stops extrapolating recent winners.
**Alternatives:** Gaussian MC (too thin-tailed), ML price models (no edge on free data, overfit), analyst targets (biased).
**Check:** Nifty-only sanity: 1M P(up) 57%, 5th pct −6.4% ≈ normal approximation. Calibration tracked in `journal/forecasts.csv`.

## 2026-12-02 — Deterministic, rules-based trade plan (`decide.py`)
**Decision:** 6-pillar score (trend 30, momentum 10, quality 20, valuation 20, flags 10, fit 10) → target weights under moderate risk caps (10% stock, 30% sector, asset-class targets, ±2pp band); staged trims for big cap breaches; proceeds redeployed by target gaps; adds blocked when valuation pillar < 40; ≤ +3pp/day; tax-aware; ≤ 6 trades/day.
**Why:** Exact, auditable, repeatable trades; Claude explains and may challenge but never invents. Every trade logged and scored vs benchmark at 1M/3M.
**Revisit:** after ≥ 20 scored recommendations — tune `WEIGHTS` only with evidence.
