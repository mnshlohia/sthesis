"""Run every scan and write ONE JSON file Claude reads to write the brief.

  python scripts/build_context.py            # full run  -> data/context_YYYY-MM-DD.json
  python scripts/build_context.py --fast     # skip fundamentals + news (debugging)
"""
from __future__ import annotations

import datetime as dt
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import decide
import fetch_fundamentals
import forecast
import fetch_market
import fetch_mf
import fetch_news
import journal
import portfolio
import technicals
from common import ROOT, TODAY, history, load_holdings, load_watchlist, load_yaml, now_iso, r, write_json

BENCH = {"in_equity": "^NSEI", "etf": "^NSEI", "gold": "GC=F", "us_equity": "^GSPC", "crypto": "BTC-USD"}
LARGE_POSITION_PCT = 10
WATCH_DRAWDOWN_PCT = -20


def analyze_holding(h: dict, benches: dict, fast: bool) -> dict:
    out = {"holding": h}
    ac = h.get("asset_class")
    if ac in ("mf_equity", "mf_debt") and h.get("amfi_code"):
        mf = fetch_mf.analyze(h["amfi_code"])
        out["series"] = mf.pop("series", None)
        out["mf"] = mf
        out["price"] = {"price": mf.get("nav"), "chg_1d_pct": mf.get("ret_1d_pct"), "date": mf.get("nav_date")}
        if out["series"] is not None and len(out["series"]) > 260:  # trend/momentum from NAV history
            nav = out["series"]
            df = pd.DataFrame({"Open": nav, "High": nav, "Low": nav, "Close": nav, "Volume": 0.0})
            out["technicals"] = technicals.analyze(df, benches.get("^NSEI"))
        return out
    sym = h.get("yf")
    if not sym:
        out["error"] = "no yf symbol / amfi_code"
        return out
    df = history(sym, "5y")  # 5y for stress tests; technicals use the tail
    if df is None:
        out["error"] = f"no price data for {sym}"
        return out
    out["series"] = df["Close"]
    t = technicals.analyze(df, benches.get(BENCH.get(ac, "^NSEI")))
    out["technicals"] = t
    out["price"] = {"price": t["last_close"], "chg_1d_pct": t.get("chg_1d_pct"), "date": t["last_date"]}
    if not fast:
        if ac in ("in_equity", "us_equity"):
            out["fundamentals"] = fetch_fundamentals.run(h)
        out["news"] = fetch_news.for_holding(h)
    thesis = ROOT / "portfolio" / "thesis" / f"{h['symbol']}.md"
    if thesis.exists():
        out["thesis"] = thesis.read_text()[:1500]
    return out


def alerts(rows: list[dict], pf: pd.DataFrame) -> list[dict]:
    """Deterministic alert candidates. Claude ranks and explains them; it does not invent new numbers."""
    A = []
    w = pf.set_index("symbol")
    for x in rows:
        s = x["holding"]["symbol"]
        t = x.get("technicals") or {}
        for sig in t.get("signals", []):
            if sig in ("broke_below_200dma", "death_cross_5d", "near_support", "oversold_rsi", "outsized_1d_move",
                       "52w_high_breakout_on_volume", "reclaimed_200dma", "golden_cross_5d", "volume_spike"):
                A.append({"symbol": s, "type": sig, "severity": "high" if sig in ("broke_below_200dma", "outsized_1d_move") else "medium"})
        f = (x.get("fundamentals") or {})
        yf = f.get("yf", {})
        ne = yf.get("next_or_last_earnings")
        if ne:
            days = (dt.date.fromisoformat(ne) - TODAY).days
            if 0 <= days <= 7:
                A.append({"symbol": s, "type": "earnings_within_7d", "date": ne, "severity": "high"})
        sh = (f.get("screener") or {}).get("shareholding", {})
        prom = sh.get("Promoters", {})
        if (prom.get("qoq_change") or 0) <= -1:
            A.append({"symbol": s, "type": "promoter_stake_cut", "qoq_pp": prom["qoq_change"], "severity": "high"})
        if (f.get("screener") or {}).get("pledge_flag"):
            A.append({"symbol": s, "type": "promoter_pledge_flag", "severity": "high"})
        if s in w.index:
            wt, pnl = w.loc[s, "weight_pct"], w.loc[s, "pnl_pct"]
            if pd.notna(wt) and wt > LARGE_POSITION_PCT and x["holding"].get("asset_class") not in ("mf_equity", "mf_debt", "etf"):
                A.append({"symbol": s, "type": "position_over_10pct", "weight_pct": r(wt, 1), "severity": "medium"})
            if pd.notna(pnl) and pnl < WATCH_DRAWDOWN_PCT:
                A.append({"symbol": s, "type": "down_20pct_from_cost", "pnl_pct": r(pnl, 1), "severity": "medium"})
    return A


def scan_watchlist(benches: dict, fast: bool) -> list[dict]:
    out = []
    for wl in load_watchlist():
        df = history(wl["yf"], "2y")
        if df is None:
            continue
        t = technicals.analyze(df, benches.get(BENCH.get(wl.get("asset_class", "in_equity"), "^NSEI")))
        row = {"symbol": wl["symbol"], "why_watching": wl.get("why"), "buy_zone": wl.get("buy_zone"),
               "price": t["last_close"], "rsi14": t["rsi14"], "stage": t["stage"], "pct_from_52w_high": t["pct_from_52w_high"],
               "rs_3m_vs_bench": t.get("rs_3m_vs_bench"), "signals": t["signals"]}
        bz = wl.get("buy_zone")
        if bz and t["last_close"] and bz[0] <= t["last_close"] <= bz[1]:
            row["signals"].append("in_buy_zone")
        if not fast and wl.get("asset_class", "in_equity") in ("in_equity", "us_equity"):
            fy = fetch_fundamentals.yf_fundamentals(wl["yf"])
            row["fund"] = {k: fy.get(k) for k in ("pe_ttm", "pe_fwd", "roe", "debt_to_equity", "rev_growth_yoy", "upside_to_target_pct")}
        out.append(row)
    return sorted(out, key=lambda z: -len(z["signals"]))


def main(fast: bool = False) -> dict:
    hold = load_holdings()
    H = hold.get("holdings", [])
    started = now_iso()
    benches = {b: history(b, "2y") for b in set(BENCH.values())}
    usd = history("USDINR=X", "2y")
    usdinr = float(usd["Close"].iloc[-1]) if usd is not None else None

    with ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(lambda h: analyze_holding(h, benches, fast), H))

    prices = {x["holding"]["symbol"]: x.get("price") for x in rows}
    pf = portfolio.value_rows(H, prices, usdinr)
    series = {}
    for x in rows:
        s = x.pop("series", None)
        if s is not None:
            s = s.copy(); s.index = pd.to_datetime(s.index).normalize()
            if x["holding"].get("currency") == "USD" and usd is not None:
                s = s * usd["Close"].reindex(s.index).ffill()  # INR-investor returns incl. FX
            series[x["holding"]["symbol"]] = s
    nifty = benches["^NSEI"]["Close"] if benches.get("^NSEI") is not None else None
    cfg = load_yaml("portfolio/targets.yaml")
    alert_list = alerts(rows, pf)

    # Decide → forecast (with score tilt) → trade plan → forecast after trades
    scores, tplan = decide.run(rows, pf, alert_list, cfg, usdinr)
    factors = {}
    for sym in ("^NSEI", "^IXIC", "USDINR=X", "BTC-USD"):
        h5 = history(sym, "5y")
        if h5 is not None:
            factors[sym] = h5["Close"]
    fc = forecast.run(series, pf, factors, cfg.get("expected_returns"), {k: v["score"] for k, v in scores.items()})
    sims, cols = fc.pop("_sims"), fc.pop("_cols")
    w_after = tplan.pop("_weights_after"); cash_after = tplan.pop("_cash_after_inr")
    total_v = float(pf["value_inr"].sum())
    after = forecast.portfolio_dist(sims, cols, w_after, total_v, cash_frac=cash_after / total_v if total_v else 0)
    tplan["before_vs_after"] = {
        h: {"p_loss_gt10_before": fc["portfolio"][h]["p_loss_gt10"], "p_loss_gt10_after": after[h]["p_loss_gt10"],
            "p5_inr_before": fc["portfolio"][h]["inr"]["p5"], "p5_inr_after": after[h]["inr"]["p5"],
            "p50_inr_before": fc["portfolio"][h]["inr"]["p50"], "p50_inr_after": after[h]["inr"]["p50"]}
        for h in ("1M", "3M", "1Y")}
    tol = cfg.get("max_drawdown_tolerance_pct", 25)
    p5_3m = fc["portfolio"]["3M"]["pct"]["p5"]
    fc["risk_gate"] = {"tolerance_pct": tol, "bad_case_3m_pct": p5_3m,
                       "status": "ok" if p5_3m is None or p5_3m > -tol else "too_risky_for_profile"}
    for x in rows:
        s_ = x["holding"]["symbol"]
        x["decision"] = scores.get(s_)
        x["forecast"] = fc["holdings"].get(s_)

    as_of = hold.get("as_of")
    ctx = {
        "generated_at_utc": started, "date": TODAY.isoformat(), "weekday": TODAY.strftime("%A"),
        "holdings_as_of": str(as_of), "holdings_source": hold.get("source"),
        "holdings_age_days": (TODAY - dt.date.fromisoformat(str(as_of))).days if as_of else None,
        "usdinr": r(usdinr),
        "market": fetch_market.run(),
        "portfolio": {
            "summary": portfolio.summarize(pf),
            "positions": pf.round(2).to_dict("records"),
            "risk": portfolio.risk(pf, series, nifty),
            "tax": portfolio.tax_view(pf),
            "allocation_drift": portfolio.drift(pf, load_yaml("portfolio/targets.yaml").get("asset_class_targets", {})),
        },
        "holdings_detail": rows,
        "alerts": alert_list,
        "forecast": {k: v for k, v in fc.items() if k != "holdings"},
        "trade_plan": tplan,
        "watchlist_scan": scan_watchlist(benches, fast),
        "journal": journal.score(),
        "news_market": {} if fast else fetch_news.market(),
    }
    path = ROOT / "data" / f"context_{TODAY.isoformat()}.json"
    write_json(path, ctx)
    print(f"wrote {path.relative_to(ROOT)} | holdings={len(H)} alerts={len(ctx['alerts'])} trades={len(tplan['trades'])} "
          f"missing_prices={ctx['portfolio']['summary']['missing_prices']}")
    return ctx


if __name__ == "__main__":
    main(fast="--fast" in sys.argv)
