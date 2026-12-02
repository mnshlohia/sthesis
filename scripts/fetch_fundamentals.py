"""Fundamentals: yfinance (all equities) + screener.in (Indian equities: ROCE, holdings trend, pledge)."""
from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup

from common import UA, cached, info, r

YF_FIELDS = {
    "marketCap": "market_cap", "trailingPE": "pe_ttm", "forwardPE": "pe_fwd", "priceToBook": "pb",
    "pegRatio": "peg", "enterpriseToEbitda": "ev_ebitda", "returnOnEquity": "roe", "returnOnAssets": "roa",
    "debtToEquity": "debt_to_equity", "currentRatio": "current_ratio", "profitMargins": "net_margin",
    "operatingMargins": "op_margin", "grossMargins": "gross_margin", "revenueGrowth": "rev_growth_yoy",
    "earningsGrowth": "eps_growth_yoy", "earningsQuarterlyGrowth": "eps_growth_q_yoy",
    "freeCashflow": "fcf", "operatingCashflow": "ocf", "dividendYield": "div_yield",
    "heldPercentInsiders": "insider_pct", "heldPercentInstitutions": "inst_pct",
    "recommendationKey": "analyst_consensus", "numberOfAnalystOpinions": "analyst_count",
    "targetMeanPrice": "target_mean", "targetLowPrice": "target_low", "targetHighPrice": "target_high",
    "sector": "sector", "industry": "industry", "beta": "beta_5y", "shortPercentOfFloat": "short_pct_float",
}


def yf_fundamentals(symbol: str) -> dict:
    i = info(symbol)
    out = {v: (i.get(k) if isinstance(i.get(k), str) else r(i.get(k), 4)) for k, v in YF_FIELDS.items()}
    if out.get("fcf") and out.get("market_cap"):
        out["fcf_yield_pct"] = r(out["fcf"] / out["market_cap"] * 100)
    if out.get("target_mean") and i.get("currentPrice"):
        out["upside_to_target_pct"] = r((out["target_mean"] / i["currentPrice"] - 1) * 100)
    ed = i.get("earningsTimestamp") or i.get("earningsTimestampStart")
    if ed:
        import datetime as dt
        out["next_or_last_earnings"] = dt.datetime.fromtimestamp(ed, dt.timezone.utc).date().isoformat()
    return {k: v for k, v in out.items() if v is not None}


def _num(s: str):
    s = s.replace(",", "").replace("₹", "").replace("%", "").replace("Cr.", "").strip()
    m = re.search(r"-?\d+(\.\d+)?", s)
    return float(m.group()) if m else None


def screener(code: str) -> dict:
    """Parse screener.in company page. `code` = NSE symbol (e.g. TCS). Cached 3 days."""
    def _f():
        for suffix in ("consolidated/", ""):
            resp = requests.get(f"https://www.screener.in/company/{code}/{suffix}", headers=UA, timeout=20)
            if resp.status_code == 200:
                break
        resp.raise_for_status()
        s = BeautifulSoup(resp.text, "lxml")
        out: dict = {"source": resp.url}
        for li in s.select("#top-ratios li"):
            name = li.select_one(".name").get_text(strip=True)
            val = li.select_one(".value").get_text(" ", strip=True)
            out[name] = val if name == "High / Low" else _num(val)
        # Shareholding trend (quarterly): first table in #shareholding
        tbl = s.select_one("#shareholding table")
        if tbl:
            hdr = [th.get_text(strip=True) for th in tbl.select("thead th")][1:]
            hold = {}
            for tr in tbl.select("tbody tr"):
                cells = [td.get_text(strip=True) for td in tr.select("td")]
                if not cells:
                    continue
                label = cells[0].replace("+", "").strip()
                vals = [_num(x) for x in cells[1:]]
                if label in ("Promoters", "FIIs", "DIIs", "Public", "Government") and vals:
                    hold[label] = {"latest": vals[-1], "qoq_change": r(vals[-1] - vals[-2]) if len(vals) > 1 else None,
                                   "yoy_change": r(vals[-1] - vals[-5]) if len(vals) > 4 else None}
            out["shareholding"] = hold
            out["shareholding_as_of"] = hdr[-1] if hdr else None
        # Pros / cons that screener auto-generates (useful qualitative hints)
        out["pros"] = [li.get_text(" ", strip=True) for li in s.select(".pros li")][:5]
        out["cons"] = [li.get_text(" ", strip=True) for li in s.select(".cons li")][:5]
        # Pledge is mentioned in cons text when material
        out["pledge_flag"] = any("pledge" in c.lower() for c in out["cons"])
        return out

    return cached(f"screener_{code}", 72, _f) or {}


def run(holding: dict) -> dict:
    out = {}
    if holding.get("yf"):
        out["yf"] = yf_fundamentals(holding["yf"])
    if holding.get("asset_class") == "in_equity":
        out["screener"] = screener(holding.get("screener", holding["symbol"]))
    return out


if __name__ == "__main__":
    import json, sys
    print(json.dumps(run({"symbol": sys.argv[1], "yf": sys.argv[2], "asset_class": sys.argv[3]}), indent=1))
