"""Portfolio-level analytics: valuation in INR, P&L, allocation, concentration, risk, tax buckets."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from common import TODAY, r

# Indian tax holding-period thresholds (days) for long-term treatment. Post-July-2024 rules.
# Verify annually after the Union Budget; this is a reminder engine, not tax advice.
LTCG_DAYS = {"in_equity": 365, "mf_equity": 365, "etf": 365, "gold": 365, "us_equity": 730, "mf_debt": None,
             "crypto": None}
TAX_NOTE = {
    "in_equity": "STCG 20% / LTCG 12.5% above ₹1.25L/yr",
    "mf_equity": "STCG 20% / LTCG 12.5% above ₹1.25L/yr",
    "us_equity": "STCG slab / LTCG 12.5% after 24m; foreign tax credit via DTAA",
    "crypto": "Flat 30% + 1% TDS, losses can't be set off",
    "mf_debt": "Slab rate regardless of holding (post Apr-2023 purchases)",
}


def value_rows(holdings: list[dict], prices: dict, usdinr: float | None) -> pd.DataFrame:
    rows = []
    for h in holdings:
        p = prices.get(h["symbol"]) or {}
        px = p.get("price")
        fx = usdinr if h.get("currency", "INR") == "USD" else 1.0
        qty = h.get("qty") or h.get("units") or 0
        cost = h.get("avg_cost")
        val = px * qty * fx if px is not None and fx else None
        inv = cost * qty * fx if cost is not None and fx else None
        bd = h.get("buy_date")
        days = (TODAY - (bd if isinstance(bd, dt.date) else dt.date.fromisoformat(str(bd)))).days if bd else None
        rows.append({
            "symbol": h["symbol"], "asset_class": h.get("asset_class"), "sector": h.get("sector", "Unknown"),
            "geo": "US" if h.get("currency") == "USD" else "India", "currency": h.get("currency", "INR"),
            "qty": qty, "avg_cost": cost, "price": px, "value_inr": val, "invested_inr": inv,
            "chg_1d_pct": p.get("chg_1d_pct"), "days_held": days,
        })
    df = pd.DataFrame(rows)
    df["pnl_inr"] = df["value_inr"] - df["invested_inr"]
    df["pnl_pct"] = df["pnl_inr"] / df["invested_inr"] * 100
    tot = df["value_inr"].sum()
    df["weight_pct"] = df["value_inr"] / tot * 100 if tot else np.nan
    # Approximate CAGR per holding (single cash flow at buy_date). True XIRR needs transaction history.
    df["cagr_pct"] = [
        ((v / i) ** (365 / d) - 1) * 100 if v and i and d and d >= 180 else None
        for v, i, d in zip(df["value_inr"], df["invested_inr"], df["days_held"])
    ]
    return df


def tax_view(df: pd.DataFrame) -> dict:
    soon, harvest = [], []
    for _, x in df.iterrows():
        lt = LTCG_DAYS.get(x["asset_class"])
        if lt and x["days_held"] is not None and 0 < lt - x["days_held"] <= 60 and (x["pnl_inr"] or 0) > 0:
            soon.append({"symbol": x["symbol"], "days_to_ltcg": lt - x["days_held"], "unrealised_gain_inr": r(x["pnl_inr"], 0)})
        if (x["pnl_inr"] or 0) < 0 and x["asset_class"] != "crypto":
            harvest.append({"symbol": x["symbol"], "unrealised_loss_inr": r(x["pnl_inr"], 0),
                            "term": "long" if lt and (x["days_held"] or 0) >= lt else "short"})
    fy_end = dt.date(TODAY.year + (TODAY.month > 3), 3, 31)
    return {"approaching_ltcg_60d": soon, "tax_loss_harvest_candidates": sorted(harvest, key=lambda z: z["unrealised_loss_inr"]),
            "days_to_fy_end": (fy_end - TODAY).days, "rules": TAX_NOTE}


def risk(df: pd.DataFrame, series: dict[str, pd.Series], bench: pd.Series | None) -> dict:
    """Correlation, effective bets, beta and 1y drawdown of the *current* weights."""
    w = df.set_index("symbol")["weight_pct"].dropna() / 100
    rets = pd.DataFrame({k: s.pct_change() for k, s in series.items() if k in w.index}).dropna(how="all")
    rets = rets.ffill().tail(250).dropna(axis=1, thresh=150).fillna(0)
    out = {"hhi_effective_positions": r(1 / (w ** 2).sum(), 1) if len(w) else None,
           "top5_weight_pct": r(w.sort_values(ascending=False).head(5).sum() * 100, 1)}
    if rets.shape[1] >= 2:
        ww = w.reindex(rets.columns).fillna(0); ww = ww / ww.sum()
        corr = rets.corr()
        n = len(corr)
        out["avg_pairwise_corr"] = r((corr.values.sum() - n) / (n * n - n))
        pairs = [(a, b, corr.loc[a, b]) for i, a in enumerate(corr) for b in list(corr)[i + 1:]]
        out["most_correlated_pairs"] = [{"a": a, "b": b, "corr": r(c)} for a, b, c in sorted(pairs, key=lambda z: -z[2])[:3]]
        port = (rets * ww).sum(axis=1)
        eq = (1 + port).cumprod()
        out["ann_vol_pct"] = r(port.std() * np.sqrt(250) * 100, 1)
        out["max_drawdown_1y_pct"] = r((eq / eq.cummax() - 1).min() * 100, 1)
        out["ret_1y_current_weights_pct"] = r((eq.iloc[-1] - 1) * 100, 1)
        # 1-day 95% historical VaR in INR
        out["var95_1d_inr"] = r(-np.percentile(port, 5) * df["value_inr"].sum(), 0)
        if bench is not None:
            b = bench.pct_change().reindex(port.index).fillna(0)
            out["beta_vs_nifty"] = r(np.cov(port, b)[0, 1] / b.var())
            beq = (1 + b).cumprod()
            out["nifty_1y_pct_same_window"] = r((beq.iloc[-1] - 1) * 100, 1)
    return out


def drift(df: pd.DataFrame, targets: dict) -> list[dict]:
    if not targets:
        return []
    cur = df.groupby("asset_class")["weight_pct"].sum()
    return [{"asset_class": k, "target_pct": v, "actual_pct": r(cur.get(k, 0), 1), "drift_pp": r(cur.get(k, 0) - v, 1)}
            for k, v in targets.items()]


def summarize(df: pd.DataFrame) -> dict:
    by = lambda col: {k: r(v, 1) for k, v in df.groupby(col)["weight_pct"].sum().sort_values(ascending=False).items()}
    day_pnl = (df["value_inr"] * df["chg_1d_pct"].fillna(0) / (100 + df["chg_1d_pct"].fillna(0))).sum()
    return {
        "total_value_inr": r(df["value_inr"].sum(), 0), "total_invested_inr": r(df["invested_inr"].sum(), 0),
        "total_pnl_inr": r(df["pnl_inr"].sum(), 0),
        "total_pnl_pct": r(df["pnl_inr"].sum() / df["invested_inr"].sum() * 100) if df["invested_inr"].sum() else None,
        "day_pnl_inr_approx": r(day_pnl, 0),
        "by_asset_class": by("asset_class"), "by_sector": by("sector"), "by_geo": by("geo"),
        "top_gainers_1d": df.nlargest(3, "chg_1d_pct")[["symbol", "chg_1d_pct"]].to_dict("records"),
        "top_losers_1d": df.nsmallest(3, "chg_1d_pct")[["symbol", "chg_1d_pct"]].to_dict("records"),
        "missing_prices": df[df["price"].isna()]["symbol"].tolist(),
    }
