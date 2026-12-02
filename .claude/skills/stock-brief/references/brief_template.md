# Brief template (target: 3-minute phone read, ≤ 900 words)

```markdown
# 📈 Morning Brief — {Weekday, DD Mon YYYY}
> {One sentence: the single most important thing today.}

## TL;DR
- {Most important portfolio-specific item + action}
- {Market setup in one line: risk-on/off, expected Nifty open via proxy}
- {Second most important item or "nothing to do today — let compounding work"}

## Market setup
| Cue | Last | 1D | Read |
|---|---|---|---|
| S&P 500 / Nasdaq | | | |
| S&P fut | | | |
| Asia (Nikkei/Kospi/HSI) | | | |
| USD/INR · DXY | | | |
| US 10Y · Brent · Gold | | | |
| India VIX | | | |

- **Read:** {2 lines. What these imply for Nifty open and which of *your* sectors are exposed.}
- **Sector rotation (1M leaders/laggards):** {India top 3 / bottom 2; US top 2 / bottom 2} → {does your portfolio lean with or against it?}

## Portfolio — ₹{total_value} ({total_pnl_pct}% overall · day ≈ ₹{day_pnl})
- {Allocation one-liner: asset class % and drift vs target if > 5pp}
- {Risk one-liner: top-5 = X%, effective positions = N, 1y max DD = Y%, 1-day VaR95 ≈ ₹Z}

## 🔮 Where your portfolio can go (model odds, no trades)
| Horizon | P(up) | Likely range (25–75%) | Bad case (1-in-20) | Good case (1-in-20) |
|---|---|---|---|---|
| 1 month | {p_up}% | ₹{p25} to ₹{p75} | ₹{p5} | ₹{p95} |
| 3 months | | | | |
| 1 year | | | | |

- **Stress:** {worst historical 1M at today's weights} · {the biggest factor shock, e.g. "a Nasdaq −15% month ≈ −₹60k"}
- {If risk_gate = too_risky_for_profile: "⚠️ 3M bad case X% exceeds your 25% tolerance — the trade plan de-risks."}

## 🛒 Trade plan
1. **SELL {qty} {SYMBOL}** {price condition} · ≈₹{value} · tax ≈₹{tax} ({term}) — {reason in plain words}
2. **BUY {qty/₹} {SYMBOL}** {limit} · ≈₹{value} · invalid if {stop} — {reason}
(Max 6. Sells first. If none: "No trades — portfolio is within your rules.")

- **Net:** sells ₹{sell_total} · buys ₹{buy_total} · est. tax ₹{tax_total} · {funding/parked cash note}
- **Why:** 3M bad case ₹{p5_before} → ₹{p5_after}; P(loss >10%) {before}% → {after}%; median ₹{p50_before} → ₹{p50_after}.
- {Deferred to tomorrow: …} {Claude's one-line challenge if context contradicts a trade}

## ⚠️ Action alerts (ranked)
1. **{SYMBOL} — {what happened}.** {Why it matters in 1 line, with the numbers.} → **{Action with level}**
2. ...
(Max 5, excluding items already in the trade plan. If none: "No other action needed.")

## Holdings
| Holding | Px | vs cost | Wt | Score | P(up 1M) | 1M range (5–95%) | Verdict |
|---|---|---|---|---|---|---|---|
{Score = decide.py 0–100. Verdict must agree with the trade plan: Sell N / Buy N / Hold · Add < X · Trim > Y · Review.}

## 💡 Opportunities
- **{SYMBOL}** — {why now (signal + fundamental)}. Entry {zone}. Wrong if {invalidation}.
(Max 3, or "No new ideas today.")

## 🎯 Calls (logged)
| # | Call | Prob | By |
|---|---|---|---|
| | {e.g. Nifty closes above 26,000} | 60% | {date} |

## 📊 Scorecard
{Calls: resolved N, hit rate, Brier (0.25 = coin flip). Recommendations: win rate vs benchmark 1M/3M. Forecast bands: coverage 25–75% (target 50%) and 5–95% (target 90%). Say "not enough data yet" until ≥ 10 resolved.}

## 🧠 Bias check
{One line, specific: e.g. "3 of your 4 losers are down >30% and you haven't reviewed their thesis — sunk-cost risk."}

## Upcoming (next 7 days)
{Earnings of holdings, RBI/FOMC/CPI, LTCG dates, F&O expiry, holidays}

<small>Data: Yahoo Finance, AMFI via mfapi.in, screener.in, Google News/ET/Mint RSS · generated {UTC time} · holdings as of {date} · Not investment advice; verify before acting.</small>
```

Style rules: numbers with units (₹, $, %, pp); Indian number format for ₹ (1,23,456) is fine; bold the action, not the description; no adjectives like "massive", "crash" unless the number justifies it (>5% index move).

Weekend / holiday: if both markets were closed since last brief, send a short "Weekly review" instead: week performance vs Nifty/S&P, scorecard, thesis checks, next week's calendar.
