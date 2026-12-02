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
