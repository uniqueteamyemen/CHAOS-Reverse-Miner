# Breadth Consensus Engine v1.1 - scale-invariant report

Same rule and thresholds as v1.0; the only change is the conditioning of
strictly positive columns (log returns) so the 1.5-sigma threshold keeps the
same economic meaning across decades.

Config SHA-256: `a606d60fb1234cb43ad855343842d4464caa3d56f3ab3e45ce9f90a1b7b2d009`
As of: `2026-09-25` (forward-shadow: False)

## Result

| Anchor | Date | Result | Alarm date | Lead Days | State at anchor |
|---|---|---|---|---|---|
| NBER_2007 | 2007-12-01 | **hit** | 2007-11-09 | 22 | WATCH |
| GFC_2008 | 2008-09-15 | **hit** | 2008-09-19 | -4 | QUIET |
| EURO_DEBT_2011 | 2011-08-05 | **hit** | 2011-07-29 | 7 | ALARM |
| OIL_DECLINE_2014 | 2014-06-01 | miss | - | - | QUIET |
| HY_ENERGY_2015 | 2015-12-11 | **hit** | 2015-12-11 | 0 | ALARM |
| COVID_2020 | 2020-02-01 | miss | - | - | QUIET |
| UKRAINE_2022 | 2022-02-24 | **hit** | 2022-02-11 | 13 | WATCH |
| SVB_2023 | 2023-03-10 | **hit** | 2023-03-10 | 0 | ALARM |

- Catches: **6/8**
  - early (>=1 day): **3**
  - synchronous/late: **3**
- False alarms: **11** over 26.06 years
  (**0.422/year**)
- Verdict: **PASS**

## ALARM episodes

| Start | End | Weeks | Peak breadth | Stressed layers |
|---|---|---|---|---|
| 2001-03-16 | 2001-03-23 | 2 | 4 | S_01, S_03, S_05, S_08 |
| 2001-09-21 | 2001-09-21 | 1 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2007-07-27 | 2007-08-03 | 2 | 4 | S_01, S_03, S_05, S_06 |
| 2007-11-09 | 2007-11-16 | 2 | 4 | S_02, S_03, S_05, S_06 |
| 2008-09-19 | 2008-11-21 | 8 | 6 | S_01, S_02, S_04, S_05, S_06, S_08 |
| 2010-05-07 | 2010-05-28 | 4 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2010-08-13 | 2010-08-20 | 2 | 4 | S_01, S_03, S_04, S_05 |
| 2011-07-29 | 2011-09-30 | 7 | 5 | S_01, S_02, S_03, S_04, S_06 |
| 2012-05-18 | 2012-06-08 | 4 | 4 | S_01, S_03, S_04, S_06 |
| 2015-08-21 | 2015-08-28 | 2 | 6 | S_01, S_02, S_03, S_05, S_06, S_08 |
| 2015-12-11 | 2016-01-15 | 4 | 5 | S_01, S_02, S_03, S_06, S_08 |
| 2018-11-23 | 2018-11-30 | 2 | 4 | S_01, S_03, S_06, S_08 |
| 2020-02-28 | 2020-04-03 | 6 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2021-11-26 | 2021-12-03 | 2 | 4 | S_03, S_05, S_06, S_08 |
| 2022-02-11 | 2022-03-11 | 3 | 5 | S_02, S_04, S_05, S_06, S_08 |
| 2022-05-20 | 2022-06-10 | 3 | 4 | S_04, S_05, S_06, S_07 |
| 2023-03-10 | 2023-03-24 | 3 | 5 | S_01, S_03, S_05, S_06, S_07 |
| 2025-04-04 | 2025-04-11 | 2 | 5 | S_01, S_03, S_05, S_06, S_08 |

## Live state

**QUIET** as of 2026-09-25, breadth **1/8**
(threshold 4); stressed layers:
S_05.

Last eight weekly breadth readings: [2, 0, 1, 0, 1, 1, 0, 1].
