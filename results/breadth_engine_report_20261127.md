# Breadth Consensus Engine - Report

A break is *broad*: count, once a week, how many of the eight layers are beyond
1.5σ in their own stress direction. **4
of 8** is an ALARM, **3** is WATCH, and the state
needs 2 calm weeks to clear.

Config SHA-256: `268d6b6bda5c6b6b9e16a8b9be108ac6a1d8841b142f464cc97898be79885e21`
As of: `2026-11-27` (forward-shadow: True)

## Acceptance gate (stated before evaluation)

- minimum catches: **6/8**
- maximum false alarms: **2.0/year**

## Result

| Anchor | Date | Result | Alarm date | Lead Days | State at anchor |
|---|---|---|---|---|---|
| NBER_2007 | 2007-12-01 | **hit** | 2007-11-09 | 22 | ALARM |
| GFC_2008 | 2008-09-15 | **hit** | 2008-09-19 | -4 | QUIET |
| EURO_DEBT_2011 | 2011-08-05 | **hit** | 2011-07-29 | 7 | ALARM |
| OIL_DECLINE_2014 | 2014-06-01 | miss | - | - | QUIET |
| HY_ENERGY_2015 | 2015-12-11 | **hit** | 2015-12-11 | 0 | ALARM |
| COVID_2020 | 2020-02-01 | **hit** | 2020-01-31 | 1 | ALARM |
| UKRAINE_2022 | 2022-02-24 | **hit** | 2022-01-28 | 27 | ALARM |
| SVB_2023 | 2023-03-10 | **hit** | 2023-03-10 | 0 | ALARM |

- Catches: **7/8**
  - **early** (lead >= 1 day): **4**
  - **synchronous/late** (lead <= 0): **3**
- False alarms: **23** over 26.24 years
  (**0.877/year**)
- Verdict: **PASS**

## ALARM episodes (peak breadth, duration, layers)

| Start | End | Weeks | Peak breadth | Stressed layers |
|---|---|---|---|---|
| 2001-03-16 | 2001-03-23 | 2 | 4 | S_01, S_03, S_05, S_08 |
| 2001-09-21 | 2001-09-21 | 1 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2007-07-27 | 2007-08-03 | 2 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2007-10-19 | 2007-11-30 | 6 | 5 | S_01, S_02, S_03, S_05, S_06 |
| 2008-02-08 | 2008-02-15 | 2 | 4 | S_01, S_03, S_05, S_06 |
| 2008-09-19 | 2008-12-05 | 10 | 7 | S_01, S_02, S_03, S_04, S_05, S_06, S_08 |
| 2009-02-13 | 2009-03-27 | 3 | 4 | S_01, S_02, S_04, S_05 |
| 2010-01-22 | 2010-01-29 | 2 | 4 | S_01, S_03, S_07, S_08 |
| 2010-05-07 | 2010-06-04 | 5 | 6 | S_01, S_02, S_03, S_05, S_06, S_08 |
| 2010-08-13 | 2010-08-20 | 2 | 6 | S_01, S_02, S_03, S_04, S_05, S_08 |
| 2011-07-29 | 2011-09-30 | 8 | 6 | S_01, S_02, S_03, S_04, S_06, S_08 |
| 2012-05-18 | 2012-06-08 | 4 | 5 | S_01, S_03, S_04, S_06, S_08 |
| 2014-12-12 | 2014-12-19 | 2 | 4 | S_01, S_02, S_03, S_08 |
| 2015-08-21 | 2015-08-28 | 2 | 6 | S_01, S_02, S_03, S_05, S_06, S_08 |
| 2015-12-11 | 2016-01-08 | 3 | 5 | S_01, S_02, S_03, S_06, S_08 |
| 2016-11-04 | 2016-11-11 | 2 | 4 | S_01, S_02, S_03, S_08 |
| 2018-03-23 | 2018-03-30 | 2 | 4 | S_01, S_02, S_03, S_08 |
| 2018-10-12 | 2018-12-28 | 7 | 5 | S_01, S_02, S_03, S_06, S_08 |
| 2020-01-31 | 2020-06-19 | 13 | 6 | S_01, S_03, S_05, S_06, S_07, S_08 |
| 2021-11-26 | 2021-12-03 | 2 | 4 | S_01, S_03, S_06, S_08 |
| 2022-01-21 | 2022-06-10 | 13 | 7 | S_01, S_02, S_03, S_04, S_05, S_06, S_08 |
| 2022-09-30 | 2022-09-30 | 1 | 5 | S_01, S_02, S_05, S_06, S_08 |
| 2023-03-10 | 2023-03-24 | 3 | 6 | S_01, S_02, S_03, S_05, S_06, S_08 |
| 2023-08-04 | 2023-08-11 | 2 | 4 | S_01, S_02, S_03, S_08 |
| 2024-08-02 | 2024-08-09 | 2 | 5 | S_01, S_02, S_03, S_05, S_08 |
| 2025-04-04 | 2025-04-11 | 2 | 5 | S_01, S_03, S_05, S_06, S_08 |
| 2026-03-06 | 2026-03-06 | 1 | 4 | S_01, S_03, S_06, S_08 |
| 2026-11-06 | 2026-11-27 | 4 | 4 | S_01, S_02, S_03, S_08 |

## False-alarm episodes

| Start | End | Weeks | Peak breadth |
|---|---|---|---|
| 2001-03-16 | 2001-03-23 | 2 | 4 |
| 2001-09-21 | 2001-09-21 | 1 | 5 |
| 2007-07-27 | 2007-08-03 | 2 | 5 |
| 2007-10-19 | 2007-11-30 | 6 | 5 |
| 2008-02-08 | 2008-02-15 | 2 | 4 |
| 2009-02-13 | 2009-03-27 | 3 | 4 |
| 2010-01-22 | 2010-01-29 | 2 | 4 |
| 2010-05-07 | 2010-06-04 | 5 | 6 |
| 2010-08-13 | 2010-08-20 | 2 | 6 |
| 2012-05-18 | 2012-06-08 | 4 | 5 |
| 2014-12-12 | 2014-12-19 | 2 | 4 |
| 2015-08-21 | 2015-08-28 | 2 | 6 |
| 2016-11-04 | 2016-11-11 | 2 | 4 |
| 2018-03-23 | 2018-03-30 | 2 | 4 |
| 2018-10-12 | 2018-12-28 | 7 | 5 |
| 2021-11-26 | 2021-12-03 | 2 | 4 |
| 2022-01-21 | 2022-06-10 | 13 | 7 |
| 2022-09-30 | 2022-09-30 | 1 | 5 |
| 2023-08-04 | 2023-08-11 | 2 | 4 |
| 2024-08-02 | 2024-08-09 | 2 | 5 |
| 2025-04-04 | 2025-04-11 | 2 | 5 |
| 2026-03-06 | 2026-03-06 | 1 | 4 |
| 2026-11-06 | 2026-11-27 | 4 | 4 |

## Live state

**ALARM** as of 2026-11-27 (week ending Friday), breadth
**2/8** versus the alarm threshold
4.

Stressed layers this week: S_02, S_08.

Last eight weekly breadth readings: [2, 3, 1, 1, 4, 1, 4, 2].

## Frequency guard

Columns adapted to a 4-week change: none (all columns update weekly).

## Known limitation

`OIL_DECLINE_2014` is the one miss: its anchor is the pre-decline peak, so no
broad stress exists before the drop starts. This is a property of the anchor,
not of the detector, and is reported rather than engineered around.
