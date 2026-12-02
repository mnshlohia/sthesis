"""Shared helpers: paths, holdings loading, caching, yfinance wrapper.

All market data access goes through `history()` / `info()` here so the data
provider can be swapped (e.g. to a paid API) by editing one file.
"""
from __future__ import annotations

import datetime as dt
import json
import pickle
import time
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

TODAY = dt.date.today()


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_yaml(rel: str) -> dict:
    p = ROOT / rel
    return yaml.safe_load(p.read_text()) if p.exists() else {}


def load_holdings() -> dict:
    return load_yaml("portfolio/holdings.yaml")


def load_watchlist() -> list[dict]:
    return load_yaml("portfolio/watchlist.yaml").get("watchlist", []) or []


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=_json_default))


def _json_default(o):
    if isinstance(o, (dt.date, dt.datetime, pd.Timestamp)):
        return o.isoformat()
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def cached(key: str, max_age_hours: float, fn):
    """Return fn() result, cached on disk. On fetch failure, fall back to stale cache."""
    f = CACHE / f"{key}.pkl"
    if f.exists() and (time.time() - f.stat().st_mtime) < max_age_hours * 3600:
        return pickle.loads(f.read_bytes())
    try:
        val = fn()
        if val is not None:
            f.write_bytes(pickle.dumps(val))
        return val
    except Exception as e:  # noqa: BLE001 - free APIs fail in many ways
        if f.exists():
            print(f"[warn] {key}: fetch failed ({e}); using stale cache")
            return pickle.loads(f.read_bytes())
        print(f"[warn] {key}: fetch failed ({e}); no cache")
        return None


# ---------------------------------------------------------------- yfinance layer
def history(symbol: str, period: str = "2y", max_age_hours: float = 6) -> pd.DataFrame | None:
    import yfinance as yf

    def _f():
        df = yf.Ticker(symbol).history(period=period, auto_adjust=True)
        if df is None or df.empty:
            raise ValueError("empty history")
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"])
        df.index = pd.to_datetime(df.index).tz_localize(None)
        return df

    return cached(f"hist_{symbol}_{period}".replace("^", "_").replace("=", "_"), max_age_hours, _f)


def info(symbol: str, max_age_hours: float = 24 * 3) -> dict:
    import yfinance as yf

    def _f():
        i = yf.Ticker(symbol).info
        if not i:
            raise ValueError("empty info")
        return i

    return cached(f"info_{symbol}".replace("^", "_").replace("=", "_"), max_age_hours, _f) or {}


def r(x, n=2):
    """Round floats safely for JSON output."""
    try:
        if x is None or pd.isna(x):
            return None
        return round(float(x), n)
    except (TypeError, ValueError):
        return None
