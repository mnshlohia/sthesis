"""Global pre-market cues, sector rotation, and macro proxies."""
from __future__ import annotations

from common import history, r
from technicals import ret

GLOBAL = {
    # India
    "Nifty 50": "^NSEI", "Nifty Bank": "^NSEBANK", "Sensex": "^BSESN", "India VIX": "^INDIAVIX",
    "Nifty Midcap 50": "^NSEMDCP50", "Nifty Next 50": "^NSMIDCP",
    # US
    "S&P 500": "^GSPC", "Nasdaq": "^IXIC", "Dow": "^DJI", "Russell 2000": "^RUT", "US VIX": "^VIX",
    "S&P fut": "ES=F", "Nasdaq fut": "NQ=F",
    # Asia
    "Nikkei": "^N225", "Hang Seng": "^HSI", "Kospi": "^KS11",
    # Macro
    "DXY": "DX-Y.NYB", "USD/INR": "USDINR=X", "US 10Y yield": "^TNX", "Brent": "BZ=F",
    "Gold": "GC=F", "Silver": "SI=F", "Bitcoin": "BTC-USD", "Ethereum": "ETH-USD",
    # Indian ADRs (overnight read-through)
    "INFY ADR": "INFY", "HDFC Bank ADR": "HDB", "ICICI ADR": "IBN", "Wipro ADR": "WIT",
}

SECTORS_IN = {
    "IT": "^CNXIT", "Bank": "^NSEBANK", "Auto": "^CNXAUTO", "Pharma": "^CNXPHARMA", "FMCG": "^CNXFMCG",
    "Metal": "^CNXMETAL", "Realty": "^CNXREALTY", "Energy": "^CNXENERGY", "Infra": "^CNXINFRA",
    "PSU Bank": "^CNXPSUBANK", "Media": "^CNXMEDIA",
}
SECTORS_US = {
    "Tech": "XLK", "Financials": "XLF", "Energy": "XLE", "Health": "XLV", "Cons Disc": "XLY",
    "Cons Staples": "XLP", "Industrials": "XLI", "Materials": "XLB", "Utilities": "XLU",
    "Real Estate": "XLRE", "Comm Svcs": "XLC", "Semis": "SMH",
}


def snapshot(mapping: dict[str, str]) -> dict:
    out = {}
    for name, sym in mapping.items():
        df = history(sym, "1y")
        if df is None or len(df) < 2:
            out[name] = {"symbol": sym, "error": "unavailable"}
            continue
        c = df["Close"]
        out[name] = {
            "symbol": sym, "last": r(c.iloc[-1]), "date": c.index[-1].date().isoformat(),
            "chg_1d_pct": ret(c, 1), "chg_1w_pct": ret(c, 5), "chg_1m_pct": ret(c, 21),
            "chg_3m_pct": ret(c, 63), "pct_from_52w_high": r((c.iloc[-1] / c.max() - 1) * 100),
        }
    return out


def sector_rotation(mapping: dict[str, str]) -> list[dict]:
    rows = [{"sector": k, **{x: v.get(x) for x in ("chg_1w_pct", "chg_1m_pct", "chg_3m_pct")}}
            for k, v in snapshot(mapping).items() if "error" not in v]
    return sorted(rows, key=lambda x: (x["chg_1m_pct"] or -999), reverse=True)


def run() -> dict:
    return {
        "global": snapshot(GLOBAL),
        "sectors_india_by_1m": sector_rotation(SECTORS_IN),
        "sectors_us_by_1m": sector_rotation(SECTORS_US),
        "notes": ["GIFT Nifty not on free feeds; use US futures + Asia + ADRs as the opening proxy.",
                  "NSE FII/DII and F&O data blocked from cloud (Akamai); not included."],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1)[:3000])
