# Leave-one-state-out: post-event averages when each treated state is dropped entirely

Unit design, 70 events, clean controls, population weights; the paper's estimator (differences of weighted means by relative year, year -1 the base, events weighted by treated teen population). Dropping a state removes its treated units and its control units. Full: the main estimate with its block-bootstrap s.e. Min/Max: the smallest and largest of the 31 leave-one-out estimates, with the state dropped. Shift: (leave-one-out minus full) / full s.e.

| Ages | Outcome | Full (s.e.) | Min [state] | Max [state] | Largest shift (s.e. units) [state] | Events range |
|---|---|---|---|---|---|---|
| Ages 16-17 | Enrolled | -0.0016 (0.0043) | -0.0036 [OH] | 0.0003 [FL] | -0.46 [OH] | 61-69 |
| Ages 16-17 | Employed | -0.0017 (0.0053) | -0.0055 [FL] | -0.0003 [WA] | -0.72 [FL] | 61-69 |
| Ages 16-17 | Neither | 0.0002 (0.0038) | -0.0009 [AZ] | 0.0021 [IL] | +0.50 [IL] | 61-69 |
| Ages 18-19 | Enrolled | 0.0003 (0.0096) | -0.0050 [FL] | 0.0035 [VA] | -0.55 [FL] | 61-69 |
| Ages 18-19 | Employed | 0.0116 (0.0073) | 0.0060 [CA] | 0.0145 [NY] | -0.77 [CA] | 61-69 |
| Ages 18-19 | Neither | -0.0048 (0.0054) | -0.0071 [VA] | -0.0007 [CA] | +0.77 [CA] | 61-69 |

## Weight of each treated state in the main estimate (ages 16-17, enrolled run; shares of the event weights)

| State | Events | Weight share |
|---|---|---|
| CA | 9 | 0.186 |
| NY | 9 | 0.089 |
| NJ | 2 | 0.084 |
| FL | 1 | 0.080 |
| IL | 2 | 0.060 |
| OH | 1 | 0.053 |
| MI | 1 | 0.043 |
| WA | 4 | 0.039 |
| VA | 1 | 0.035 |
| MA | 1 | 0.034 |
| AZ | 1 | 0.033 |
| MO | 1 | 0.030 |

## Estimates dropping the three largest states

| Ages | Outcome | Full | drop CA | drop NY | drop NJ |
|---|---|---|---|---|---|
| Ages 16-17 | Enrolled | -0.0016 | -0.0012 | -0.0020 | -0.0031 |
| Ages 16-17 | Employed | -0.0017 | -0.0016 | -0.0006 | -0.0018 |
| Ages 16-17 | Neither | 0.0002 | 0.0006 | -0.0001 | 0.0017 |
| Ages 18-19 | Enrolled | 0.0003 | -0.0026 | -0.0026 | -0.0004 |
| Ages 18-19 | Employed | 0.0116 | 0.0060 | 0.0145 | 0.0132 |
| Ages 18-19 | Neither | -0.0048 | -0.0007 | -0.0062 | -0.0059 |
