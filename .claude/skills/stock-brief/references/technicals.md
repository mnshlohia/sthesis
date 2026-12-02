# Technical analysis playbook

From Murphy (Technical Analysis of the Financial Markets), Weinstein (Secrets for Profiting in Bull and Bear Markets), O'Neil (CAN SLIM), Minervini (Trend Template), Bulkowski (pattern base rates), Edwards & Magee. Technicals are about **timing and risk control**, not about what a company is worth.

## Hierarchy (higher beats lower)
1. **Stage / primary trend** (Weinstein, 30-week ≈ 150-day SMA)
   - Stage 1 basing · **Stage 2 advancing (only stage to buy/add)** · Stage 3 topping · Stage 4 declining (don't average down)
2. Relative strength vs benchmark (`rs_3m_vs_bench`, `rs_6m_vs_bench`): leaders keep leading. Negative 3m & 6m RS = laggard; needs a fundamental reason to hold.
3. Moving averages: price vs 50/200 DMA. Golden/death crosses are **lagging confirmations**, ~coin-flip as standalone signals; use for regime, not timing.
4. Momentum (RSI, MACD): context-dependent. In Stage 2, RSI 40–50 pullbacks are buy zones; RSI > 70 in strong trends can persist for weeks — overbought ≠ sell. In Stage 4, RSI < 30 "oversold" often gets more oversold.
5. Volume: breakouts need ≥ 1.5× (ideally 2×) 20-day average volume. Low-volume breakouts fail more often.

## Minervini Trend Template (all true = strong uptrend)
Price > 50 > 150 > 200 DMA · 200 DMA rising ≥ 1 month · price ≥ 30% above 52w low · within 25% of 52w high · RS positive.

## Useful context-JSON fields
- `support` / `resistance`: nearest swing low/high (120d). Within 2% → `near_support` / `near_resistance`.
- `stop_2atr`: price − 2×ATR14 — a volatility-aware stop for tactical positions. For long-term holdings, use thesis-invalidation instead of price stops, but **breaking 200 DMA in Stage 3→4 transition is a review trigger**.
- `bb_width_pctile_6m` ≤ 10 → volatility squeeze; a big move is likelier, direction unknown — wait for breakout with volume.
- `atr_pct`: daily noise. A 1-day move < 1× ATR is noise — don't comment on it.

## Base rates (be humble — Bulkowski/academic)
- Most chart patterns succeed only 55–70% of the time even when "confirmed"; failure is common. Probabilities in calls should reflect this.
- Momentum (12-1 month) is one of the most robust documented factors across markets, including India.
- Short-term reversal: last week's biggest losers mildly outperform next week — don't chase 1-day spikes.
- Support levels hold more often on first test than on 3rd/4th test.
- Gaps on earnings with volume tend to not fill quickly (drift); gaps on no news often fill.

## Translating to actions
| Situation | Action |
|---|---|
| Stage 2, pullback to 50 DMA / support, RSI 40–50, fundamentals OK | **Add on dip** at support |
| Stage 2, extended > 25% above 50 DMA, RSI > 75 | Hold; don't add; consider partial trim only if position overweight |
| Stage 3 (flat 150 DMA, failing rallies), fundamentals deteriorating | **Trim / review** |
| Stage 4, below falling 200 DMA | No averaging down; **review thesis**; exit if thesis also broken |
| 52w-high breakout on 2× volume | Strong; watchlist names become buy candidates |
| Volatility squeeze | Note it; wait |

## Crypto/gold
Same tools, but crypto ATR% is 2–4× equities — scale levels accordingly; gold responds to real yields, USD and central-bank buying more than to charts.
