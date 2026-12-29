# Example: a study built from raw records

Open `_site/index.html`, then *Who is in the study* and *Report*.

Three simulated files (patients, prescriptions, diagnoses) become a study of people starting drug A or drug B. True hazard ratio: 1.35, with an unrecorded cause (frailty) that also pushes the estimate up.

| Analysis | Hazard ratio (95% interval) |
|---|---|
| As designed and adjusted | 1.23 (1.00 to 1.51) |
| Same people, no adjustment | 1.49 (1.22 to 1.83) |
| Shortcut, not in the project: anyone who ever got A, counted from the start of their records, no adjustment | 1.66 (1.56 to 1.78) |

The study is honest about being too small: the interval contains the truth, but doesn't settle the question.

The shortcut has a narrow interval that misses the truth.
