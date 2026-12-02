# Fundamental analysis playbook

Distilled from Graham, Fisher, Buffett, Lynch, Munger, Damodaran, Mauboussin, Greenblatt, Mukherjea, Bakshi. Use as rules, not quotes.

## 1. Classify first (Lynch) — it sets what "good" looks like
| Category | Expect | Sell/review when |
|---|---|---|
| Slow grower (utilities, PSU) | 2–6% growth, dividends | dividend cut, payout > 100% |
| Stalwart (HUL, TCS, MSFT) | 8–15% growth, buy at fair P/E | P/E well above 5y median with growth slowing |
| Fast grower (Trent, NVDA) | 20%+ growth | growth decelerates 2 quarters in a row; P/E > 2× growth |
| Cyclical (metals, autos, banks partially) | earnings swing with cycle | **low P/E near peak earnings is a trap**; buy at high P/E near trough |
| Turnaround | survival → recovery | balance sheet not fixed in 4 quarters |
| Asset play | hidden value | catalyst doesn't appear in 2–3 years |

## 2. Quality (is it a good business?)
- **ROCE > 15% sustained** (Coffee Can bar; ROE alone flatters leveraged firms — always compare with ROCE). Banks/NBFCs: use ROA > 1.5% and ROE > 15% instead.
- **Cash conversion**: OCF / Net profit > 0.8 over 3–5 yrs. Persistent < 0.6 = earnings quality problem.
- **FCF positive** in most years; FCF yield > 3% for mature firms.
- Margins stable or expanding (pricing power = moat proxy). Gross margin volatility = commodity exposure.
- Interest coverage > 5×; D/E < 0.5 for non-financials (screener "Debt to equity"; yfinance `debt_to_equity` is in **%**, so 44 = 0.44×).
- Moat types (Buffett/Morningstar): brand, network effects, switching costs, cost advantage, regulatory licence. Name it or assume none.

## 3. Growth
- Revenue & EPS 3y/5y CAGR; Coffee Can: revenue growth ≥ 10% every year for 10 yrs + ROCE ≥ 15%.
- Quarterly: YoY revenue/EPS, margin change, and **guidance** tone in news. Two consecutive deceleration quarters in a fast grower = review.
- Earnings surprise + upward analyst revisions → post-earnings drift tends to persist weeks (academic PEAD effect).

## 4. Valuation (is the price sensible?)
- Compare P/E and EV/EBITDA to: (a) **own 5–10y median**, (b) sector peers, (c) growth (PEG < 1.5 reasonable, > 2.5 rich).
- **Reverse DCF (Mauboussin)**: ask "what growth does the current price imply?" Rule of thumb: at a 12% cost of equity (India) / 9% (US), a terminal-growth stock at P/E ≈ 1 / (r − g). P/E 50 in India implies ~10%+ growth for a decade+. Is that plausible?
- Earnings yield (1/PE) vs India 10Y (~6.5–7%) / US 10Y: when E/P < bond yield, you're paying for growth — demand evidence.
- Graham margin of safety: buy ideas with ≥ 25% discount to a conservative fair value; never pay for growth twice.
- Damodaran: every valuation is a story + numbers. State the story in one sentence; check if numbers fit (TAM, margins, reinvestment).
- Greenblatt Magic Formula: rank by earnings yield (EBIT/EV) + ROC; good screen, not a thesis.

## 5. Forensics & governance (critical for Indian small/midcaps — Bakshi, Mukherjea)
Red flags (any 2 → "Review thesis"):
- **Promoter pledge** > 10% or rising; promoter stake falling > 1pp/quarter without explanation.
- Frequent auditor resignation/change; qualified opinion.
- Large related-party transactions, loans to promoter entities, many subsidiaries with opaque ops.
- Receivables days or inventory days rising much faster than revenue.
- Contingent liabilities > 20% of net worth.
- OCF persistently below PAT; frequent "exceptional items"; capitalising expenses.
- Equity dilution (QIPs, warrants to promoters at low prices) without ROCE improvement.
- Scores: **Piotroski F ≥ 7** strong / ≤ 3 weak; **Altman Z < 1.8** distress (non-financials); **Beneish M > −1.78** possible manipulation.

## 6. Ownership signals
- Promoter buying in open market (SAST/PIT filings) = strong positive signal; selling small amounts is common, large blocks matter.
- FII + DII + MF rising together over 2–3 quarters = institutional accumulation.
- US: insider cluster buying (Form 4) > insider selling (usually routine). Short interest > 10% float = crowded bear case.

## 7. Analyst data
yfinance `analyst_consensus`/`target_mean` — consensus is lagging and herd-like. Use **revisions** direction and dispersion (target_high vs target_low), not the level. Upside to mean target > 30% with falling price often means targets haven't been cut yet.

## 8. Verdict scale for the brief
- **Strong**: quality ✓, growth ✓, valuation ≤ fair, no red flags
- **OK**: quality ✓ but valuation full, or growth slowing
- **Rich**: good business, price implies heroic growth
- **Weak**: quality or governance failing
- **n/a**: data missing (say which)
