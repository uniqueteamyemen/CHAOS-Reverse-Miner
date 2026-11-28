"""Weekly forward log for the locked breadth engine (no logic change).

Imports the frozen engine functions and prints the week-by-week record of the
forward matrix, so the locked rule is the only source of truth.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from production.breadth_engine import _state_series, _weekly_stress, load_config

MATRIX = ROOT / "data" / "forward_matrix_2026_11_28.csv"
OUT = ROOT / "results" / "forward_week_log_2026_11_28.md"
START = "2026-09-25"


def main() -> int:
    config, config_hash = load_config()
    frame = pd.read_csv(MATRIX, parse_dates=["date"]).set_index("date").sort_index()
    weekly, stress, adapted = _weekly_stress(frame, config)
    breadth = (stress > float(config["thresholds"]["stress_z"])).sum(axis=1)
    state = _state_series(breadth, config)
    threshold = float(config["thresholds"]["stress_z"])

    window = weekly.index[weekly.index >= pd.Timestamp(START)]
    lines = [
        "# Forward Week Log - 2026-09-25 to 2026-11-28",
        "",
        f"Config SHA-256: `{config_hash}`",
        f"Frequency guard adapted columns: {', '.join(adapted) or 'none'}",
        "",
        "| Week (Fri) | Breadth | State | Stressed layers |",
        "|---|---|---|---|",
    ]
    for date in window:
        layers = [c for c in stress.columns if float(stress.loc[date, c]) > threshold]
        lines.append(
            f"| {date.strftime('%Y-%m-%d')} | {int(breadth.loc[date])}/8 | {state.loc[date]} | "
            f"{', '.join(layers) or '-'} |"
        )
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
