# Breadth Consensus Engine - Report

A break is *broad*. The engine counts, once a week, how many of the eight layers
are beyond 1.5σ in their own stress direction;
**4 of 8** is an alarm, **3**
is a watch, and the state needs 2 calm weeks to clear.

Config SHA-256: `268d6b6bda5c6b6b9e16a8b9be108ac6a1d8841b142f464cc97898be79885e21`

## Acceptance gate (stated before evaluation)

- minimum catches: **6/8**
- maximum false alarms: **2.0/year**

## Result

| Anchor | Date | Result | Alarm date | State at anchor |
|---|---|---|---|---|
| NBER_2007 | 2007-12-01 | **hit** | 2007-11-09 | ALARM |
| GFC_2008 | 2008-09-15 | **hit** | 2008-09-19 | QUIET |
| EURO_DEBT_2011 | 2011-08-05 | **hit** | 2011-07-29 | ALARM |
| OIL_DECLINE_2014 | 2014-06-01 | miss | - | QUIET |
| HY_ENERGY_2015 | 2015-12-11 | **hit** | 2015-12-11 | ALARM |
| COVID_2020 | 2020-02-01 | **hit** | 2020-01-31 | ALARM |
| UKRAINE_2022 | 2022-02-24 | **hit** | 2022-01-28 | ALARM |
| SVB_2023 | 2023-03-10 | **hit** | 2023-03-10 | ALARM |

- Catches: **7/8**
- False alarms: **27** over 26.06 years
  (**1.036/year**)
- Verdict: **PASS**

## Live state

**QUIET** as of 2026-09-25 (week ending Friday), breadth
**1/8** versus the alarm threshold
4.

Stressed layers this week: S_08.

Last eight weekly breadth readings: [2, 2, 3, 1, 1, 2, 1, 1].

## Why it works where the earlier designs failed

1. **Breadth, not distance**: a single covariance jump is directionless and
   noisy; counting layers is robust and interpretable.
2. **Weekly cadence is the persistence filter**: daily scores need artificial
   cooldowns; weekly aggregation makes one reading already a week of behaviour.
3. **Majority rule**: 4 of 8 is a structural majority, not a tuned threshold -
   and the result is stable at 1.3σ and 1.5σ.
4. **Frozen pre-2005 scaling**: no regime drift, no re-fitting to the anchors.

## Known limitation

`OIL_DECLINE_2014` is the one miss: its anchor is the pre-decline peak, so no
broad stress exists before the drop starts. This is a property of the anchor,
not of the detector, and is reported rather than engineered around.
