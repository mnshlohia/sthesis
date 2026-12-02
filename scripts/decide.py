"""Buy/sell engine: score every holding, set target weights, produce an exact, tax-aware trade plan.

Deterministic by design: Claude explains and challenges the plan; it never invents trades or numbers.
Pillars (0-100 each, missing pillars are skipped and lower `confidence`):
  trend 30 · momentum 10 · quality 20 · valuation 20 · flags 10 · fit 10
"""
from __future__ import annotations

import math

import pandas as pd

from common import TODAY, r
from portfolio import LTCG_DAYS

WEIGHTS = {"trend": 30, "momentum": 10, "quality": 20, "valuation": 20, "flags": 10, "fit": 10}
STOCKS = ("in_equity", "us_equity")
LT_RATE = {"in_equity": 0.125, "mf_equity": 0.125, "etf": 0.125, "gold": 0.125, "us_equity": 0.125}
ST_RATE = {"in_equity": 0.20, "mf_equity": 0.20, "etf": 0.20}
CRYPTO_RATE = 0.30


def clamp(x, lo=0, hi=100):
    return max(lo, min(hi, x))


# ------------------------------------------------------------------ pillars
def p_trend(t: dict) -> float | None:
    if not t or t.get("stage") is None:
        return None
    s = {1: 50, 2: 85, 3: 40, 4: 15}[t["stage"]]
    s += 8 if (t.get("pct_vs_sma200") or 0) > 0 else -8
    if t.get("rs_6m_vs_bench") is not None:
        s += 8 if t["rs_6m_vs_bench"] > 0 else -8
    if t.get("rs_3m_vs_bench") is not None:
        s += 4 if t["rs_3m_vs_bench"] > 0 else -4
    return clamp(s)


def p_momentum(t: dict) -> float | None:
    rsi = (t or {}).get("rsi14")
    if rsi is None:
        return None
    if rsi > 75: s = 35
    elif rsi > 65: s = 55
    elif rsi >= 40: s = 65
    elif rsi >= 30: s = 45
    else: s = 60 if t.get("stage") == 2 else 30
    s += 10 if (t.get("macd_hist") or 0) > 0 else -5
    return clamp(s)


def p_quality(yf: dict, sc: dict, financial: bool) -> float | None:
    roce = sc.get("ROCE")
    roe = (yf.get("roe") * 100) if yf.get("roe") is not None else sc.get("ROE")
    ret = roe if financial else (roce if roce is not None else roe)
    if ret is None and not yf:
        return None
    s = 0
    if ret is not None:
        s += 35 if ret >= 20 else 25 if ret >= 15 else 10 if ret >= 10 else 0
    de = yf.get("debt_to_equity")
    s += 10 if financial else (20 if de is not None and de < 50 else 10 if de is not None and de < 100 else 0)
    om = yf.get("op_margin")
    s += 15 if om is not None and om > 0.15 else 8 if om is not None and om > 0.08 else 0
    s += 15 if (yf.get("fcf") or 0) > 0 or financial else 0
    g = yf.get("rev_growth_yoy")
    s += 15 if g is not None and g > 0.10 else 7 if g is not None and g > 0 else 0
    return clamp(s)


def p_valuation(yf: dict, sc: dict) -> float | None:
    pe = yf.get("pe_fwd") or yf.get("pe_ttm") or sc.get("Stock P/E")
    if pe is None:
        return 30 if yf else None  # loss-making or unknown
    g = yf.get("eps_growth_yoy") or yf.get("rev_growth_yoy")
    peg = pe / (g * 100) if g and g > 0.02 else None
    if peg is None: s = 55 if pe < 20 else 40 if pe < 35 else 25
    elif peg < 1: s = 80
    elif peg < 1.5: s = 65
    elif peg < 2.5: s = 45
    else: s = 25
    if pe > 80: s = min(s, 25)
    up = yf.get("upside_to_target_pct")
    if up is not None:
        s += 10 if up > 20 else -10 if up < 0 else 0
    return clamp(s)


def p_flags(sym: str, alerts: list[dict]) -> float:
    s = 80
    for a in alerts:
        if a["symbol"] != sym:
            continue
        s -= {"promoter_stake_cut": 40, "promoter_pledge_flag": 40, "earnings_within_7d": 10}.get(a["type"], 0)
    return clamp(s)


def p_fit(row: pd.Series, cfg: dict, sector_w: dict, class_drift: dict) -> float:
    cap = cap_for(row["asset_class"], cfg)
    w = row["weight_pct"] or 0
    s = 20 if w > cap else 50 if w > 0.8 * cap else 80
    if sector_w.get(row["sector"], 0) > cfg["max_sector_pct"] and row["asset_class"] in STOCKS:
        s -= 20
    d = class_drift.get(row["asset_class"], 0)
    s += -20 if d > 5 else 10 if d < -5 else 0
    return clamp(s)


def cap_for(asset_class: str, cfg: dict) -> float:
    if asset_class in STOCKS:
        return cfg["max_position_pct"]
    if asset_class == "crypto":
        return cfg.get("max_crypto_pct", 10)
    return 100.0  # diversified funds / gold governed by asset-class targets instead


# ------------------------------------------------------------------ scoring
def score_all(rows: list[dict], pf: pd.DataFrame, alerts: list[dict], cfg: dict) -> dict[str, dict]:
    pfi = pf.set_index("symbol")
    sector_w = pf[pf["asset_class"].isin(STOCKS)].groupby("sector")["weight_pct"].sum().to_dict()
    class_w = pf.groupby("asset_class")["weight_pct"].sum().to_dict()
    targets = cfg.get("asset_class_targets", {})
    class_drift = {k: class_w.get(k, 0) - v for k, v in targets.items()}
    out = {}
    for x in rows:
        h = x["holding"]; s = h["symbol"]
        if s not in pfi.index:
            continue
        t = x.get("technicals") or {}
        f = x.get("fundamentals") or {}
        yf, sc = f.get("yf") or {}, f.get("screener") or {}
        financial = "financ" in (yf.get("sector") or h.get("sector", "")).lower() or "bank" in (yf.get("industry") or "").lower()
        pil = {"trend": p_trend(t), "momentum": p_momentum(t), "fit": p_fit(pfi.loc[s], cfg, sector_w, class_drift)}
        if h.get("asset_class") in STOCKS:
            pil.update({"quality": p_quality(yf, sc, financial), "valuation": p_valuation(yf, sc), "flags": p_flags(s, alerts)})
        avail = {k: v for k, v in pil.items() if v is not None}
        wsum = sum(WEIGHTS[k] for k in avail)
        score = sum(WEIGHTS[k] * v for k, v in avail.items()) / wsum if wsum else None
        out[s] = {"score": r(score, 0), "pillars": {k: r(v, 0) for k, v in pil.items()},
                  "confidence": r(wsum / sum(WEIGHTS[k] for k in pil), 2) if pil else 0}
    return out


# ------------------------------------------------------------------ targets & trades
def desired_weight(score: float, cap: float) -> float:
    """Score → weight a stock deserves: 35→3%, 50→5%, 70→8%, 85+→cap."""
    pts = [(0, 0), (35, 3), (50, 5), (70, 8), (85, cap)]
    for (s0, w0), (s1, w1) in zip(pts, pts[1:]):
        if score <= s1:
            return min(cap, w0 + (w1 - w0) * (score - s0) / (s1 - s0))
    return cap


def _qty(asset_class: str, currency: str, value_local: float, price: float) -> float:
    q = value_local / price
    if asset_class == "crypto": return math.floor(q * 10000) / 10000
    if currency == "USD": return math.floor(q * 100) / 100  # INDmoney supports fractional US shares
    if asset_class.startswith("mf"): return round(q, 3)
    return math.floor(q)


def _tax(row: pd.Series, qty: float, price: float, fx: float, cfg: dict) -> dict:
    gain = (price - row["avg_cost"]) * qty * fx if row["avg_cost"] is not None else 0.0
    ac, days = row["asset_class"], row["days_held"]
    lt_days = LTCG_DAYS.get(ac)
    long_term = bool(lt_days and days is not None and days >= lt_days)
    if gain <= 0:
        return {"gain_inr": r(gain, 0), "term": "long" if long_term else "short", "est_tax_inr": 0,
                "note": "booked loss can offset gains" if ac != "crypto" else "crypto loss can't be set off"}
    if ac == "crypto":
        rate = CRYPTO_RATE
    elif long_term:
        rate = LT_RATE.get(ac, 0.125)
    else:
        rate = ST_RATE.get(ac, cfg.get("slab_rate", 0.30))
    d = {"gain_inr": r(gain, 0), "term": "long" if long_term else "short", "rate": rate, "est_tax_inr": r(gain * rate, 0)}
    if long_term and ac in ("in_equity", "mf_equity", "etf"):
        d["note"] = "may be fully covered by the ₹1.25L/yr LTCG exemption"
    if lt_days and days is not None and 0 < lt_days - days <= 60:
        d["days_to_ltcg"] = lt_days - days
    return d


def plan(rows: list[dict], pf: pd.DataFrame, scores: dict, cfg: dict, usdinr: float | None) -> dict:
    pfi = pf.set_index("symbol")
    tech = {x["holding"]["symbol"]: (x.get("technicals") or {}) for x in rows}
    hold = {x["holding"]["symbol"]: x["holding"] for x in rows}
    total = float(pf["value_inr"].sum())
    band = cfg.get("rebalance_band_pp", 2)
    targets = cfg.get("asset_class_targets", {})
    class_w = pf.groupby("asset_class")["weight_pct"].sum().to_dict()
    tw: dict[str, float] = {}
    reasons: dict[str, str] = {}
    prio: dict[str, int] = {}

    # 1) per-holding target from score, caps and pillar agreement
    for s, sc in scores.items():
        row = pfi.loc[s]
        ac, w = row["asset_class"], row["weight_pct"] or 0
        cap = cap_for(ac, cfg)
        if sc["score"] is None or row["price"] is None:
            continue
        pil = [v for v in sc["pillars"].values() if v is not None]
        weak, strong = sum(v < 45 for v in pil), sum(v >= 60 for v in pil)
        if w > cap + 0.5:
            excess = w - cap
            if excess > 5:  # big breach: stage it to cut timing regret and spread tax
                tw[s], prio[s] = w - excess / 2, 1
                reasons[s] = f"{w:.1f}% vs your {cap:.0f}% cap; step 1 of 2: trim half the excess now, rest next month"
            else:
                tw[s], prio[s] = cap, 1
                reasons[s] = f"{w:.1f}% of portfolio is above your {cap:.0f}% cap"
        elif ac in STOCKS:
            d = desired_weight(sc["score"], cap)
            if sc["score"] < 30 and (sc["pillars"].get("trend") or 100) < 30 and weak >= 3:
                tw[s], prio[s] = w / 2, 0
                reasons[s] = "exit candidate: weak on trend and at least 2 other pillars; halve now, reassess"
            elif w > d + band and weak >= 2 and sc["score"] < 50:
                tw[s], prio[s] = d, 2
                reasons[s] = f"score {sc['score']:.0f} supports ~{d:.1f}% weight; {weak} pillars weak"
            elif (w < d - band and strong >= 2 and sc["score"] >= 65 and (sc["pillars"].get("valuation") or 50) >= 40
                  and class_w.get(ac, 0) - targets.get(ac, 100) < band):
                tw[s], prio[s] = min(d, w + 3), 4
                reasons[s] = f"score {sc['score']:.0f} with {strong} strong pillars supports ~{d:.1f}%; {ac} not over target"

    # 2) asset-class drift (funds, gold, crypto)
    for ac, tgt in targets.items():
        drift = class_w.get(ac, 0) - tgt
        members = [s for s in scores if pfi.loc[s, "asset_class"] == ac]
        if abs(drift) <= max(5, band) or not members or ac in STOCKS:
            continue
        if drift < 0:  # under target: top up the best-scoring member, in 2 steps to avoid lump-sum timing risk
            best = max(members, key=lambda s: scores[s]["score"] or 0)
            cand = pfi.loc[best, "weight_pct"] - drift * 0.5
            tw[best] = max(tw.get(best, 0), cand)
        else:  # over target: cut the largest member by the full drift
            best = max(members, key=lambda s: pfi.loc[s, "weight_pct"])
            cand = max(0.0, pfi.loc[best, "weight_pct"] - drift)
            tw[best] = min(tw.get(best, 100), cand)
        prio[best] = min(prio.get(best, 3), 3)
        reasons[best] = f"{ac} is {drift:+.1f}pp vs your {tgt}% target"

    # 3) redeploy net sale proceeds into under-target asset classes (by shortfall)
    cur = {s: (pfi.loc[s, "weight_pct"] or 0) for s in scores}
    cash_pp = sum(cur[s] - w for s, w in tw.items() if w < cur[s]) - sum(w - cur[s] for s, w in tw.items() if w > cur[s])
    parked_pp = 0.0
    if cash_pp > band:
        after_cls: dict[str, float] = {}
        for s_ in scores:
            ac_ = pfi.loc[s_, "asset_class"]
            after_cls[ac_] = after_cls.get(ac_, 0) + tw.get(s_, cur[s_])
        short = {ac: tgt - after_cls.get(ac, 0) for ac, tgt in targets.items() if tgt - after_cls.get(ac, 0) > 0}
        tot_short = sum(short.values())
        for ac, gap in sorted(short.items(), key=lambda kv: -kv[1]):
            alloc = min(gap, cash_pp * gap / tot_short) if tot_short else 0
            members = [s_ for s_ in scores if pfi.loc[s_, "asset_class"] == ac]
            if ac in STOCKS:
                members = sorted([m for m in members if (scores[m]["score"] or 0) >= 65
                                  and (scores[m]["pillars"].get("valuation") or 50) >= 40],  # never add to "Rich" names
                                 key=lambda m: -(scores[m]["score"] or 0))
                for m in members:
                    room = min(cap_for(ac, cfg) - tw.get(m, cur[m]), cur[m] + 3.0 - tw.get(m, cur[m]), alloc)  # ≤ +3pp/day
                    if room > 0.5:
                        tw[m] = tw.get(m, cur[m]) + room; alloc -= room
                        prio.setdefault(m, 4); reasons.setdefault(m, f"redeploy trim proceeds: {ac} under target, score {scores[m]['score']:.0f}")
            elif members:
                m = max(members, key=lambda m: scores[m]["score"] or 0)
                tw[m] = tw.get(m, cur[m]) + alloc; alloc = 0
                prio.setdefault(m, 4); reasons.setdefault(m, f"redeploy trim proceeds: {ac} under target")
            parked_pp += max(alloc, 0)

    # 4) build trades
    trades = []
    for s, w_new in sorted(tw.items(), key=lambda kv: prio[kv[0]]):
        row = pfi.loc[s]; t = tech.get(s, {}); h = hold[s]
        fx = usdinr if row["currency"] == "USD" else 1.0
        delta_inr = (w_new - (row["weight_pct"] or 0)) / 100 * total
        if abs(delta_inr) < cfg.get("min_trade_inr", 2000):
            continue
        px = row["price"]
        side = "SELL" if delta_inr < 0 else "BUY"
        res, sup = t.get("resistance"), t.get("support")
        if side == "SELL":
            limit = res if res and 0 < (res / px - 1) < 0.03 and prio[s] > 1 else px
            cond = f"sell at ≥ {limit:,.2f}" if limit != px else "sell at market / near last price"
        else:
            limit = sup if sup and 0 < (1 - sup / px) < 0.05 else px * 0.99
            cond = f"buy at ≤ {limit:,.2f} (limit)"
        qty = _qty(row["asset_class"], row["currency"], abs(delta_inr) / fx, limit)
        if side == "SELL":
            qty = min(qty, row["qty"])
        if qty <= 0:
            continue
        val = qty * limit * fx
        tr = {"symbol": s, "side": side, "qty": qty, "price_condition": cond, "limit_price": r(limit),
              "currency": row["currency"], "value_inr": r(val, 0), "weight_now_pct": r(row["weight_pct"], 1),
              "weight_after_pct": r(w_new, 1), "reason": reasons[s], "score": scores[s]["score"],
              "priority": prio[s], "yf": h.get("yf"), "asset_class": row["asset_class"]}
        if side == "SELL":
            tr["tax"] = _tax(row, qty, limit, fx, cfg)
            if tr["tax"].get("days_to_ltcg") and prio[s] >= 2 and tr["tax"]["gain_inr"] > 0:
                tr["defer_suggestion"] = f"turns long-term in {tr['tax']['days_to_ltcg']} days; waiting cuts tax unless the thesis is broken"
        elif t.get("stop_2atr"):
            tr["invalidation"] = f"close below {t['stop_2atr']:,.2f} (2×ATR stop)"
        trades.append(tr)
    trades.sort(key=lambda t: (t["priority"], -t["value_inr"]))
    max_n = cfg.get("max_trades_per_day", 6)
    deferred = [{"symbol": t["symbol"], "side": t["side"], "value_inr": t["value_inr"]} for t in trades[max_n:]]
    trades = trades[:max_n]

    sells = sum(t["value_inr"] for t in trades if t["side"] == "SELL")
    buys = sum(t["value_inr"] for t in trades if t["side"] == "BUY")
    new_w = (pfi["value_inr"] / total * 100).to_dict()
    for t in trades:
        sign = -1 if t["side"] == "SELL" else 1
        new_w[t["symbol"]] = new_w[t["symbol"]] + sign * t["value_inr"] / total * 100
    cash_left = sells - buys
    return {
        "trades": trades,
        "sell_total_inr": r(sells, 0), "buy_total_inr": r(buys, 0),
        "net_cash_inr": r(cash_left, 0),
        "funding_note": ("trims fund all buys" if cash_left >= 0 else f"needs ₹{-cash_left:,.0f} of new money (or skip lowest-priority buy)"),
        "parked_cash_note": (f"≈{parked_pp:.1f}% of portfolio has no qualifying buy; park in a liquid fund or your Nifty index fund until a setup appears"
                             if parked_pp > 1 else None),
        "deferred_trades": deferred,
        "total_est_tax_inr": r(sum((t.get("tax") or {}).get("est_tax_inr", 0) for t in trades), 0),
        "_weights_after": new_w, "_cash_after_inr": max(cash_left, 0.0),
    }


def run(rows, pf, alerts, cfg, usdinr) -> tuple[dict, dict]:
    scores = score_all(rows, pf, alerts, cfg)
    return scores, plan(rows, pf, scores, cfg, usdinr)
