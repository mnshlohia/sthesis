"""Track record: three ledgers, all auto-scored. This is how the skill earns (or loses) trust.

  predictions.csv      probabilistic price calls  → Brier score + calibration by probability bucket
  recommendations.csv  every BUY/SELL from the trade plan → did it beat the benchmark after 1M / 3M?
  forecasts.csv        1M price bands per holding → does reality land in the 25–75% band ~50% and 5–95% ~90%?

Usage:
  python scripts/journal.py add '[{"symbol":"INFY.NS","kind":"close_above","level":1500,"horizon_days":5,"prob":0.65,"statement":"INFY holds 1500"}]'
  python scripts/journal.py log-plan        # log today's trade plan + forecast bands from data/context_<today>.json
  python scripts/journal.py score           # resolve everything due; prints scorecard JSON
Kinds for `add`: close_above | close_below | manual (resolve manual ones by editing the CSV).
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import pandas as pd

from common import ROOT, TODAY, history, r

J = ROOT / "journal"
F = J / "predictions.csv"
FR = J / "recommendations.csv"
FF = J / "forecasts.csv"
COLS = ["id", "date_made", "symbol", "kind", "level", "horizon_date", "prob", "statement",
        "resolved", "outcome", "resolved_close", "brier"]
RCOLS = ["date_made", "symbol", "side", "price_at_rec", "bench", "reason",
         "ret_1m", "bench_1m", "win_1m", "ret_3m", "bench_3m", "win_3m"]
FCOLS = ["date_made", "symbol", "horizon_date", "p5", "p25", "p75", "p95", "close_at_horizon", "in_50", "in_90"]


def _load(path, cols) -> pd.DataFrame:
    if path.exists():
        df = pd.read_csv(path)
        for c in cols:
            if c not in df:
                df[c] = None
        return df[cols]
    return pd.DataFrame(columns=cols)


def _cal(days_trading: int) -> dt.date:
    return TODAY + dt.timedelta(days=days_trading * 7 // 5 + 1)


def _close_on(symbol: str, day: dt.date, period: str = "2y") -> float | None:
    h = history(symbol, period)
    if h is None:
        return None
    c = h["Close"][h.index.date <= day]
    return float(c.iloc[-1]) if len(c) else None


# ------------------------------------------------------------------ predictions
def add(calls: list[dict]) -> None:
    df = _load(F, COLS)
    start = int(pd.to_numeric(df["id"]).max()) + 1 if len(df) else 1
    new = [{"id": start + i, "date_made": TODAY.isoformat(), "symbol": c["symbol"], "kind": c["kind"],
            "level": c.get("level"), "horizon_date": c.get("horizon_date", _cal(int(c.get("horizon_days", 5))).isoformat()),
            "prob": float(c["prob"]), "statement": c["statement"], "resolved": False} for i, c in enumerate(calls)]
    pd.concat([df, pd.DataFrame(new)], ignore_index=True)[COLS].to_csv(F, index=False)
    print(f"logged {len(new)} calls")


def _score_predictions() -> dict:
    df = _load(F, COLS)
    if df.empty:
        return {"total_resolved": 0, "open": 0}
    df["resolved"] = df["resolved"].astype(str).str.lower().eq("true")
    for idx, x in df[(~df["resolved"]) & (df["kind"] != "manual")].iterrows():
        hz = dt.date.fromisoformat(str(x["horizon_date"]))
        if hz > TODAY:
            continue
        close = _close_on(x["symbol"], hz, "6mo")
        if close is None:
            continue
        hit = close > x["level"] if x["kind"] == "close_above" else close < x["level"]
        df.loc[idx, ["resolved", "outcome", "resolved_close"]] = [True, int(hit), r(close)]
    done = df[df["resolved"]].copy()
    if not done.empty:
        done["brier"] = (done["prob"].astype(float) - done["outcome"].astype(float)) ** 2
        df.loc[done.index, "brier"] = done["brier"].round(4)
    df.to_csv(F, index=False)
    recent = done[pd.to_datetime(done["horizon_date"]) >= pd.Timestamp(TODAY - dt.timedelta(days=7))]
    buckets = {}
    if len(done) >= 5:
        done["bucket"] = (done["prob"].astype(float) * 10).round().clip(5, 9) / 10
        buckets = {str(k): {"n": int(len(g)), "hit_rate": r(g["outcome"].astype(float).mean())} for k, g in done.groupby("bucket")}
    return {
        "total_resolved": int(len(done)), "open": int((~df["resolved"]).sum()),
        "brier_all": r(done["brier"].mean(), 3) if len(done) else None, "brier_baseline_coinflip": 0.25,
        "hit_rate_all": r(done["outcome"].astype(float).mean()) if len(done) else None,
        "calibration_by_prob": buckets,
        "resolved_last_7d": recent[["id", "statement", "prob", "outcome", "resolved_close"]].to_dict("records"),
    }


# ------------------------------------------------------------------ recommendations & bands
def log_plan(ctx_path: str | None = None) -> None:
    path = ctx_path or ROOT / "data" / f"context_{TODAY.isoformat()}.json"
    ctx = json.loads(open(path).read())
    recs = _load(FR, RCOLS)
    n_r = 0
    for t in ctx.get("trade_plan", {}).get("trades", []):
        if not t.get("yf"):
            continue  # mutual funds: no daily ticker to score against
        if ((recs["date_made"] == TODAY.isoformat()) & (recs["symbol"] == t["yf"]) & (recs["side"] == t["side"])).any():
            continue
        bench = "^GSPC" if t["asset_class"] == "us_equity" else "^NSEI"
        recs.loc[len(recs)] = {"date_made": TODAY.isoformat(), "symbol": t["yf"], "side": t["side"],
                               "price_at_rec": t["limit_price"], "bench": bench, "reason": t["reason"]}
        n_r += 1
    recs.to_csv(FR, index=False)

    bands = _load(FF, FCOLS)
    n_f = 0
    for x in ctx.get("holdings_detail", []):
        sym, fc = x["holding"].get("yf"), (x.get("forecast") or {}).get("1M", {})
        p = fc.get("price")
        if not sym or not p or ((bands["date_made"] == TODAY.isoformat()) & (bands["symbol"] == sym)).any():
            continue
        bands.loc[len(bands)] = {"date_made": TODAY.isoformat(), "symbol": sym, "horizon_date": _cal(21).isoformat(),
                                 "p5": p["p5"], "p25": p["p25"], "p75": p["p75"], "p95": p["p95"]}
        n_f += 1
    bands.to_csv(FF, index=False)
    print(f"logged {n_r} recommendations, {n_f} forecast bands")


def _rel(sym: str, bench: str, start: dt.date, end: dt.date):
    a0, a1 = _close_on(sym, start), _close_on(sym, end)
    b0, b1 = _close_on(bench, start), _close_on(bench, end)
    if None in (a0, a1, b0, b1):
        return None, None
    return (a1 / a0 - 1) * 100, (b1 / b0 - 1) * 100


def _score_recs() -> dict:
    recs = _load(FR, RCOLS)
    if recs.empty:
        return {"total": 0}
    for idx, x in recs.iterrows():
        d0 = dt.date.fromisoformat(str(x["date_made"]))
        for tag, days in (("1m", 30), ("3m", 91)):
            if pd.notna(x[f"win_{tag}"]) or d0 + dt.timedelta(days=days) > TODAY:
                continue
            ra, rb = _rel(x["symbol"], x["bench"], d0, d0 + dt.timedelta(days=days))
            if ra is None:
                continue
            win = ra > rb if x["side"] == "BUY" else ra < rb  # a good SELL avoids underperformance
            recs.loc[idx, [f"ret_{tag}", f"bench_{tag}", f"win_{tag}"]] = [r(ra), r(rb), int(win)]
    recs.to_csv(FR, index=False)
    out = {"total": int(len(recs))}
    for tag in ("1m", "3m"):
        w = pd.to_numeric(recs[f"win_{tag}"], errors="coerce").dropna()
        out[f"scored_{tag}"] = int(len(w))
        out[f"win_rate_{tag}"] = r(w.mean()) if len(w) else None
        for side in ("BUY", "SELL"):
            ws = pd.to_numeric(recs.loc[recs["side"] == side, f"win_{tag}"], errors="coerce").dropna()
            out[f"win_rate_{tag}_{side.lower()}"] = r(ws.mean()) if len(ws) else None
    return out


def _score_bands() -> dict:
    bands = _load(FF, FCOLS)
    if bands.empty:
        return {"total": 0}
    for idx, x in bands[bands["in_90"].isna()].iterrows():
        hz = dt.date.fromisoformat(str(x["horizon_date"]))
        if hz > TODAY:
            continue
        c = _close_on(x["symbol"], hz)
        if c is None:
            continue
        bands.loc[idx, ["close_at_horizon", "in_50", "in_90"]] = [r(c), int(x["p25"] <= c <= x["p75"]), int(x["p5"] <= c <= x["p95"])]
    bands.to_csv(FF, index=False)
    s50, s90 = pd.to_numeric(bands["in_50"], errors="coerce").dropna(), pd.to_numeric(bands["in_90"], errors="coerce").dropna()
    return {"total": int(len(bands)), "resolved": int(len(s90)),
            "coverage_25_75": r(s50.mean()) if len(s50) else None, "target_25_75": 0.5,
            "coverage_5_95": r(s90.mean()) if len(s90) else None, "target_5_95": 0.9}


def score() -> dict:
    return {**_score_predictions(), "recommendations": _score_recs(), "forecast_bands": _score_bands()}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "score"
    if cmd == "add":
        add(json.loads(sys.argv[2]))
    elif cmd == "log-plan":
        log_plan(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print(json.dumps(score(), indent=1, default=str))
