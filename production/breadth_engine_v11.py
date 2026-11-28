"""Breadth Consensus Engine v1.1 - scale-invariant conditioning (measurement fix).

The v1.0 rule and thresholds are unchanged (4 of 8, 1.5 sigma, weekly).  The
only difference: strictly positive level columns are conditioned on **log
returns** before the frozen pre-2005 z-scaling, because a nominal-difference
sigma shrinks relative to a growing price level (39 points is 0.5% of the S&P
level today but was ~3.7% in 2004).  Columns that can be negative (curve spread,
NFCI) stay on differences.

This module does not modify production/breadth_engine.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from production.breadth_engine import (
    ANCHORS,
    _live,
    _state_series,
    _table,
    evaluate,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "production" / "breadth_config_v11.json"
RESULTS_DIR = ROOT / "results"
CALIBRATION_END = "2005-01-01"
BLIND_CUTOFF = "2026-09-25"


def load_config() -> tuple[dict, str]:
    payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return payload, hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()


def _weekly_stress(frame: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    weekly = frame.resample(config["frequency"]).last().dropna(how="all")
    calibration = weekly.index < pd.Timestamp(CALIBRATION_END)
    log_columns = set(config["conditioning"]["log_returns"])
    stress = pd.DataFrame(index=weekly.index)
    for column, direction in config["directions"].items():
        if column in log_columns:
            change = np.log(weekly[column]).diff()
        else:
            change = weekly[column].diff()
        mean = float(change[calibration].mean())
        std = float(change[calibration].std(ddof=1))
        z = ((change - mean) / max(std, 1e-9)).clip(-6.0, 6.0)
        stress[column] = z.abs() if column in config["absolute_move"] else z * float(direction)
    return weekly, stress, sorted(log_columns)


def render(payload: dict) -> str:
    evaluation = payload["evaluation"]
    live = payload["live"]
    config = payload["config"]
    rows = [
        [row["anchor"], row["anchor_date"], "**hit**" if row["caught"] else "miss",
         row["alarm_date"] or "-", row["lead_days"] if row["lead_days"] is not None else "-",
         row["state_at_anchor"]]
        for row in evaluation["anchors"]
    ]
    episodes = [
        [e["start"], e["end"], e["weeks"], e["peak_breadth"], ", ".join(e["stressed_layers"]) or "-"]
        for e in evaluation["alarm_episodes"]
    ]
    return f"""# Breadth Consensus Engine v1.1 - scale-invariant report

Same rule and thresholds as v1.0; the only change is the conditioning of
strictly positive columns (log returns) so the 1.5-sigma threshold keeps the
same economic meaning across decades.

Config SHA-256: `{payload['config_sha256']}`
As of: `{payload['as_of']}` (forward-shadow: {payload['forward_shadow']['active']})

## Result

{_table(["Anchor", "Date", "Result", "Alarm date", "Lead Days", "State at anchor"], rows)}

- Catches: **{evaluation['catches']}/{evaluation['anchors_total']}**
  - early (>=1 day): **{evaluation['early_catches']}**
  - synchronous/late: **{evaluation['synchronous_catches']}**
- False alarms: **{evaluation['false_alarms']}** over {evaluation['years']} years
  (**{evaluation['false_alarms_per_year']}/year**)
- Verdict: **{evaluation['verdict']}**

## ALARM episodes

{_table(["Start", "End", "Weeks", "Peak breadth", "Stressed layers"], episodes) if episodes else "No ALARM episodes."}

## Live state

**{live['state']}** as of {live['as_of']}, breadth **{live['breadth']}/{live['layers_total']}**
(threshold {live['breadth_required_for_alarm']}); stressed layers:
{", ".join(live['stressed_layers']) or "none"}.

Last eight weekly breadth readings: {live['last_8_weeks_breadth']}.
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", dest="as_of", default=None)
    parser.add_argument("--matrix", dest="matrix", default=None)
    args = parser.parse_args(argv)

    config, config_hash = load_config()
    matrix_path = Path(args.matrix) if args.matrix else ROOT / config["matrix"]
    frame = pd.read_csv(matrix_path, parse_dates=["date"]).set_index("date").sort_index()
    as_of = pd.Timestamp(args.as_of) if args.as_of else frame.index[-1]
    if as_of > frame.index[-1]:
        print(f"[breadth-v11] as_of {as_of.date()} beyond matrix end {frame.index[-1].date()}; using matrix end")
        as_of = frame.index[-1]
    frame = frame[frame.index <= as_of]

    weekly, stress, log_columns = _weekly_stress(frame, config)
    breadth = (stress > float(config["thresholds"]["stress_z"])).sum(axis=1)
    state = _state_series(breadth, config)
    evaluation = evaluate(state, breadth, stress, config)
    live = _live(weekly, stress, breadth, state, config)

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine": "CHAOS-Reverse-Miner/breadth-engine-v1.1",
        "config_sha256": config_hash,
        "config": config,
        "log_conditioned_columns": log_columns,
        "as_of": as_of.strftime("%Y-%m-%d"),
        "forward_shadow": {"active": bool(as_of > pd.Timestamp(BLIND_CUTOFF))},
        "evaluation": evaluation,
        "live": live,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.as_of is None else f"_{as_of.strftime('%Y%m%d')}"
    (RESULTS_DIR / f"breadth_engine_v11_state{suffix}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )
    (RESULTS_DIR / f"breadth_engine_v11_report{suffix}.md").write_text(render(payload), encoding="utf-8")
    print(
        f"[breadth-v11] as_of={as_of.date()} catches={evaluation['catches']}/{evaluation['anchors_total']} "
        f"early={evaluation['early_catches']} sync={evaluation['synchronous_catches']} "
        f"fa/yr={evaluation['false_alarms_per_year']} verdict={evaluation['verdict']} "
        f"live={live['state']} breadth={live['breadth']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
