# Portfolio construction, risk & tax

Sources: Marks (risk = permanent loss), Taleb (avoid ruin), Tharp & Kelly (sizing), Bernstein/Swedroe (allocation), Indian Income-tax rules post Budget July 2024 (re-verify each Feb).

## Sizing rules (defaults — Manish can override in `portfolio/targets.yaml`)
- Single stock ≤ 10% of portfolio (≤ 5% for small caps, turnarounds, crypto per coin). Index funds/flexi-cap MFs exempt.
- Top-5 positions ≤ 50% unless deliberately concentrated.
- Sector ≤ 30% (count US Tech + Indian IT + Nasdaq funds together as "global tech").
- Crypto total ≤ 5–10%; gold 5–15% as a hedge (negative/low correlation in INR stress).
- Fractional Kelly: even with an edge, bet ≤ ½ Kelly. In practice: conviction scales position from 2% → 8%, never "all in".
- Add to winners (Stage 2, thesis intact) rather than averaging down losers (Stage 4).

## Diversification reality check
- `hhi_effective_positions` = 1/Σw² — 20 stocks with 3 large ones may behave like 6.
- `avg_pairwise_corr` > 0.5 = little diversification. Flagship MFs + Nifty index + large-cap banks often correlate > 0.75 — this is **overlap**, suggest consolidating.
- USD exposure is a hedge for an INR investor (INR depreciates ~3%/yr long-run) — US holdings returns in context are already converted to INR.

## Risk metrics in context
- `max_drawdown_1y_pct` of current weights: would Manish hold through this? If DD > 25% and he's uncomfortable, allocation is too aggressive.
- `var95_1d_inr`: on 1 in 20 days, expect to lose at least this much. Frame it in rupees.
- `beta_vs_nifty`: < 0.7 for a mostly-US portfolio is expected; don't misread as "low risk".

## Rebalancing
- Trigger when an asset class drifts > 5pp from target (or > 25% relative). Prefer rebalancing with **new money / SIPs** to avoid tax.
- Calendar check once a year (e.g. in March for tax harvesting alignment).

## Tax (India resident) — reminders, not advice
| Asset | Long-term after | LTCG | STCG |
|---|---|---|---|
| Listed Indian equity, equity MF, equity ETF | 12 months | 12.5% above ₹1.25L/yr exemption | 20% |
| Foreign (US) stocks | 24 months | 12.5% (no indexation) | slab |
| Gold ETF / gold MF (bought after Apr 2025 rules) | 12 months (ETF) / 24 months (FoF) | 12.5% | slab |
| SGB held to maturity | — | tax-free redemption | — |
| Debt MF (bought after 1 Apr 2023) | — | slab always | slab |
| Crypto (VDA) | — | flat 30% + 4% cess, 1% TDS, losses can't offset anything | same |

- **₹1.25L LTCG harvesting**: before 31 March, book LT gains up to ₹1.25L and rebuy (no wash-sale rule in India currently) — free step-up in cost.
- **Tax-loss harvesting**: book losses to offset gains (STCL offsets STCG & LTCG; LTCL offsets only LTCG; carry forward 8 yrs if ITR filed on time).
- Approaching-LTCG (`approaching_ltcg_60d`): avoid selling a winner a few weeks before it turns long-term unless thesis is broken.
- US stocks: dividends taxed 25% withholding in US, claim credit (Form 67). Schedule FA disclosure mandatory. LRS: TCS on remittances above ₹10L/yr.
