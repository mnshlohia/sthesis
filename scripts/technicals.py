"""Deterministic technical indicators + rule-based signals for one price series."""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import r


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def pivots(df: pd.DataFrame, lookback: int = 120, w: int = 5) -> tuple[float | None, float | None]:
    """Nearest swing-low support below and swing-high resistance above current price."""
    d = df.tail(lookback)
    px = d["Close"].iloc[-1]
    lows = d["Low"][(d["Low"] == d["Low"].rolling(2 * w + 1, center=True).min())]
    highs = d["High"][(d["High"] == d["High"].rolling(2 * w + 1, center=True).max())]
    sup = lows[lows < px].max() if (lows < px).any() else None
    res = highs[highs > px].min() if (highs > px).any() else None
    return sup, res


def weinstein_stage(close: pd.Series) -> int | None:
    """Approximate Stan Weinstein stage using the 150-day (30-week) SMA and its slope."""
    if len(close) < 180:
        return None
    sma = close.rolling(150).mean()
    slope = (sma.iloc[-1] / sma.iloc[-21] - 1) * 100  # ~1 month slope, %
    above = close.iloc[-1] > sma.iloc[-1]
    if above and slope > 0.5:
        return 2  # advancing
    if not above and slope < -0.5:
        return 4  # declining
    return 1 if close.iloc[-1] < close.rolling(250).max().iloc[-1] * 0.75 else 3  # base vs top


def ret(close: pd.Series, days: int) -> float | None:
    return r((close.iloc[-1] / close.iloc[-days - 1] - 1) * 100) if len(close) > days else None


def analyze(df: pd.DataFrame, bench: pd.DataFrame | None = None) -> dict:
    c = df["Close"]
    out: dict = {"last_close": r(c.iloc[-1]), "last_date": c.index[-1].date().isoformat()}
    if len(c) > 1:
        out["chg_1d_pct"] = ret(c, 1)
    out.update({"ret_1w_pct": ret(c, 5), "ret_1m_pct": ret(c, 21), "ret_3m_pct": ret(c, 63),
                "ret_6m_pct": ret(c, 126), "ret_1y_pct": ret(c, 250)})

    for n in (20, 50, 200):
        if len(c) >= n:
            sma = c.rolling(n).mean().iloc[-1]
            out[f"sma{n}"] = r(sma)
            out[f"pct_vs_sma{n}"] = r((c.iloc[-1] / sma - 1) * 100)

    rs_ = rsi(c)
    out["rsi14"] = r(rs_.iloc[-1], 1)
    ema12, ema26 = c.ewm(span=12).mean(), c.ewm(span=26).mean()
    macd = ema12 - ema26
    sig = macd.ewm(span=9).mean()
    out["macd_hist"] = r(macd.iloc[-1] - sig.iloc[-1], 3)
    out["macd_cross"] = ("bullish" if macd.iloc[-1] > sig.iloc[-1] and macd.iloc[-2] <= sig.iloc[-2]
                         else "bearish" if macd.iloc[-1] < sig.iloc[-1] and macd.iloc[-2] >= sig.iloc[-2] else None)

    a = atr(df).iloc[-1]
    out["atr14"] = r(a)
    out["atr_pct"] = r(a / c.iloc[-1] * 100)
    out["stop_2atr"] = r(c.iloc[-1] - 2 * a)

    bb_mid, bb_sd = c.rolling(20).mean(), c.rolling(20).std()
    width = (4 * bb_sd / bb_mid)
    if width.notna().sum() > 120:
        out["bb_width_pctile_6m"] = r((width.tail(126) < width.iloc[-1]).mean() * 100, 0)

    v = df["Volume"]
    if v.tail(20).mean() > 0:
        out["vol_vs_20d"] = r(v.iloc[-1] / v.tail(21).iloc[:-1].mean())

    hi, lo = c.tail(250).max(), c.tail(250).min()
    out["pct_from_52w_high"] = r((c.iloc[-1] / hi - 1) * 100)
    out["pct_from_52w_low"] = r((c.iloc[-1] / lo - 1) * 100)
    sup, res = pivots(df)
    out["support"], out["resistance"] = r(sup), r(res)
    out["stage"] = weinstein_stage(c)

    if bench is not None and len(bench) > 63:
        b = bench["Close"].reindex(c.index).ffill()
        for d, k in ((63, "rs_3m_vs_bench"), (126, "rs_6m_vs_bench")):
            if len(c) > d:
                out[k] = r(((c.iloc[-1] / c.iloc[-d - 1]) - (b.iloc[-1] / b.iloc[-d - 1])) * 100)
        rets = pd.concat([c.pct_change(), b.pct_change()], axis=1).dropna().tail(250)
        if len(rets) > 60:
            cov = rets.cov().iloc[0, 1]
            out["beta_1y"] = r(cov / rets.iloc[:, 1].var())

    out["signals"] = signals(out, c)
    return out


def signals(t: dict, c: pd.Series) -> list[str]:
    s = []
    g = t.get
    if g("rsi14") is not None:
        if g("rsi14") >= 70: s.append("overbought_rsi")
        if g("rsi14") <= 30: s.append("oversold_rsi")
    if g("sma50") and g("sma200") and len(c) > 205:
        s50 = c.rolling(50).mean(); s200 = c.rolling(200).mean()
        if s50.iloc[-1] > s200.iloc[-1] and (s50.iloc[-6:-1] <= s200.iloc[-6:-1]).any(): s.append("golden_cross_5d")
        if s50.iloc[-1] < s200.iloc[-1] and (s50.iloc[-6:-1] >= s200.iloc[-6:-1]).any(): s.append("death_cross_5d")
    if g("pct_vs_sma200") is not None and len(c) > 201:
        prev_above = c.iloc[-2] > c.rolling(200).mean().iloc[-2]
        if prev_above and g("pct_vs_sma200") < 0: s.append("broke_below_200dma")
        if not prev_above and g("pct_vs_sma200") > 0: s.append("reclaimed_200dma")
    if g("pct_from_52w_high") is not None and g("pct_from_52w_high") >= -1 and (g("vol_vs_20d") or 0) >= 1.5:
        s.append("52w_high_breakout_on_volume")
    if g("support") and t["last_close"] and (t["last_close"] - g("support")) / t["last_close"] * 100 < 2:
        s.append("near_support")
    if g("resistance") and t["last_close"] and (g("resistance") - t["last_close"]) / t["last_close"] * 100 < 2:
        s.append("near_resistance")
    if (g("bb_width_pctile_6m") or 100) <= 10: s.append("volatility_squeeze")
    if abs(g("chg_1d_pct") or 0) >= 3 * max(g("atr_pct") or 1, 0.5) / 2: s.append("outsized_1d_move")
    if g("macd_cross"): s.append(f"macd_{g('macd_cross')}_cross")
    if (g("vol_vs_20d") or 0) >= 2.5: s.append("volume_spike")
    return s
