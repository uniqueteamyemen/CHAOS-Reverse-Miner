# R1 - Structural Stress Features

Pre-registered weights: M=0.40, AR=0.35, CUSUM=0.25 (never re-fit).
Frequency split: M/AR on the six daily columns (5-day returns); CUSUM on all eight.
Recovery guard: M/AR halved when equity > +1z and fear/credit falling.
State thresholds calibrated on pre-2005 SSI only: tension=0.81, break=1.21 (z-units).

Cold benchmark at 2026-09-25: SSI **1.2**, state **TENSION**.
SSI last 60 days: mean 1.4, max 2.2.

Anchors caught (state != NORMAL within ±20d): **5/9**.
False alarms: 389 over 26.07 years (14.921/year).

| Anchor | State at/around date |
|---|---|
| LTCM_1998 | - |
| DOTCOM_2000 | - |
| NBER_2007 | BREAK |
| GFC_2008 | BREAK |
| EURO_DEBT_2011 | TENSION |
| HY_ENERGY_2015 | NORMAL |
| NBER_2020 | NORMAL |
| UKRAINE_2022 | TENSION |
| SVB_2023 | TENSION |
