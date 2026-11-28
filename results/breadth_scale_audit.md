# Scale Audit - nominal-difference sigma vs log-return sigma

Date: 2026-11-28. Data: `data/forward_matrix_2026_11_28.csv` (frozen history + 45 real rows).
Engines compared: v1.0 (`268d6b6b…`, nominal differences) and v1.1 (`a606d60f…`, log returns for strictly positive levels).
Both use the same rule and thresholds: 4 of 8 layers, 1.5 sigma, weekly, 2-week exit.

## 1. What 1.5 sigma actually means

| Column | 1.5 sigma on nominal differences (pre-2005) | As % of the 2026 level | 1.5 sigma on log returns (pre-2005) |
|---|---|---|---|
| S_01 | 39.37 points | 0.53 % of ~7,377 | **3.701 %** |
| S_02 | $10.41 | 0.26 % of ~4,075 | **3.045 %** |
| S_08 | $2.49 | ~2.3 % of ~107 | **8.507 %** |
| S_03 | 3.76 VIX points | - | 14.98 % |
| S_05 | 0.109 points | - | 3.78 % |
| S_07 | 25,522 claims | - | 6.42 % |

The v1.0 threshold is a **nominal** sigma. Because price levels roughly doubled or
tripled since 2004, the same 39-point move that was 3.7 % in 2004 is 0.53 % today.
The threshold therefore becomes easier every decade: a measurement defect, not a
tuning choice. Columns that can be negative (S_04 curve spread, S_06 NFCI) cannot
use log returns and stay on differences in both engines.

## 2. November 2026 under the corrected conditioning

| Week | v1.0 (nominal diff) | v1.1 (log returns) |
|---|---|---|
| 2026-09-25 | QUIET, 1/8 | QUIET, 1/8 |
| 2026-10-09 | QUIET, 1/8 | QUIET, 0/8 |
| 2026-10-16 | WATCH, 3/8 | QUIET, 1/8 |
| 2026-11-06 | **ALARM, 4/8** | **WATCH, 3/8** (S_02, S_03, S_08) |
| 2026-11-20 | **ALARM, 4/8** | **WATCH, 3/8** (S_01, S_03, S_05) |
| 2026-11-27 | ALARM (clearing), 2/8 | WATCH, 1/8 (S_02) |

The two November ALARM weeks **do not survive** scale-invariant conditioning.
The moves were real (-16.18 % oil on 06 Nov, -9.01 % equities on 20 Nov), but the
4/8 breadth was reached only because nominal thresholds had shrunken: S_01 was
+1.06 log-sigma on 06 Nov and S_08 +0.56 on 20 Nov, both below 1.5.

## 3. The same defect inflated the historical score

| Anchor | v1.0 lead (days) | v1.1 lead (days) |
|---|---|---|
| NBER_2007 | +22 | +22 |
| GFC_2008 | -4 | -4 |
| EURO_DEBT_2011 | +7 | +7 |
| OIL_DECLINE_2014 | miss | miss |
| HY_ENERGY_2015 | 0 | 0 |
| COVID_2020 | +1 | **miss** |
| UKRAINE_2022 | +27 | **+13** |
| SVB_2023 | 0 | 0 |

| Metric | v1.0 | v1.1 |
|---|---|---|
| Catches | 7/8 | **6/8** |
| Early (lead >= 1 day) | 4 | **3** |
| Synchronous/late | 3 | 3 |
| False alarms / year | 0.877 | **0.419** |
| Verdict against the gate (>=6/8, <=2/yr) | PASS | **PASS (at the boundary)** |

## 4. Conclusion

1. The critique is correct: v1.0's "1.5 sigma" is nominal and not comparable
   across decades. The November 2026 ALARM is **withdrawn**; corrected state is
   WATCH (3/8).
2. The defect also inflated the historical result: the honest scale-invariant
   score is **6/8, 3 early, 0.42 false alarms/year**, with COVID_2020 missed and
   the Ukraine lead halved.
3. The rule and thresholds were not changed. v1.1 differs only in conditioning,
   which is a measurement correction. v1.0 stays in the repository as an
   annotated historical record, not as a valid forward engine.
4. Remaining limitation: 6/8 sits exactly on the acceptance floor. A stricter
   gate (early >= 4) would fail v1.1, so the gate wording matters and is stated.
