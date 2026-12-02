"""Prediction journal: log probabilistic calls, auto-resolve them, and score calibration (Brier).

Usage:
  python scripts/journal.py add '[{"symbol":"INFY.NS","kind":"close_above","level":1500,"horizon_days":5,"prob":0.65,"statement":"INFY holds 1500"}]'
  python scripts/journal.py score          # resolves due calls, prints scorecard JSON
Kinds: close_above | close_below (evaluated on the last close on/before the horizon date).
Free-text calls the script can't resolve use kind "manual" and are resolved by editing the CSV.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import pandas as pd

from common import ROOT, TODAY, history, r

F = ROOT / "journal" / "predictions.csv"
COLS = ["id", "date_made", "symbol", "kind", "level", "horizon_date", "prob", "statement",
        "resolved", "outcome", "resolved_close", "brier"]


def load() -> pd.DataFrame:
    if F.exists():
        return pd.read_csv(F, dtype={"resolved": "boolean"})
    return pd.DataFrame(columns=COLS)


def add(calls: list[dict]) -> None:
    df = load()
    start = int(df["id"].max()) + 1 if len(df) else 1
    new = []
    for i, c in enumerate(calls):
        hz = TODAY + dt.timedelta(days=int(c.get("horizon_days", 5)) * 7 // 5 + 1)  # trading→calendar days approx
        new.append({"id": start + i, "date_made": TODAY.isoformat(), "symbol": c["symbol"], "kind": c["kind"],
                    "level": c.get("level"), "horizon_date": c.get("horizon_date", hz.isoformat()),
                    "prob": float(c["prob"]), "statement": c["statement"], "resolved": False})
    pd.concat([df, pd.DataFrame(new)], ignore_index=True)[COLS].to_csv(F, index=False)
    print(f"logged {len(new)} calls")


def score() -> dict:
    df = load()
    if df.empty:
        return {"total": 0}
    for idx, x in df[(df["resolved"] != True) & (df["kind"] != "manual")].iterrows():  # noqa: E712
        hz = dt.date.fromisoformat(str(x["horizon_date"]))
        if hz > TODAY:
            continue
        h = history(x["symbol"], "6mo")
        if h is None:
            continue
        c = h["Close"][h.index.date <= hz]
        if c.empty:
            continue
        close = float(c.iloc[-1])
        hit = close > x["level"] if x["kind"] == "close_above" else close < x["level"]
        df.loc[idx, ["resolved", "outcome", "resolved_close"]] = [True, int(hit), r(close)]
    done = df[df["resolved"] == True].copy()  # noqa: E712
    if not done.empty:
        done["brier"] = (done["prob"].astype(float) - done["outcome"].astype(float)) ** 2
        df.loc[done.index, "brier"] = done["brier"].round(4)
    df[COLS].to_csv(F, index=False)

    recent = done[pd.to_datetime(done["horizon_date"]) >= pd.Timestamp(TODAY - dt.timedelta(days=7))]
    buckets = {}
    if len(done) >= 5:
        done["bucket"] = (done["prob"].astype(float) * 10).round().clip(5, 9) / 10
        buckets = {str(k): {"n": int(len(g)), "hit_rate": r(g["outcome"].astype(float).mean())}
                   for k, g in done.groupby("bucket")}
    return {
        "total_resolved": int(len(done)), "open": int((df["resolved"] != True).sum()),  # noqa: E712
        "brier_all": r(done["brier"].mean(), 3) if len(done) else None,
        "brier_baseline_coinflip": 0.25,
        "hit_rate_all": r(done["outcome"].astype(float).mean()) if len(done) else None,
        "calibration_by_prob": buckets,
        "resolved_last_7d": recent[["id", "statement", "prob", "outcome", "resolved_close"]].to_dict("records"),
    }


if __name__ == "__main__":
    if sys.argv[1] == "add":
        add(json.loads(sys.argv[2]))
    else:
        print(json.dumps(score(), indent=1, default=str))
