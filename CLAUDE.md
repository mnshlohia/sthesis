# sthesis — personal portfolio analyst

Claude Code skill (`.claude/skills/stock-brief/`) that produces Manish's pre-market morning brief for an INDmoney portfolio (India + US stocks, MFs, gold, crypto) and emails it.

- **Architecture:** Python scripts compute every number → `data/context_<date>.json` → Claude interprets & writes `briefs/<date>.md` → HTML email via Gmail connector. Claude never invents figures (`scripts/check_numbers.py`).
- **Run:** `pip install -r requirements.txt && python scripts/build_context.py` then follow the skill.
- **Holdings:** `portfolio/holdings.yaml` (from INDmoney screenshots until a connector exists). Targets in `portfolio/targets.yaml`, theses in `portfolio/thesis/`.
- **Data (free):** yfinance (prices, fundamentals), mfapi.in (MF NAV), screener.in (Indian fundamentals/shareholding), Google News + ET + Mint RSS. NSE and SEC sites are blocked from cloud.
- **Journal:** `journal/predictions.csv` — every call is logged and Brier-scored; this is how the skill earns trust.
- Swap data provider → edit only `scripts/common.py` (`history`, `info`).
- Log design decisions in `memory/decisions.md`.
