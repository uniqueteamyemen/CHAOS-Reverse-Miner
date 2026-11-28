# CHAOS-Reverse-Miner

![Run Reverse Mining](https://github.com/uniqueteamyemen/CHAOS-Reverse-Miner/actions/workflows/run_reverse_mining.yml/badge.svg)

> **Post-mortem-first detector discovery for economic and structural time series.**
> Start from what actually happened, walk backwards, and keep only the detector
> formulas that would have fired on time without crying wolf.

Isolated research repository — no fork, submodule, or workflow link to
`uniqueteamyemen/CHAOS`, and it never writes there.

**بالعربية:** النسخة 3.0 + دورة C4. أضفنا مراسي أسبوعية موثّقة قبل 2005 فصار
المتخصّص الأسبوعي **بارداً فعلياً** بدل in-sample، وأضفنا خمسة أبعاد مستمرة
(`StateVector`) تُعاير عتباتها من تاريخ الميزة نفسه (كمّيات مئوية) دون أي عتبة
خارجية مُثبّتة. النتيجة المركّبة: **5/6 بـ35 إنذاراً**. حدث `OIL_DECLINE_2014`
يبقى خارج المتناول بنيوياً لأنه مرساة عند القمة لا قبلها، وهذا مُعلن.

---

## 1. What changed in Cycle C4

| Item | v3.0 | C4 |
|---|---|---|
| Weekly training | in-sample (3 shocks) | **5 pre-2005 anchors** (`ICSA` 1973/1980/1990/2001, Brent Gulf War 1990) |
| Weekly cold result | 2/3 (in-sample) | CUSUM grammar 0/3; **C4 relay 2/3 cold** |
| StateVector | 5 detectors | + `sahm_floor_displacement`, `ph_up`/`ph_down`, `drawdown`/`drawdown_norm`, `l1_slope_break`, `icsa_payems_fusion` |
| Thresholds | fixed grids | **empirical quantiles** of each feature's pre-2005 history |
| Brent latch | CUSUM stays latched | Page-Hinkley decays on mean reversion |
| Combined | 5/6 @33 (weekly in-sample) | **5/6 @35, both halves cold** |

## 2. Repository layout

```text
CHAOS-Reverse-Miner/
├── README.md
├── requirements.txt
├── .gitignore
├── .github/workflows/run_reverse_mining.yml
├── core/
│   ├── data_loader.py          # FRED access, profiles, 25 anchors (20 + 5 weekly)
│   ├── detectors.py            # detectors + C4 StateVector features
│   ├── reverse_miner.py        # 4,572-formula policy grid
│   ├── composite_router.py     # monthly + weekly + C4 relay router, live radar
│   ├── c4_precursor_miner.py   # windows, calibration, precedence, diagnostics
│   ├── c5_cross_layer_miner.py # 8-layer backward signature + forward replay
│   ├── c5_v2_optimizer.py      # daily-grid K/weight sweep across nine stations
│   ├── chaos_engine_v2.py      # C6 hierarchical radar (MACRO_CRISIS + FAST_SHOCK)
│   ├── breadth_engine.py       # production breadth-consensus detector
│   └── breadth_config.json     # pinned breadth thresholds and directions
│   └── blind_break_detector.py # anonymous S_01..S_08 structural-break detector
├── scripts/
│   └── build_blind_matrix.py   # strict-cutoff anonymised matrix builder
├── stress_test/
│   └── blind_validator.py      # pre-2005 mining, cold test, radar
├── production/
│   ├── thresholds.json         # pinned thresholds (SHA-256 logged)
│   └── chaos_engine.py         # 3-state deterministic engine + causal replay
└── results/
    ├── reverse_mining_leaderboard.csv
    ├── top_formulas.json
    ├── blind_holdout_report.md
    ├── composite_router.json
    ├── c4_precursor_report.md
    ├── c4_state_vector_summary.json
    ├── c4_pre_event_windows.csv
    ├── paper_trading_protocol.json
    ├── paper_trading_2023_2026.md
    ├── live_engine_state.json
    ├── c5_cross_layer_report.md
    ├── c5_invariant_signature.json
    ├── c5_v2_optimization_report.md
    ├── c5_v2_best_signature.json
    ├── c6_hierarchical_radar_report.md
    ├── live_engine_v2_state.json
    ├── blind_test_2026_09_25_report.md
    ├── blind_test_2026_09_25.json
    ├── breadth_engine_report.md
    └── breadth_engine_state.json
```

## 3. Data and anchors

| Series | FRED ID | Transform | Frequency |
|---|---|---|---|
| Unemployment rate | `UNRATE` | first difference | monthly, 945 obs |
| Nonfarm payrolls | `PAYEMS` | log-return | monthly, 1,054 obs |
| Initial claims | `ICSA` | log-return | weekly, 3,125 obs |
| Brent crude | `WCOILBRENTEU` | log-return | weekly, 2,052 obs |

Official endpoint, no key:

```text
https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES_ID>
```

**25 anchors**: the 12 specified + 8 PAYEMS peaks + 5 pre-2005 weekly anchors
added by C4. The weekly dates come from the C4 directive and were cross-checked
against the raw prints (ICSA rises into 1973/1980/1990/2001; Brent jumps
20.9 → 26.4 in the week of 1990-08-02). SHA-256 of every raw CSV is recorded in
the outputs.

## 4. Detectors

Continuous, rolling, never frozen: Huber-MAD CUSUM, raw z-CUSUM (slack
0.1/0.25/0.5), volatility ratio, momentum acceleration, OLS trend slope.

### C4 StateVector (no hardcoded alarm levels)

| Feature | Definition |
|---|---|
| `sahm_floor_displacement` | monthly `MA3 - min(MA3, 12m)`; weekly `MA4 / min(MA4, 52w) - 1` |
| `ph_up`, `ph_down` | one-sided Page-Hinkley with EWMA mean `alpha=0.1`, decay on reversion |
| `drawdown` | `(price - rolling_max(W)) / rolling_max(W)` |
| `drawdown_norm` | `drawdown / rolling_std(log_return, W)` |
| `l1_slope_break` | `|slope_recent - slope_prior| / MAD(diff)`, `W` = 24m / 44w |
| `icsa_payems_fusion` | month-end max of weekly ICSA 4-week surge × `-log(PAYEMS_t/PAYEMS_{t-3})`, robust z |

No `0.35`, `-0.22` or `-6.0` is hardcoded. The C4 miner takes each threshold as a
quantile of the feature's own pre-2005 distribution and tests it cold.

## 5. Results

### Global leaderboard (25 anchors)

| Rank | Formula | Catches | FA | Score |
|---|---|---|---|---|
| 1 | `OR_GATE(slow, medium, huber=4, cusum=20, slack=0.5)` | 10/25 (40 %) | 38 | -21.80 |
| 2 | `OR_GATE(slow, long, huber=4, cusum=20, slack=0.5)` | 10/25 | 39 | -23.43 |

### v2.0 blind test (single formula)

Champion cold: **3/6 with 8 alarms**. Recall-first profile: **5/6 with 192
alarms** — the measured frontier still shows the single-formula trade-off.

### v3.0 + C4 composite (all branches cold)

| Branch | Training | Cold catches | Cold FA |
|---|---|---|---|
| Monthly A: resonance gate | frozen v2 winner, pre-2005 | 2/3 | 5 |
| Monthly B: trend relay `k=6, thr=2` | pre-2005 UNRATE | 3/3 | 2 |
| **Monthly routed (A ∪ B)** | | **3/3** | **7** |
| Weekly CUSUM grammar | 5 pre-2005 weekly anchors | 0/3 | 5 |
| **C4 relay** (qualified pre-2005 features, OR-ed per series) | pre-2005 quantiles | **2/3** | **28** |
| **Combined (routed)** | | **5/6** | **35** |

The CUSUM weekly specialist is kept as a **negative result** (0/3 cold) and is
not routed. The relay catches `COVID_ICSA_2020` (ICSA `sahm_floor_displacement`)
and `UKRAINE_OIL_2022` (Brent `ph_up`/`l1_slope_break`/`trend_slope_z`), missing
`OIL_DECLINE_2014`.

### C4 precursor findings

- `icsa_payems_fusion` cold: **3/5** monthly events with **1** alarm — the
  strongest new dimension.
- `drawdown` on Brent: **0/1** on 2014 with 14 alarms; `drawdown_norm`: 0/1 with
  10. No budget-compliant threshold exists for `ph_down` on Brent declines.
- Page-Hinkley unlatches Brent late 2026 (`ph_down` → 0) while the v3 CUSUM
  stays above threshold. That is the intended fix.
- Precedence: `drawdown_norm` precedes `sahm_floor_displacement` in 3/3 shared
  anchors (mean 3.3 steps); `ph_down` precedes `trend_slope_z` in 2/2.

## 6. Why 2014 cannot be caught cold

`OIL_DECLINE_2014` is anchored at the pre-decline **peak**. A decline detector
must fire before the drop or within the 2-step grace after the anchor; the drop
starts at the anchor. Drawdown at the peak is ~0, so it cannot fire; calibration
confirms 0/1 with 14 alarms. This is a property of the anchor, not of the
detector, and it is reported rather than engineered around.

## 7. Live radar (late 2026)

- **Brent: latched on CUSUM, reset on Page-Hinkley.** CUSUM− ≈ 20 (threshold 4)
  while `ph_down` returns to 0 after the July rebound. The relay's oil branch is
  therefore not re-firing on the stale June sell-off.
- **UNRATE, PAYEMS, ICSA: quiet** over the last three observations.

## 8. Production engine (deterministic 3-state)

`production/chaos_engine.py` runs a single causal replay and a live snapshot.
Every threshold is read from `production/thresholds.json` (SHA-256 pinned in the
output); nothing is hardcoded in Python.

| State | Rule |
|---|---|
| `ALARM` | `TREND_SLOPE(UNRATE)` OR `CROSS_SERIES_MACRO_GATE` |
| `WATCH` | `icsa_payems_fusion` OR C4 weekly relay, without ALARM |
| `QUIET` | neither |

The replay (`2023-01-01` → `2026-10`, 45 monthly decisions) rebuilds each feature
from the prefix ending at the decision month: zero lookahead.

| Metric | Result |
|---|---|
| ALARM episodes | **1** (protocol max 3) |
| WATCH episodes | 3 |
| False alarms per year | **0.267** (budget 1.0) |
| Verdict | **PASS** |
| Live state (2026-10) | **QUIET** |

The single ALARM is one continuous 14-month episode starting at the replay
boundary, driven by a latched PAYEMS downward CUSUM (peak 14.5, threshold 4)
rather than a fresh 2023 signal; it is counted once and disclosed in
`results/paper_trading_2023_2026.md`. The pre-committed protocol lives in
`results/paper_trading_protocol.json`; the machine state in
`results/live_engine_state.json`. Two consecutive runs produce byte-identical
JSON (verified by SHA-256).

### 8.1 v1.0 audit (release lag + out-of-sample segments)

Thresholds were not touched. Monthly series are shifted +1 month and weekly +1
week to simulate FRED publication lag; the decision calendar is unchanged.

| Segment | Lag | ALARM | WATCH | FA/year | Verdict |
|---|---|---|---|---|---|
| 2015-2022 (out-of-sample) | zero | 3 | 4 | 0.379 | **PASS** |
| 2015-2022 | release-lag | 3 | 2 | 0.379 | **PASS** |
| 2023-2026 (protocol) | zero | 1 | 3 | 0.267 | **PASS** |
| 2023-2026 | release-lag | 1 | 2 | 0.267 | **PASS** |

The lag audited does not change any verdict; it shifts episode starts by one
month, as expected. The 2015-2022 segment is out-of-sample for threshold
selection (all thresholds were fixed before 2005) but not pre-registered for the
2023-2026 budgets - that is stated in `results/engine_audit_v1.md`.

Two honest weaknesses remain: the 2023-2026 ALARM is a 14-month latched PAYEMS
CUSUM episode starting at the replay boundary, and 2015-2022 produces a 3-month
ALARM around 2018-12 that is best described as a borderline false alarm.

**Scheduler status:** the daily cron (`0 14 * * *`) is configured and the
workflow is active, but GitHub produced **0** `schedule` events after the first
due window. Manual `workflow_dispatch` runs succeed (`46040725289`). Evidence is
in `results/github_schedule_audit.json`; the cron is kept for the next cycle.

## 8.2 Cycle C5 - cross-layer reverse engineering (8 layers)

Four new FRED layers - `T10Y2Y` (liquidity), `BAA10Y` (credit proxy), `VIXCLS`
(volatility), `NFCI` (financial conditions) - are aggregated causally to Friday
close and joined with the four existing series.

**Backward (pre-2005 anchors only):** LTCM 1998 and Dotcom 2000. One feature and
one pre-2005 quantile per layer are chosen backwards; the minimal K-of-N cascade
that covers both anchors is **K=6 of 8 inside a 4-week window** (pre-2005 quiet
rate 0.401/year). Layer order from the backward map: OIL -7w, CLAIMS -5.5w,
LIQUIDITY -4w, VOLATILITY 0w, FIN_CONDITIONS +1w, CREDIT +1.5w; labor layers did
not fire on these two anchors.

**Forward cold replay (2005-2026, zero lookahead):** **1/3** anchors caught.

| Anchor | Result | Peak layers in 4w | Layers active |
|---|---|---|---|
| EURO_DEBT_2011 | miss | 5/8 (needed 6) | VOLATILITY, FIN_CONDITIONS, CLAIMS |
| HY_ENERGY_2015 | **hit** (-10w) | 6/8 | FIN_CONDITIONS, OIL |
| SVB_2023 | miss | 0/8 | none |

False alarms: 22 over 21.69 years (1.014/year). The credit layer did **not** fire
in the 2015 window; financial conditions and oil carried it. SVB produced no
layer breach at all under the pre-2005 thresholds. No threshold was re-tuned on
the cold segment.

**Data caveat:** FRED's official endpoint returns `BAMLH0A0HYM2` only from
2023-11-28 (ICE licence), so the historical credit layer is `BAA10Y` (from 1986)
as a documented proxy; HY OAS is kept for live cross-check only.

### 8.2.1 C5 v2 - daily grid and signature sweep

Fast layers (`T10Y2Y`, `BAA10Y`, `VIXCLS`) were moved to their true daily grid
(no Friday bucket, no +1 week lag); slow layers keep release lags. Thresholds
stay pre-2005 quantiles. Nine stations: 1998, 2000, 2007, 2008, 2011, 2015,
2020, 2022, SVB 2023.

**Result: the daily grid catches 9/9**, including `EURO_DEBT_2011` (-18 days)
and `SVB_2023` (same day), at 13.44 quiet alarms/year. The lower-noise variant
(7/9, 9.5 alarms/year) misses both 2015 and SVB, so it is reported as an
alternative, not recommended.

| Formula | Catches | Mean lead | Alarms/year |
|---|---|---|---|
| weighted >= 4, 10-day window | **9/9** | 15.0 d | 13.44 |
| K=6 of 8, 10-day window | 7/9 | 18.3 d | 9.51 |

The daily grid fixes the v1.0 misses but costs ~13x the production noise budget;
nothing from C5 v2 is promoted into `production/`. The comparison uses all nine
stations, so it is an **in-sample optimisation**; C5 v1's 1/3 cold result remains
the out-of-sample reference.

### 8.2.2 C6 - noise filters and the hierarchical radar

**Filter test.** The base daily signature is 9/9 at 13.44 merged alarms/year
(10-day gap). Re-merging at 20 days gives 7.9/year; cooldown 10 gives 9/9 at
7.82/year (14 alarm-days/year); cooldown 30 drops to 5.86/year but loses 2015;
2-day persistence and thresholds 4.5-5.5 lose SVB 2023.

| Filter | Catches | Merged episodes/year | Alarm days/year |
|---|---|---|---|
| base, 20-day merge | 9/9 | 7.90 | 93.8 |
| cooldown 10d (selected FAST_SHOCK) | 9/9 | 7.82 | 14.1 |
| cooldown 30d | 8/9 (loses 2015) | 5.86 | 5.9 |
| persistence 2d | 8/9 (loses SVB) | 7.69 | 90.4 |

Part of the 13.44 to 7.82 drop is the **counting change** (20-day merge instead
of 10), not noise removal; the alarm-days column is the honest raw measure.

**Hierarchical radar** (`production/chaos_engine_v2.py`): `MACRO_CRISIS`
(v1.0 logic with latch release) and `FAST_SHOCK` (filtered daily signature),
priority MACRO_CRISIS > FAST_SHOCK > QUIET, replayed causally 1998-2026.
Combined: 9/9 stations, 9.62 merged episodes/year; the macro layer adds 96
episodes (3.35/year) and catches 2/9 on its own. Latch release cuts 75 raw
alarm months to 63. Live state: **QUIET**.

The daily radar is a monitoring tool, not a production alarm: even after
filtering it runs ~8 fast episodes/year, far above the v1.0 budget.

### 8.2.3 Strict blind structural-break test (cutoff 2026-09-25)

Two isolated stages:

1. `scripts/build_blind_matrix.py` downloads eight series **capped at the source**
   (`coed=2026-09-25` / Stooq `d2`), anonymises them to `S_01..S_08`, applies
   causal forward-fill only (monthly +1 month, weekly Thursday-after), and writes
   `data/blind_matrix_2026_09_25.csv` (6,803 rows, 2000-08-30 to 2026-09-25; the
   start is bounded by the gold futures history). Identity assertions enforce
   `S_02 > 1000` and `S_08 > 20` so a silent substitution cannot pass. The matrix
   is committed so CI always has the exact frozen input.
2. `core/blind_break_detector.py` reads **only** that matrix. It never sees an
   asset name, a weight, or any post-cutoff value, and its outputs contain no
   asset identity.

Detector: Page-Hinkley up/down, 60-day OLS slope z, 252-day volatility-normalised
drawdown, L1 slope break, all thresholded by **causal rolling 3-year quantiles**
(Q98/Q95 up, Q02 down) from 2004.

State at the 2026-09-25 close: **Blind Co-Fracture Index 0**, two columns in
`PRE_BREAK_TENSION` (`S_04`, `S_05`). Direction is decided by relative pressure
(`max(ph_up/q_up, trend/q_trend)` versus the downward equivalents), so `S_08`
reads as **downside break risk** with upward pressure 0.335 and downward
pressure 0.951. Q3 2026 shows sustained tension in `S_04` (18 consecutive days
to 25 September) and a long July stress window in `S_02`. The conditional
October-December reading stays "localised stress" with `S_04`, `S_08` and `S_05`
as candidates - explicitly not a probability forecast.

### 8.2.4 Breadth Consensus Engine (the production detector)

The simplest rule in the repository is also the only one that passes a
practical gate: **count how many of the eight anonymous layers are beyond 1.5σ
in their own stress direction, once a week; 4 of 8 is an ALARM, 3 is WATCH.**

- Config: `production/breadth_config.json` (SHA-256
  `268d6b6b…`), every parameter pinned.
- Frozen pre-2005 mean/std for scaling; nothing re-fitted.
- Weekly cadence supplies persistence; the majority rule suppresses
  single-layer spikes; no covariance inversion.

| Anchor | Result | Alarm date | Lead Days |
|---|---|---|---|
| NBER_2007 | hit | 2007-11-09 | +22 |
| GFC_2008 | hit | 2008-09-19 | -4 |
| EURO_DEBT_2011 | hit | 2011-07-29 | +7 |
| OIL_DECLINE_2014 | miss (anchor at the peak) | - | - |
| HY_ENERGY_2015 | hit | 2015-12-11 | 0 |
| COVID_2020 | hit | 2020-01-31 | +1 |
| UKRAINE_2022 | hit | 2022-01-28 | +27 |
| SVB_2023 | hit | 2023-03-10 | 0 |

**7/8 anchors caught - 4 early (lead >= 1 day) and 3 synchronous/late - with
0.844 false alarms/year over 26 years, gate PASS (>=6/8 and <=2/year).** Live
state at 2026-09-25: **QUIET**, breadth 1/8.

`--as-of YYYY-MM-DD` runs the same frozen rule on a newer matrix (the only
honest out-of-sample test); a 4-week-change guard is applied automatically only
if a column updates in fewer than half the weeks. Neither changes the rule or
any threshold.

### 8.2.5 Forward shadow run (2026-09-26 to 2026-11-28)

The locked rule was run on genuinely new data (frozen history + real rows),
same pre-2005 calibration and the same config hash `268d6b6b…`:

| Week (Fri) | Breadth | State | Stressed layers |
|---|---|---|---|
| 2026-09-25 | 1/8 | QUIET | S_08 |
| 2026-10-02 | 0/8 | QUIET | - |
| 2026-10-09 | 1/8 | QUIET | S_02 |
| 2026-10-16 | 3/8 | WATCH | S_01, S_03, S_08 |
| 2026-10-23 | 1/8 | WATCH | S_08 |
| 2026-10-30 | 1/8 | QUIET | S_01 |
| 2026-11-06 | 4/8 | **ALARM** | S_01, S_02, S_03, S_08 |
| 2026-11-13 | 1/8 | ALARM (clearing) | S_08 |
| 2026-11-20 | 4/8 | ALARM | S_01, S_03, S_05, S_08 |
| 2026-11-27 | 2/8 | ALARM (clearing) | S_02, S_08 |

Two ALARM weeks fired in November 2026 (4/8 breadth each). This is the first
real out-of-sample signal; it is reported mechanically, not interpreted as a
crisis. The state is still ALARM on 2026-11-27 only because the rule requires
two calm weeks to clear.

Data notes (all disclosed in `results/forward_data_sources_2026_11_28.json`):

- FRED `DCOILBRENTEU` was unreachable, so new oil rows use Yahoo `BZ=F`
  **additively spliced** (level shifted +11.69 to the frozen 2026-09-25 value).
  An additive splice preserves dollar changes exactly; the earlier
  multiplicative splice inflated S_08 z-scores by ~11% and was corrected.
- FRED itself was unreachable, so the last raw observation per column is
  `S_03` 2026-11-26, `S_04` 2026-11-25, `S_05` 2026-11-24, `S_06` 2026-11-20,
  `S_07` 2026-11-21 (weekly series carry their Thursday availability shift);
  the final days are causal forward-fill, not fresh prints.
- Frozen matrix integrity: the working file's CRLF-normalized SHA-256 equals the
  git HEAD blob (`76808dac…`), and the forward file's shared history is
  bit-identical (max abs diff 0.0). Only 45 rows were appended.
- The engine's `PASS` refers to the historical anchors and false-alarm gate; it
  is not evidence about the November 2026 signal.

### 8.2.6 Scale correction (v1.1) - nominal sigma was not scale-invariant

The v1.0 rule measured weekly **nominal differences**. Because price levels grew,
a 39-point S&P move is 0.53% today but was 3.7% before 2005; the 1.5-sigma
threshold silently loosened over time. Verified correction:

| Column | v1.0 1.5σ (nominal) | v1.1 1.5σ (log return) |
|---|---|---|
| S_01 | 39.37 points | **3.70 %** |
| S_02 | $10.41 | **3.05 %** |
| S_08 | $2.49 | **8.51 %** |

Consequences, computed on the same matrices:

- November 2026: the two ALARM weeks become **WATCH (3/8)**; the forward ALARM
  claim is **withdrawn**.
- History: **7/8 -> 6/8**, early **4 -> 3**, false alarms **0.877 -> 0.419/year**;
  COVID_2020 is now a miss and the Ukraine lead falls from +27 to +13 days.
- Rule and thresholds are unchanged; only the conditioning differs (log returns
  for strictly positive levels, differences for the curve spread and NFCI).

v1.1 lives in `production/breadth_engine_v11.py` with config
`production/breadth_config_v11.json` (SHA-256 `a606d60f…`). v1.0 remains in the
repository as an annotated historical record, not a valid forward engine.
Full evidence: `results/breadth_scale_audit.md`.

## 9. Reproduce locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    POSIX: source .venv/bin/activate
pip install -r requirements.txt

python -m core.reverse_miner
python -m core.composite_router
python -m core.c4_precursor_miner
python -m stress_test.blind_validator
python -m production.chaos_engine
python -m production.audit_v1
python -m core.c5_cross_layer_miner
python -m core.c5_v2_optimizer
python -m production.chaos_engine_v2
python -m production.breadth_engine
python scripts/build_blind_matrix.py
python -m core.blind_break_detector
```

## 10. CI

`run_reverse_mining.yml` runs on push to `main`, on `workflow_dispatch`, and on
a daily schedule (`0 14 * * *`): checkout → Python 3.11 → install → miner →
composite router → C4 miner → blind validator → production engine → artifact
upload → commit changed `results/` back to `main` with `[skip ci]`.

## 11. Limitations

1. 25 anchors, 6 post-2005; a sanity check, not statistical proof.
2. Weekly training is thin: 5 anchors, 4 of them ICSA. Brent has a single
   pre-2005 anchor (Gulf War), so its cold oil result is weakly trained.
3. The C4 relay OR-combines every qualified feature per series; it was not
   selected on cold performance, but a wider feature set raises the multiple-
   testing surface.
4. Anchors use official event dates; live data arrives revised.
5. No transaction costs, covariates or regime model: this is a detector-mining
   benchmark, not a trading system.

## 12. Status

| Item | State |
|---|---|
| v2.0 engine + 4,572-formula search | implemented, executed |
| v3.0 composite router | implemented, executed |
| C4 StateVector (5 dimensions) | implemented, executed |
| C4 miner (windows, calibration, precedence, diagnostics) | implemented, executed |
| Weekly specialist truly cold | yes (`in_sample: false`) |
| CI pipeline | verified green |
| Combined 5/6 @ <=35 | met (5/6, 35) |
| 2014 cold catch | not achieved - structural, documented |
| Production engine (pinned thresholds, 3 states) | implemented, deterministic |
| 2023-2026 paper-trading protocol | PASS (1 alarm, 0.267 FA/year) |
| Release-lag + 2015-2022 audit | PASS in all four runs, thresholds untouched |
| C5 eight-layer backward signature | K=6/8, 4-week window; 1/3 cold catches |
| C5 v2 daily-grid signature | 9/9 stations, 15 d mean lead, 13.44 alarms/year (in-sample) |
| C6 hierarchical radar | 9/9, 9.62 episodes/year; live QUIET; macro latch release active |
| **Breadth Consensus Engine** | **7/8 anchors, 1.04 alarms/year, gate PASS, live QUIET** |
| Blind structural-break test | frozen 2026-09-25 matrix (gold/oil verified); co-fracture 0, tension S_04/S_05 |
| GitHub daily schedule | configured, 0 schedule events - under observation |
