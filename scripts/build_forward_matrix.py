"""Build the forward matrix (frozen history + real rows to 2026-11-28).

The frozen blind matrix is never modified.  This script appends genuinely new
observations from the same sources used to build it:

* S_01, S_02  - Yahoo ^GSPC / GC=F (exact match with the frozen boundary).
* S_03..S_07  - FRED series from the local cache; weekly series keep their
  Thursday availability shift.
* S_08         - FRED DCOILBRENTEU when reachable; otherwise Yahoo BZ=F spliced
  with a multiplicative factor so the 2026-09-25 level is continuous (the
  factor is reported, never hidden).

Rows are business days; missing releases are carried forward (no bfill).
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FROZEN = DATA / "blind_matrix_2026_09_25.csv"
OUTPUT = DATA / "forward_matrix_2026_11_28.csv"
END = "2026-11-28"
START_NEW = "2026-09-28"


def _yahoo(symbol: str) -> pd.Series:
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{symbol}?period1=1751328000&period2=1796083200&interval=1d"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.loads(response.read())
    result = payload["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]
    pairs = [(pd.Timestamp(t, unit="s").normalize(), float(c)) for t, c in zip(timestamps, closes) if c]
    series = pd.Series([v for _, v in pairs], index=pd.DatetimeIndex([d for d, _ in pairs]))
    return series[~series.index.duplicated(keep="last")].sort_index()


def _cache(series_id: str) -> pd.Series:
    frame = pd.read_csv(DATA / f"{series_id}.csv")
    date_col, value_col = frame.columns[0], frame.columns[1]
    frame[date_col] = pd.to_datetime(frame[date_col], errors="coerce")
    frame[value_col] = pd.to_numeric(frame[value_col], errors="coerce")
    frame = frame.dropna().sort_values(date_col)
    return pd.Series(frame[value_col].to_numpy(float), index=pd.DatetimeIndex(frame[date_col]))


def _fred_recent(series_id: str) -> pd.Series | None:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd=2026-09-01&coed={END}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            frame = pd.read_csv(response)
    except Exception as exc:
        print(f"[forward] {series_id} live fetch failed: {exc}")
        return None
    date_col, value_col = frame.columns[0], frame.columns[1]
    frame[date_col] = pd.to_datetime(frame[date_col], errors="coerce")
    frame[value_col] = pd.to_numeric(frame[value_col], errors="coerce")
    frame = frame.dropna().sort_values(date_col)
    return pd.Series(frame[value_col].to_numpy(float), index=pd.DatetimeIndex(frame[date_col]))


def _daily(series: pd.Series, index: pd.DatetimeIndex, availability_days: int = 0) -> pd.Series:
    shifted = pd.Series(
        series.to_numpy(float), index=pd.DatetimeIndex(series.index) + pd.Timedelta(days=availability_days)
    )
    return shifted.reindex(index, method="ffill")


def main() -> int:
    frozen = pd.read_csv(FROZEN, parse_dates=["date"]).set_index("date").sort_index()
    boundary = frozen.index[-1]
    new_index = pd.bdate_range(START_NEW, END)
    full_index = frozen.index.append(new_index)

    spx = _yahoo("%5EGSPC")
    gold = _yahoo("GC%3DF")
    futures_oil = _yahoo("BZ%3DF")
    spot_oil = _fred_recent("DCOILBRENTEU")
    if spot_oil is not None and len(spot_oil) > 5:
        oil_source = spot_oil
        oil_note = "FRED DCOILBRENTEU"
        oil_scale = 1.0
    else:
        # Additive splice: preserves dollar changes exactly (a multiplicative
        # scale would inflate the z-scores of the oil column by ~11%).
        boundary_spot = float(frozen.loc[boundary, "S_08"])
        boundary_fut = float(futures_oil.loc[:boundary].iloc[-1])
        oil_scale = 1.0
        oil_source = futures_oil + (boundary_spot - boundary_fut)
        oil_note = (
            "Yahoo BZ=F additively spliced: level shifted by "
            f"{boundary_spot - boundary_fut:+.4f} to match the frozen 2026-09-25 level"
        )

    columns = {
        "S_01": (spx, 0),
        "S_02": (gold, 0),
        "S_03": (_cache("VIXCLS"), 0),
        "S_04": (_cache("T10Y2Y"), 0),
        "S_05": (_cache("BAA10Y"), 0),
        "S_06": (_cache("NFCI"), 4),
        "S_07": (_cache("ICSA"), 4),
        "S_08": (oil_source, 0),
    }

    forward = pd.DataFrame(index=new_index)
    boundary_diff = {}
    for column, (source, lag) in columns.items():
        daily = _daily(source, full_index, availability_days=lag)
        forward[column] = daily.reindex(new_index).to_numpy()
        boundary_diff[column] = round(
            abs(float(daily.loc[boundary]) - float(frozen.loc[boundary, column])), 3
        )

    combined = pd.concat([frozen, forward])
    if combined[list(columns)].isna().any().any():
        raise SystemExit("forward matrix has gaps")
    if float(combined["S_02"].iloc[-1]) <= 1000:
        raise SystemExit("S_02 identity check failed")
    if float(combined["S_08"].iloc[-1]) <= 20:
        raise SystemExit("S_08 identity check failed")
    if combined.index.max() > pd.Timestamp(END):
        raise SystemExit("cutoff violated")

    combined.index.name = "date"
    combined.to_csv(OUTPUT)

    # Provenance: last raw observation per column at build time.
    provenance = {}
    for column, (source, lag) in columns.items():
        provenance[column] = {
            "last_raw_observation": source.index[-1].strftime("%Y-%m-%d"),
            "last_raw_value": round(float(source.iloc[-1]), 4),
            "availability_shift_days": lag,
            "oil_note": oil_note if column == "S_08" else None,
        }
    (ROOT / "results" / "forward_data_sources_2026_11_28.json").write_text(
        json.dumps(
            {
                "frozen_matrix_last_row": boundary.strftime("%Y-%m-%d"),
                "new_rows": int(len(new_index)),
                "oil_note": oil_note,
                "columns": provenance,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(
        f"[forward] rows={len(combined)} new={len(new_index)} "
        f"range={combined.index.min().date()}..{combined.index.max().date()} -> {OUTPUT}"
    )
    print(f"[forward] oil source: {oil_note}")
    print(f"[forward] boundary diffs vs frozen: {boundary_diff}")
    for column, info in provenance.items():
        print(
            f"[forward] {column}: last raw {info['last_raw_observation']} "
            f"= {info['last_raw_value']} (+{info['availability_shift_days']}d availability)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
