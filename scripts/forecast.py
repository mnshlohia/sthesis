"""Where can the portfolio (and each holding) go? Model-based probability ranges.

Method: correlated block bootstrap of historical daily log returns (INR, FX included).
  * blocks of 7 trading days keep short-term autocorrelation and fat tails;
    horizons 21 / 63 / 252 days = 3 / 9 / 36 blocks.
  * whole cross-sections are resampled together, so correlations survive (NVDA & MSFT fall together).
  * each asset is rescaled to a blend of recent (EWMA) and long-run volatility, so today's regime counts.
  * history is DEMEANED and replaced with a prior expected return per asset class (+ a small
    score tilt). Past winners don't get extrapolated.
The output is a distribution, not a prediction. Calibration is tracked in journal/forecasts.csv.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import r

BLOCK = 7
HORIZONS = {"1M": 21, "3M": 63, "1Y": 252}
N_PATHS = 10_000
DEFAULT_EXP = {"in_equity": 0.11, "mf_equity": 0.11, "etf": 0.10, "us_equity": 0.11, "gold": 0.07,
               "crypto": 0.05, "mf_debt": 0.07}
MAX_TILT = 0.04  # max ±4%/yr nudge from the decision score


def returns_matrix(series: dict[str, pd.Series], lookback: int = 756) -> pd.DataFrame:
    """Aligned daily log returns on weekdays. Columns = holding symbols."""
    px = pd.DataFrame(series).sort_index()
    px = px[px.index.dayofweek < 5].ffill()
    lr = np.log(px).diff().iloc[1:]
    return lr.tail(lookback)


def _prepare(lr: pd.DataFrame, exp_annual: dict[str, float], rng) -> np.ndarray:
    """Fill gaps, demean, rescale vol, add prior drift. Returns ndarray (T, N)."""
    out = lr.copy()
    for c in out.columns:
        col = out[c]
        obs = col.dropna()
        if len(obs) < 60:  # too little history: fall back to a generic 25% vol equity-like series
            obs = pd.Series(rng.normal(0, 0.25 / np.sqrt(252), 500))
        miss = col.isna()
        if miss.any():  # short history (recent IPO / new fund): resample own returns for missing days
            out.loc[miss, c] = rng.choice(obs.values, miss.sum())
        x = out[c]
        long_sd = x.std()
        ewma_sd = np.sqrt((x ** 2).ewm(alpha=0.06).mean().iloc[-1])
        target_sd = 0.5 * long_sd + 0.5 * ewma_sd
        mu = np.log1p(exp_annual.get(c, 0.08)) / 252
        out[c] = (x - x.mean()) * (target_sd / long_sd if long_sd > 0 else 1) + mu
    return out.values.astype(np.float32)


def simulate(lr: pd.DataFrame, exp_annual: dict[str, float], seed: int = 7) -> dict[str, np.ndarray]:
    """Return {horizon: (N_PATHS, N_assets) cumulative log returns}."""
    rng = np.random.default_rng(seed)
    X = _prepare(lr, exp_annual, rng)
    T = len(X)
    csum = np.vstack([np.zeros((1, X.shape[1]), np.float32), np.cumsum(X, axis=0)])
    block_sums = csum[BLOCK:] - csum[:-BLOCK]  # (T-BLOCK+1, N)
    nb_max = max(HORIZONS.values()) // BLOCK
    starts = rng.integers(0, len(block_sums), size=(N_PATHS, nb_max))
    out, acc, done = {}, np.zeros((N_PATHS, X.shape[1]), np.float32), 0
    for name, h in sorted(HORIZONS.items(), key=lambda kv: kv[1]):
        nb = h // BLOCK
        for b in range(done, nb):
            acc += block_sums[starts[:, b]]
        done = nb
        out[name] = acc.copy()
    return out


def _dist(ret: np.ndarray, value: float) -> dict:
    q = np.percentile(ret, [5, 25, 50, 75, 95])
    return {
        "p_up": r(np.mean(ret > 0)), "p_gain_gt5": r(np.mean(ret > 0.05)), "p_loss_gt5": r(np.mean(ret < -0.05)),
        "p_loss_gt10": r(np.mean(ret < -0.10)), "p_loss_gt20": r(np.mean(ret < -0.20)),
        "pct": {k: r(v * 100, 1) for k, v in zip(("p5", "p25", "p50", "p75", "p95"), q)},
        "inr": {k: r(v * value, 0) for k, v in zip(("p5", "p25", "p50", "p75", "p95"), q)},
        "expected_shortfall_5pct_inr": r(ret[ret <= q[0]].mean() * value, 0),
    }


def portfolio_dist(sims: dict, cols: list[str], weights: dict[str, float], value: float, cash_frac: float = 0.0) -> dict:
    """weights: asset weights (any scale). cash_frac: share held as cash/liquid fund (assumed ~0% real move)."""
    w = np.array([weights.get(c, 0.0) for c in cols], np.float32)
    w = w / w.sum() * (1 - cash_frac) if w.sum() else w
    return {h: _dist(np.exp(cum) @ w + cash_frac - 1, value) for h, cum in sims.items()}


def holding_dists(sims: dict, cols: list[str], prices: dict[str, float]) -> dict:
    out = {}
    for i, c in enumerate(cols):
        px = prices.get(c)
        d = {}
        for h in ("1M", "3M"):
            g = np.exp(sims[h][:, i])
            q = np.percentile(g, [5, 25, 50, 75, 95])
            d[h] = {"p_up": r(np.mean(g > 1)), "range_pct": {k: r((v - 1) * 100, 1) for k, v in zip(("p5", "p25", "p50", "p75", "p95"), q)}}
            if px:
                d[h]["price"] = {k: r(px * v) for k, v in zip(("p5", "p25", "p50", "p75", "p95"), q)}
        out[c] = d
    return out


def stress(lr_full: pd.DataFrame, weights: dict[str, float], value: float, factors: dict[str, pd.Series]) -> dict:
    """Historical worst windows at today's weights + single-factor shocks via betas."""
    cols = [c for c in lr_full.columns if weights.get(c)]
    w = pd.Series({c: weights[c] for c in cols}); w /= w.sum()
    simple = np.expm1(lr_full[cols]).fillna(0)
    port = (simple * w).sum(axis=1)
    out = {"history_days": int(len(port))}
    for name, h in (("worst_1M", 21), ("worst_3M", 63)):
        roll = (1 + port).rolling(h).apply(np.prod, raw=True) - 1
        if roll.notna().any():
            end = roll.idxmin()
            out[name] = {"pct": r(roll.min() * 100, 1), "inr": r(roll.min() * value, 0),
                         "ending": end.date().isoformat()}
    shocks = {"Nifty -10%": ("^NSEI", -0.10), "Nasdaq -15%": ("^IXIC", -0.15),
              "USD/INR +5% (rupee falls)": ("USDINR=X", 0.05), "Bitcoin -30%": ("BTC-USD", -0.30)}
    out["factor_shocks"] = {}
    for label, (sym, shock) in shocks.items():
        f = factors.get(sym)
        if f is None:
            continue
        # Weekly returns: India closes before the US opens, so daily betas understate cross-market links.
        fr = np.log(f[f.index.dayofweek < 5]).diff().reindex(lr_full.index).fillna(0).tail(504)
        fr = fr.resample("W-FRI").sum()
        impact = 0.0
        for c in cols:
            y = lr_full[c].tail(504).fillna(0).resample("W-FRI").sum()
            beta = np.cov(y, fr)[0, 1] / fr.var() if fr.var() > 0 else 0
            impact += w[c] * beta * shock
        out["factor_shocks"][label] = {"pct": r(impact * 100, 1), "inr": r(impact * value, 0)}
    return out


def tilts_from_scores(scores: dict[str, float | None]) -> dict[str, float]:
    return {k: ((v - 50) / 50) * MAX_TILT if v is not None else 0.0 for k, v in scores.items()}


def run(series: dict[str, pd.Series], positions: pd.DataFrame, factors: dict[str, pd.Series],
        exp_cfg: dict | None, scores: dict[str, float | None]) -> dict:
    """positions: DataFrame from portfolio.value_rows. Returns context block + internals for re-use."""
    exp_cfg = {**DEFAULT_EXP, **(exp_cfg or {})}
    pos = positions.dropna(subset=["value_inr"]).set_index("symbol")
    cols = [c for c in pos.index if c in series]
    lr_full = returns_matrix({c: series[c] for c in cols}, lookback=1260)
    lr = lr_full.tail(756)
    tilt = tilts_from_scores(scores)
    exp = {c: exp_cfg.get(pos.loc[c, "asset_class"], 0.08) + tilt.get(c, 0.0) for c in cols}
    sims = simulate(lr, exp)
    value = float(pos.loc[cols, "value_inr"].sum())
    weights = (pos.loc[cols, "value_inr"] / value).to_dict()
    prices = pos.loc[cols, "price"].to_dict()
    uncovered = [c for c in pos.index if c not in series]
    return {
        "method": "correlated 7-day block bootstrap, 3y INR returns, vol-rescaled, prior drift + score tilt; 10k paths",
        "value_inr": r(value, 0),
        "portfolio": portfolio_dist(sims, cols, weights, value),
        "holdings": holding_dists(sims, cols, prices),
        "stress": stress(lr_full, weights, value, factors),
        "expected_return_assumptions": {c: r(exp[c] * 100, 1) for c in cols},
        "not_modelled": uncovered,
        "_sims": sims, "_cols": cols,  # stripped before JSON; reused for after-trade comparison
    }
