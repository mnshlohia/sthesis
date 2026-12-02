"""Mutual fund NAVs from mfapi.in (free, sourced from AMFI). Use AMFI scheme code."""
from __future__ import annotations

import pandas as pd
import requests

from common import UA, cached, r


def nav_history(code: int | str) -> tuple[str, pd.Series] | None:
    def _f():
        j = requests.get(f"https://api.mfapi.in/mf/{code}", headers=UA, timeout=20).json()
        s = pd.Series({pd.to_datetime(d["date"], dayfirst=True): float(d["nav"]) for d in j["data"]}).sort_index()
        return j["meta"].get("scheme_name", str(code)), s

    return cached(f"mf_{code}", 12, _f)


def search(q: str) -> list[dict]:
    """Helper to find AMFI codes: python scripts/fetch_mf.py search 'parag parikh flexi direct'."""
    return requests.get("https://api.mfapi.in/mf/search", params={"q": q}, headers=UA, timeout=20).json()


def analyze(code) -> dict:
    res = nav_history(code)
    if not res:
        return {"error": "unavailable"}
    name, s = res

    def ago(days):
        past = s[s.index <= s.index[-1] - pd.Timedelta(days=days)]
        return r((s.iloc[-1] / past.iloc[-1] - 1) * 100) if len(past) else None

    yrs3 = ago(365 * 3)
    return {
        "scheme_name": name, "nav": r(s.iloc[-1], 4), "nav_date": s.index[-1].date().isoformat(),
        "ret_1d_pct": r((s.iloc[-1] / s.iloc[-2] - 1) * 100) if len(s) > 1 else None,
        "ret_1m_pct": ago(30), "ret_3m_pct": ago(91), "ret_1y_pct": ago(365),
        "cagr_3y_pct": r(((1 + yrs3 / 100) ** (1 / 3) - 1) * 100) if yrs3 is not None else None,
        "drawdown_from_peak_pct": r((s.iloc[-1] / s.tail(500).max() - 1) * 100),
        "series": s,  # stripped before JSON; used for portfolio correlation
    }


if __name__ == "__main__":
    import json, sys
    if sys.argv[1] == "search":
        print(json.dumps(search(" ".join(sys.argv[2:]))[:15], indent=1))
    else:
        a = analyze(sys.argv[1]); a.pop("series", None); print(json.dumps(a, indent=1))
