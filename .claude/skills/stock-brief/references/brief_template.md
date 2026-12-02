# Brief template (target: 2-minute phone read, ≤ 700 words)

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

## ⚠️ Action alerts (ranked)
1. **{SYMBOL} — {what happened}.** {Why it matters in 1 line, with the numbers.} → **{Action with level}**
2. ...
(Max 5. If none: "No action needed.")

## Holdings
| Holding | Px | 1D | vs cost | Stage | RSI | Fund. | Verdict |
|---|---|---|---|---|---|---|---|
{Fund. = one word: Strong / OK / Weak / Rich (expensive) / n/a. Verdict = Hold · Add < X · Trim > Y · Review · Exit?}

## 💡 Opportunities
- **{SYMBOL}** — {why now (signal + fundamental)}. Entry {zone}. Wrong if {invalidation}.
(Max 3, or "No new ideas today.")

## 🎯 Calls (logged)
| # | Call | Prob | By |
|---|---|---|---|
| | {e.g. Nifty closes above 26,000} | 60% | {date} |

## 📊 Scorecard
{Resolved this week: N, hit rate, Brier (lower is better; 0.25 = coin flip). One line on calibration drift.}

## 🧠 Bias check
{One line, specific: e.g. "3 of your 4 losers are down >30% and you haven't reviewed their thesis — sunk-cost risk."}

## Upcoming (next 7 days)
{Earnings of holdings, RBI/FOMC/CPI, LTCG dates, F&O expiry, holidays}

<small>Data: Yahoo Finance, AMFI via mfapi.in, screener.in, Google News/ET/Mint RSS · generated {UTC time} · holdings as of {date} · Not investment advice; verify before acting.</small>
```

Style rules: numbers with units (₹, $, %, pp); Indian number format for ₹ (1,23,456) is fine; bold the action, not the description; no adjectives like "massive", "crash" unless the number justifies it (>5% index move).

Weekend / holiday: if both markets were closed since last brief, send a short "Weekly review" instead: week performance vs Nifty/S&P, scorecard, thesis checks, next week's calendar.
