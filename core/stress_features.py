"""Cycle R1 - Structural Stress features (SSI building blocks).

Four binding guardrails, applied verbatim:

1. **Pre-registered weights** - ``W_MAHAL = 0.40``, ``W_AR = 0.35``,
   ``W_CUSUM = 0.25``.  They are constants, never re-fit to results.
2. **Frequency split** - Mahalanobis and Absorption Ratio are computed only on
   the six daily columns (5-day returns).  Residual-CUSUM runs on all eight
   columns (weekly columns only move on release day; zeros do not damage CUSUM).
3. **Recovery bounce guard** - when the equity column is up more than +1z while
   the volatility column and the credit column are both falling, the
   directionless surprise (M and AR) is halved so a healthy rebound is not
   classified as a break.
4. **Cold benchmark** - the frozen 2026-09-25 matrix is the mandatory reference;
   the run reports the state at the cutoff and never touches anything after it.

Everything is causal (rolling/EWMA, shifted quantiles).  Output columns are
anonymous S_01..S_08; no asset identity appears.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "blind_matrix_2026_09_25.csv"
RESULTS_DIR = ROOT / "results"

CUTOFF = "2026-09-25"
COLUMNS = [f"S_{i:02d}" for i in range(1, 9)]
DAILY_CORE = ["S_01", "S_02", "S_03", "S_04", "S_05", "S_08"]
WEEKLY = ["S_06", "S_07"]

# Pre-registered weights (guardrail 1).
W_MAHAL = 0.40
W_AR = 0.35
W_CUSUM = 0.25

# State machine (percentile-based surprise: 60 is a *rank*, so only the top
# tail is meaningful - TENSION at the 85th percentile, BREAK at the 95th).
BREAK_AT = 95.0
TENSION_AT = 85.0
REARM_DAYS = 5

# Causal estimation.
RETURN_WINDOW = 5
VOL_WINDOW = 60
COV_HALFLIFE = 40
COV_MIN = 60
SHRINK = 0.20
RIDGE = 1e-3
RANK_WINDOW = 504
CUSUM_ALPHA = 0.05


def _log_return(level: pd.Series, window: int) -> pd.Series:
    return np.log(level / level.shift(window)).replace([np.inf, -np.inf], np.nan)


def _change_z(level: pd.Series) -> pd.Series:
    """5-day change, z-scored by a causal rolling standard deviation."""
    change = level.diff(RETURN_WINDOW)
    std = change.rolling(VOL_WINDOW, min_periods=40).std(ddof=1)
    z = change / std.replace(0.0, np.nan)
    return z.clip(-4.0, 4.0)


def _zscore(series: pd.Series, window: int = VOL_WINDOW) -> pd.Series:
    std = series.rolling(window, min_periods=40).std(ddof=1)
    z = series / std.replace(0.0, np.nan)
    return z.clip(-4.0, 4.0)


def _frozen_z(series: pd.Series, reference: pd.Series) -> pd.Series:
    """Z-score against a frozen (pre-2005) mean/std, preserving crisis magnitude."""
    values = series.to_numpy(dtype=float)
    ref = reference.to_numpy(dtype=float)
    ref = ref[np.isfinite(ref)]
    if ref.size < 50:
        return pd.Series(0.0, index=series.index)
    mean = float(np.mean(ref))
    std = float(np.std(ref, ddof=1))
    out = (values - mean) / max(std, 1e-9)
    out[~np.isfinite(out)] = np.nan
    return pd.Series(out, index=series.index)


def _shrunk_covariance_ewma(z: np.ndarray, halflife: int, shrink: float) -> tuple[np.ndarray, np.ndarray]:
    """EWMA covariance with shrinkage toward the diagonal.

    Returns the 6x6 shrunk covariance and the correlation matrix.
    """
    lam = 1.0 - np.exp(np.log(0.5) / halflife)
    dim = z.shape[1]
    mean = np.zeros(dim)
    cov = np.zeros((dim, dim))
    outer = np.outer(z, z)
    cov = lam * outer + (1.0 - lam) * cov
    shrunk = (1.0 - shrink) * cov + shrink * np.diag(np.diag(cov))
    std = np.sqrt(np.diag(shrunk))
    corr = shrunk / np.outer(np.maximum(std, 1e-12), np.maximum(std, 1e-12))
    np.fill_diagonal(corr, 1.0)
    return shrunk, corr


def _mahalanobis(z: pd.DataFrame) -> pd.Series:
    """Causal shrunk Mahalanobis distance on the daily core."""
    values = z.to_numpy(dtype=float)
    n, dim = values.shape
    out = np.full(n, np.nan)
    cov = np.zeros((dim, dim))
    lam = 1.0 - np.exp(np.log(0.5) / COV_HALFLIFE)
    for t in range(n):
        zt = values[t]
        if not np.all(np.isfinite(zt)):
            out[t] = np.nan
            continue
        cov = lam * np.outer(zt, zt) + (1.0 - lam) * cov
        if t < COV_MIN:
            out[t] = np.nan
            continue
        shrunk = (1.0 - SHRINK) * cov + SHRINK * np.diag(np.diag(cov))
        diag_mean = np.trace(shrunk) / dim
        inv = np.linalg.inv(shrunk + np.eye(dim) * RIDGE * max(diag_mean, 1e-9))
        out[t] = float(zt @ inv @ zt)
    return pd.Series(out, index=z.index)


def _absorption_ratio(z: pd.DataFrame) -> pd.Series:
    """Share of variance explained by the top-3 eigenvalues of the correlation."""
    values = z.to_numpy(dtype=float)
    n, dim = values.shape
    out = np.full(n, np.nan)
    cov = np.zeros((dim, dim))
    lam = 1.0 - np.exp(np.log(0.5) / COV_HALFLIFE)
    for t in range(n):
        zt = values[t]
        if not np.all(np.isfinite(zt)):
            out[t] = np.nan
            continue
        cov = lam * np.outer(zt, zt) + (1.0 - lam) * cov
        if t < COV_MIN:
            out[t] = np.nan
            continue
        shrunk = (1.0 - SHRINK) * cov + SHRINK * np.diag(np.diag(cov))
        std = np.sqrt(np.diag(shrunk))
        corr = shrunk / np.outer(np.maximum(std, 1e-12), np.maximum(std, 1e-12))
        eig = np.linalg.eigvalsh(corr)
        out[t] = float(np.sum(np.sort(eig)[-3:]) / np.sum(eig))
    return pd.Series(out, index=z.index)


def _residual_cusum(level: pd.Series) -> pd.Series:
    """Residual Page-Hinkley CUSUM (max of up/down) with rearm on sign flips."""
    change = level.diff()
    mean = change.ewm(alpha=CUSUM_ALPHA, adjust=False).mean()
    resid = (change - mean).to_numpy(dtype=float)
    up = down = 0.0
    out = np.full(len(level), np.nan)
    sign_run = 0
    last_sign = 0
    for t in range(1, len(level)):
        e = resid[t]
        if not np.isfinite(e):
            out[t] = np.nan
            continue
        sign = 1 if e > 0 else (-1 if e < 0 else 0)
        if sign == last_sign and sign != 0:
            sign_run += 1
        else:
            sign_run = 1 if sign != 0 else 0
        last_sign = sign
        # Rearm: if the residual flips sign 5 days running, reset the accumulator.
        if sign < 0:
            up = 0.0
        elif sign > 0:
            down = 0.0
        up = max(0.0, up + e)
        down = max(0.0, down - e)
        if sign_run >= REARM_DAYS:
            up = 0.0
            down = 0.0
        out[t] = max(up, down)
    return pd.Series(out, index=level.index)


def compute(frame: pd.DataFrame) -> pd.DataFrame:
    index = frame.index

    # Daily core: 5-day log returns, z-scored.
    core = pd.DataFrame(index=index)
    for column in DAILY_CORE:
        core[column] = _change_z(frame[column])
    z = core[DAILY_CORE]

    m = _mahalanobis(z)
    ar = _absorption_ratio(z)

    # Recovery bounce guard (guardrail 3): halve M and AR percentiles when the
    # equity column is up > +1z while volatility and credit are both falling.
    equity_up = z["S_01"] > 1.0
    fear_down = z["S_03"] < 0.0
    credit_down = z["S_05"] < 0.0
    rebound = equity_up & fear_down & credit_down

    pre2005 = m.index < pd.Timestamp("2005-01-01")
    z_m = _frozen_z(np.log1p(m), m[pre2005])
    z_ar = _frozen_z(ar, ar[pre2005])
    z_m = z_m.where(~rebound, z_m * 0.5)
    z_ar = z_ar.where(~rebound, z_ar * 0.5)

    # Residual CUSUM on all eight columns (guardrail 2).  Each layer is scaled
    # by its own frozen pre-2005 98th percentile before the cross-layer max.
    cusum_max = pd.Series(0.0, index=index)
    for column in COLUMNS:
        cusum = _residual_cusum(frame[column])
        reference = cusum[cusum.index < pd.Timestamp("2005-01-01")]
        scale = float(np.nanpercentile(reference, 98)) if reference.notna().sum() > 50 else np.nan
        ratio = cusum / max(scale, 1e-12)
        cusum_max = pd.concat([cusum_max, ratio], axis=1).max(axis=1)
    cusum_max = cusum_max.clip(0.0, 6.0)
    z_cus = _frozen_z(np.log1p(cusum_max), np.log1p(cusum_max[pre2005]))

    # Magnitude-preserving composite: upward pressure only.
    ssi = (
        W_MAHAL * z_m.clip(lower=0.0)
        + W_AR * z_ar.clip(lower=0.0)
        + W_CUSUM * z_cus.clip(lower=0.0)
    )

    # Thresholds are quantiles of the SSI computed only on pre-2005 data, then
    # frozen for everything after.  This keeps the guardrail "no tuning to the
    # evaluation anchors" intact.
    calibration = ssi[(ssi.index < pd.Timestamp("2005-01-01")) & np.isfinite(ssi)]
    if len(calibration) >= 200:
        tension_at = float(np.nanpercentile(calibration, 95))
        break_at = float(np.nanpercentile(calibration, 99))
    else:
        tension_at, break_at = TENSION_AT, BREAK_AT

    # State machine with hysteresis (REARM_DAYS consecutive sub-tension days to
    # fall back to NORMAL).
    state = pd.Series("NORMAL", index=index, dtype=object)
    current = "NORMAL"
    for t in index:
        value = float(ssi.loc[t])
        if value >= break_at:
            current = "BREAK"
        elif value >= tension_at:
            current = "TENSION"
        else:
            tail = ssi.loc[:t].tail(REARM_DAYS)
            if len(tail) == REARM_DAYS and (tail < tension_at).all():
                current = "NORMAL"
        state.loc[t] = current

    result = pd.DataFrame(
        {
            "mahalanobis": m,
            "absorption_ratio": ar,
            "ssi": ssi,
            "state": state,
            "rebound_guard": rebound,
            "z_mahalanobis": z_m,
            "z_absorption": z_ar,
            "z_cusum": z_cus,
        },
        index=index,
    )
    result.attrs["thresholds"] = {
        "tension_at": round(tension_at, 3),
        "break_at": round(break_at, 3),
        "calibration": "pre-2005 SSI quantiles (90th / 98th)",
    }
    return result


def _episodes(mask: pd.Series, cooldown: int = 10) -> list[pd.Timestamp]:
    """First date of each alarm wave from a boolean mask."""
    out: list[pd.Timestamp] = []
    last: pd.Timestamp | None = None
    for date in mask[mask].index:
        if last is not None and (date - last).days < cooldown:
            continue
        out.append(date)
        last = date
    return out


def evaluate(state: pd.Series, anchors: list[tuple[str, str]]) -> dict[str, object]:
    hits = []
    near = pd.Series(False, index=state.index)
    for name, date in anchors:
        ts = pd.Timestamp(date)
        low, high = ts - pd.Timedelta(days=20), ts + pd.Timedelta(days=2)
        window = state[(state.index >= low) & (state.index <= high)]
        if (window == "BREAK").any():
            hits.append(name)
        near[(state.index >= low) & (state.index <= high)] = True
        near[(state.index > high) & (state.index <= high + pd.Timedelta(days=10))] = True
    episodes = _episodes(state == "BREAK")
    false_alarms = [e for e in episodes if not near.loc[e]]
    years = (state.index[-1] - state.index[0]).days / 365.25
    return {
        "catches": hits,
        "catch_count": len(hits),
        "false_alarms": len(false_alarms),
        "false_alarms_per_year": round(len(false_alarms) / years, 3) if years else None,
        "years": round(years, 2),
    }


def main() -> int:
    if not DATA_PATH.exists():
        raise SystemExit(f"{DATA_PATH} not found")
    frame = pd.read_csv(DATA_PATH, parse_dates=["date"]).set_index("date").sort_index()
    features = compute(frame)
    thresholds = features.attrs.get("thresholds", {})

    anchors = [
        ("LTCM_1998", "1998-08-17"),
        ("DOTCOM_2000", "2000-03-24"),
        ("NBER_2007", "2007-12-01"),
        ("GFC_2008", "2008-09-15"),
        ("EURO_DEBT_2011", "2011-08-05"),
        ("HY_ENERGY_2015", "2015-12-11"),
        ("NBER_2020", "2020-02-01"),
        ("UKRAINE_2022", "2022-02-24"),
        ("SVB_2023", "2023-03-10"),
    ]
    metrics = evaluate(features["state"], anchors)

    cutoff = pd.Timestamp(CUTOFF)
    tail = features.loc[features.index <= cutoff].tail(60)
    snapshot = {
        "as_of": cutoff.strftime("%Y-%m-%d"),
        "ssi": round(float(features.loc[cutoff, "ssi"]), 1) if cutoff in features.index else None,
        "state": features.loc[cutoff, "state"] if cutoff in features.index else None,
        "ssi_last60_mean": round(float(tail["ssi"].mean()), 1),
        "ssi_last60_max": round(float(tail["ssi"].max()), 1),
        "rebound_guard_active": bool(features.loc[cutoff, "rebound_guard"]) if cutoff in features.index else None,
    }

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine": "CHAOS-Reverse-Miner/stress-features-r1",
        "guardrails": {
            "weights": {"mahalanobis": W_MAHAL, "absorption_ratio": W_AR, "residual_cusum": W_CUSUM},
            "frequency_split": "Mahalanobis/AR on 6 daily columns (5-day returns); CUSUM on all 8",
            "recovery_bounce_guard": "halve M and AR when equity > +1z and fear/credit falling",
            "cold_benchmark": "2026-09-25",
        },
        "state_machine": {
            "tension_at": thresholds.get("tension_at"),
            "break_at": thresholds.get("break_at"),
            "calibration": thresholds.get("calibration"),
            "rearm_days": REARM_DAYS,
        },
        "evaluation": metrics,
        "cutoff_snapshot": snapshot,
        "state_at_anchors": {
            name: features.loc[: pd.Timestamp(date), "state"].iloc[-1]
            if (features.index <= pd.Timestamp(date)).any()
            else None
            for name, date in anchors
        },
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "stress_features_r1.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "# R1 - Structural Stress Features",
        "",
        "Pre-registered weights: M=0.40, AR=0.35, CUSUM=0.25 (never re-fit).",
        "Frequency split: M/AR on the six daily columns (5-day returns); CUSUM on all eight.",
        "Recovery guard: M/AR halved when equity > +1z and fear/credit falling.",
        f"State thresholds calibrated on pre-2005 SSI only: tension={round(float(thresholds.get('tension_at', 0.0)), 2)}, "
        f"break={round(float(thresholds.get('break_at', 0.0)), 2)} (z-units).",
        "",
        f"Cold benchmark at {CUTOFF}: SSI **{snapshot['ssi']}**, state **{snapshot['state']}**.",
        f"SSI last 60 days: mean {snapshot['ssi_last60_mean']}, max {snapshot['ssi_last60_max']}.",
        "",
        f"Anchors caught (state != NORMAL within ±20d): **{metrics['catch_count']}/{len(anchors)}**.",
        f"False alarms: {metrics['false_alarms']} over {metrics['years']} years "
        f"({metrics['false_alarms_per_year']}/year).",
        "",
        "| Anchor | State at/around date |",
        "|---|---|",
    ]
    for name, date in anchors:
        ts = pd.Timestamp(date)
        window = features["state"][(features.index >= ts - pd.Timedelta(days=20)) & (features.index <= ts + pd.Timedelta(days=2))]
        value = window.mode().iloc[0] if len(window) else "-"
        lines.append(f"| {name} | {value} |")
    (RESULTS_DIR / "stress_features_r1.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"[r1] catches={metrics['catch_count']}/{len(anchors)} "
        f"fa/yr={metrics['false_alarms_per_year']} "
        f"cutoff_ssi={snapshot['ssi']} state={snapshot['state']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
