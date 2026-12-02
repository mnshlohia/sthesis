# sthesis — personal portfolio analyst

Claude Code skill (`.claude/skills/stock-brief/`) that produces Manish's pre-market morning brief for an INDmoney portfolio (India + US stocks, MFs, gold, crypto) and emails it.

- **Architecture:** Python scripts compute every number → `data/context_<date>.json` → Claude interprets & writes `briefs/<date>.md` → HTML email via Gmail connector. Claude never invents figures (`scripts/check_numbers.py`).
- **Run:** `pip install -r requirements.txt && python scripts/build_context.py` then follow the skill.
- **Holdings:** `portfolio/holdings.yaml` (from INDmoney screenshots until a connector exists). Targets in `portfolio/targets.yaml`, theses in `portfolio/thesis/`.
- **Data (free):** yfinance (prices, fundamentals), mfapi.in (MF NAV), screener.in (Indian fundamentals/shareholding), Google News + ET + Mint RSS. NSE and SEC sites are blocked from cloud.
- **Forecast & trades:** `scripts/forecast.py` (bootstrap odds 1M/3M/1Y, stress tests) and `scripts/decide.py` (6-pillar score → exact tax-aware trade plan). Risk policy in `portfolio/targets.yaml` (moderate: 10% stock cap, 25% drawdown tolerance).
- **Journal:** `journal/` — calls (Brier), recommendations (win rate vs benchmark), forecast bands (coverage). This is how the skill earns trust.
- Swap data provider → edit only `scripts/common.py` (`history`, `info`).
- Log design decisions in `memory/decisions.md`.
