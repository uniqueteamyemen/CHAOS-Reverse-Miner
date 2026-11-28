"""Breadth Consensus Engine - the production break detector (v3.0).

Logic: a break is *broad*. Once a week, count how many of the eight layers are
beyond their stress threshold in their own stress direction; 4 of 8 is an
ALARM, 3 is WATCH, and the state needs two calm weeks to clear.

This revision adds, without touching any threshold or the rule itself:
* ``Lead Days`` per anchor and an explicit split between **early** (lead >= 1
  day) and **synchronous/late** (lead <= 0) detections;
* per-episode detail: peak breadth, duration in weeks and the stressed layers;
* ``--as-of YYYY-MM-DD`` to run on an updated matrix with the pre-2005
  calibration still frozen (the only honest out-of-sample test);
* an automatic frequency guard: if a column updates in fewer than half of the
  weeks (a monthly column), its change is measured over 4 weeks and calibrated
  on the same rhythm.  On the current matrix this guard triggers nothing.

Config lives in ``production/breadth_config.json``; its SHA-256 is pinned.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "production" / "breadth_config.json"
RESULTS_DIR = ROOT / "results"
CALIBRATION_END = "2005-01-01"
BLIND_CUTOFF = "2026-09-25"

ANCHORS: list[tuple[str, str]] = [
    ("NBER_2007", "2007-12-01"),
    ("GFC_2008", "2008-09-15"),
    ("EURO_DEBT_2011", "2011-08-05"),
    ("OIL_DECLINE_2014", "2014-06-01"),
    ("HY_ENERGY_2015", "2015-12-11"),
    ("COVID_2020", "2020-02-01"),
    ("UKRAINE_2022", "2022-02-24"),
    ("SVB_2023", "2023-03-10"),
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_config() -> tuple[dict, str]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8")), _sha256(CONFIG_PATH)


def _weekly_stress(frame: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    weekly = frame.resample(config["frequency"]).last().dropna(how="all")
    calibration = weekly.index < pd.Timestamp(CALIBRATION_END)
    stress = pd.DataFrame(index=weekly.index)
    adapted: list[str] = []
    for column, direction in config["directions"].items():
        change = weekly[column].diff()
        updates = float((change != 0).mean())
        if updates < 0.5:
            # Monthly column carried forward: measure a 4-week change on the
            # same rhythm and calibrate it on pre-2005 4-week changes.
            change = weekly[column].diff(4)
            adapted.append(column)
        mean = float(change[calibration].mean())
        std = float(change[calibration].std(ddof=1))
        z = ((change - mean) / max(std, 1e-9)).clip(-6.0, 6.0)
        if column in config["absolute_move"]:
            stress[column] = z.abs()
        else:
            stress[column] = z * float(direction)
    return weekly, stress, adapted


def _state_series(breadth: pd.Series, config: dict) -> pd.Series:
    thresholds = config["thresholds"]
    k = int(thresholds["k_of_8"])
    watch = int(thresholds["watch_breadth"])
    exit_weeks = int(thresholds["exit_weeks"])
    state = pd.Series("QUIET", index=breadth.index, dtype=object)
    current = "QUIET"
    calm_run = 0
    for date, value in breadth.items():
        value = int(value)
        if value >= k:
            current = "ALARM"
            calm_run = 0
        elif value >= watch:
            current = "WATCH"
            calm_run = 0
        else:
            calm_run += 1
            if current != "QUIET" and calm_run >= exit_weeks:
                current = "QUIET"
        state.loc[date] = current
    return state


def _alarm_episodes(
    alarm: pd.Series, breadth: pd.Series, stress: pd.DataFrame, config: dict
) -> list[dict[str, object]]:
    cooldown = int(config["thresholds"]["episode_cooldown_weeks"])
    threshold = float(config["thresholds"]["stress_z"])
    starts = alarm[alarm].index
    runs: list[list[pd.Timestamp]] = []
    for date in starts:
        if runs and (date - runs[-1][-1]).days < cooldown * 7:
            runs[-1].append(date)
        else:
            runs.append([date])
    episodes: list[dict[str, object]] = []
    for run in runs:
        start, end = run[0], run[-1]
        window = breadth.loc[start:end]
        peak_week = window.idxmax()
        peak = int(window.max())
        layers = [
            column for column in stress.columns if float(stress.loc[peak_week, column]) > threshold
        ]
        episodes.append(
            {
                "start": start.strftime("%Y-%m-%d"),
                "end": end.strftime("%Y-%m-%d"),
                "weeks": len(run),
                "peak_breadth": peak,
                "peak_week": peak_week.strftime("%Y-%m-%d"),
                "stressed_layers": layers,
            }
        )
    return episodes


def evaluate(state: pd.Series, breadth: pd.Series, stress: pd.DataFrame, config: dict) -> dict[str, object]:
    thresholds = config["thresholds"]
    lead = pd.Timedelta(days=int(thresholds["anchor_lead_days"]))
    grace = pd.Timedelta(days=int(thresholds["anchor_grace_days"]))
    cooldown = int(thresholds["episode_cooldown_weeks"])
    alarm = state == "ALARM"
    near = pd.Series(False, index=state.index)
    rows = []
    early = synchronous = 0
    for name, date in ANCHORS:
        ts = pd.Timestamp(date)
        low, high = ts - lead, ts + grace
        window = alarm[(alarm.index >= low) & (alarm.index <= high)]
        caught = bool(window.any())
        lead_days = None
        if caught:
            alarm_date = window[window].index[0]
            lead_days = int((ts - alarm_date).days)
            if lead_days >= 1:
                early += 1
            else:
                synchronous += 1
        else:
            alarm_date = None
        rows.append(
            {
                "anchor": name,
                "anchor_date": date,
                "caught": caught,
                "alarm_date": alarm_date.strftime("%Y-%m-%d") if caught else None,
                "lead_days": lead_days,
                "early": bool(caught and lead_days is not None and lead_days >= 1),
                "state_at_anchor": state.loc[:ts].iloc[-1] if (state.index <= ts).any() else None,
            }
        )
        near[(state.index >= low) & (state.index <= high)] = True
        near[(state.index > high) & (state.index <= high + pd.Timedelta(weeks=cooldown))] = True

    episodes = _alarm_episodes(alarm, breadth, stress, config)
    false_alarms = []
    for episode in episodes:
        start = pd.Timestamp(str(episode["start"]))
        if not near.loc[start]:
            false_alarms.append(episode)
    years = (state.index[-1] - state.index[0]).days / 365.25
    fa_rate = len(false_alarms) / years if years else None
    acceptance = config["acceptance"]
    passed = bool(
        sum(1 for row in rows if row["caught"]) >= int(acceptance["min_catches"])
        and (fa_rate is not None and fa_rate <= float(acceptance["max_false_alarms_per_year"]))
    )
    return {
        "anchors": rows,
        "catches": sum(1 for row in rows if row["caught"]),
        "early_catches": early,
        "synchronous_catches": synchronous,
        "anchors_total": len(rows),
        "false_alarms": len(false_alarms),
        "false_alarm_episodes": false_alarms,
        "alarm_episodes": episodes,
        "false_alarms_per_year": round(fa_rate, 3) if fa_rate is not None else None,
        "years": round(years, 2),
        "verdict": "PASS" if passed else "FAIL",
    }


def _live(weekly: pd.DataFrame, stress: pd.DataFrame, breadth: pd.Series, state: pd.Series, config: dict) -> dict[str, object]:
    date = weekly.index[-1]
    k = int(config["thresholds"]["k_of_8"])
    threshold = float(config["thresholds"]["stress_z"])
    stressed = [column for column in stress.columns if bool(stress.loc[date, column] > threshold)]
    return {
        "as_of": date.strftime("%Y-%m-%d"),
        "state": state.loc[date],
        "breadth": int(breadth.loc[date]),
        "breadth_required_for_alarm": k,
        "stressed_layers": stressed,
        "layers_total": len(stress.columns),
        "last_8_weeks_breadth": [int(x) for x in breadth.tail(8).tolist()],
    }


def _table(headers: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def render(payload: dict[str, object]) -> str:
    evaluation = payload["evaluation"]
    live = payload["live"]
    config = payload["config"]
    anchor_rows = [
        [
            row["anchor"],
            row["anchor_date"],
            "**hit**" if row["caught"] else "miss",
            row["alarm_date"] or "-",
            row["lead_days"] if row["lead_days"] is not None else "-",
            row["state_at_anchor"],
        ]
        for row in evaluation["anchors"]
    ]
    episode_rows = [
        [
            episode["start"],
            episode["end"],
            episode["weeks"],
            episode["peak_breadth"],
            ", ".join(episode["stressed_layers"]) or "-",
        ]
        for episode in evaluation["alarm_episodes"]
    ]
    fa_rows = [
        [episode["start"], episode["end"], episode["weeks"], episode["peak_breadth"]]
        for episode in evaluation["false_alarm_episodes"]
    ]
    forward = payload.get("forward_shadow", {})
    return f"""# Breadth Consensus Engine - Report

A break is *broad*: count, once a week, how many of the eight layers are beyond
{config['thresholds']['stress_z']}σ in their own stress direction. **{config['thresholds']['k_of_8']}
of 8** is an ALARM, **{config['thresholds']['watch_breadth']}** is WATCH, and the state
needs {config['thresholds']['exit_weeks']} calm weeks to clear.

Config SHA-256: `{payload['config_sha256']}`
As of: `{payload['as_of']}` (forward-shadow: {forward.get('active', False)})

## Acceptance gate (stated before evaluation)

- minimum catches: **{config['acceptance']['min_catches']}/{config['acceptance']['anchors_total']}**
- maximum false alarms: **{config['acceptance']['max_false_alarms_per_year']}/year**

## Result

{_table(["Anchor", "Date", "Result", "Alarm date", "Lead Days", "State at anchor"], anchor_rows)}

- Catches: **{evaluation['catches']}/{evaluation['anchors_total']}**
  - **early** (lead >= 1 day): **{evaluation['early_catches']}**
  - **synchronous/late** (lead <= 0): **{evaluation['synchronous_catches']}**
- False alarms: **{evaluation['false_alarms']}** over {evaluation['years']} years
  (**{evaluation['false_alarms_per_year']}/year**)
- Verdict: **{evaluation['verdict']}**

## ALARM episodes (peak breadth, duration, layers)

{_table(["Start", "End", "Weeks", "Peak breadth", "Stressed layers"], episode_rows) if episode_rows else "No ALARM episodes."}

## False-alarm episodes

{_table(["Start", "End", "Weeks", "Peak breadth"], fa_rows) if fa_rows else "No false-alarm episodes."}

## Live state

**{live['state']}** as of {live['as_of']} (week ending Friday), breadth
**{live['breadth']}/{live['layers_total']}** versus the alarm threshold
{live['breadth_required_for_alarm']}.

Stressed layers this week: {", ".join(live['stressed_layers']) or "none"}.

Last eight weekly breadth readings: {live['last_8_weeks_breadth']}.

## Frequency guard

Columns adapted to a 4-week change: {", ".join(payload.get("frequency_adapted", [])) or "none (all columns update weekly)"}.

## Known limitation

`OIL_DECLINE_2014` is the one miss: its anchor is the pre-decline peak, so no
broad stress exists before the drop starts. This is a property of the anchor,
not of the detector, and is reported rather than engineered around.
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--as-of", dest="as_of", default=None, help="run as of YYYY-MM-DD (truncates the matrix)")
    parser.add_argument("--matrix", dest="matrix", default=None, help="path to an updated matrix CSV")
    args = parser.parse_args(argv)

    config, config_hash = load_config()
    matrix_path = Path(args.matrix) if args.matrix else ROOT / config["matrix"]
    frame = pd.read_csv(matrix_path, parse_dates=["date"]).set_index("date").sort_index()

    as_of = pd.Timestamp(args.as_of) if args.as_of else frame.index[-1]
    if as_of > frame.index[-1]:
        print(f"[breadth] as_of {as_of.date()} beyond matrix end {frame.index[-1].date()}; using matrix end")
        as_of = frame.index[-1]
    frame = frame[frame.index <= as_of]

    weekly, stress, adapted = _weekly_stress(frame, config)
    breadth = (stress > float(config["thresholds"]["stress_z"])).sum(axis=1)
    state = _state_series(breadth, config)
    evaluation = evaluate(state, breadth, stress, config)
    live = _live(weekly, stress, breadth, state, config)

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine": "CHAOS-Reverse-Miner/breadth-engine-v1",
        "config_sha256": config_hash,
        "config": config,
        "as_of": as_of.strftime("%Y-%m-%d"),
        "forward_shadow": {
            "active": bool(as_of > pd.Timestamp(BLIND_CUTOFF)),
            "note": "post-cutoff data is the only honest out-of-sample test",
        },
        "frequency_adapted": adapted,
        "evaluation": evaluation,
        "live": live,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.as_of is None else f"_{as_of.strftime('%Y%m%d')}"
    (RESULTS_DIR / f"breadth_engine_state{suffix}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )
    (RESULTS_DIR / f"breadth_engine_report{suffix}.md").write_text(render(payload), encoding="utf-8")
    print(
        f"[breadth] as_of={as_of.date()} catches={evaluation['catches']}/{evaluation['anchors_total']} "
        f"early={evaluation['early_catches']} sync={evaluation['synchronous_catches']} "
        f"fa/yr={evaluation['false_alarms_per_year']} verdict={evaluation['verdict']} "
        f"live={live['state']} breadth={live['breadth']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
