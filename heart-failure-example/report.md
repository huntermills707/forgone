# Does heart failure drug B help patients live longer than drug A?

**These data don't show that it does, and can't rule it out.** Over the first three years after leaving hospital, patients starting B lived an estimated 1.1 months longer on average than similar patients starting A, with a 95% interval from 1.5 months shorter to 3.7 months longer. The interval holds both no difference and a difference worth having (I took 1.5 months as the smallest that matters). It makes a gain of 4 months or more unlikely, provided the two groups are comparable once adjusted, which can't be verified.

This is a comparison of patients whose doctors chose the drug, not a trial. Read every difference as "associated with".

![](figures/survival.png)

*Share alive, adjusted for age, sex, ejection fraction, kidney disease and discharge date.*

## Q1: planned result

| Within 36 months of discharge | A | B | B − A (95% interval) |
|---|---|---|---|
| Months lived, on average (M1) | 24.6 | 25.7 | **+1.1 (-1.5 to +3.7)** |
| Risk of death | 54% | 58% | +4 points (-8 to +17) |

73 of 155 patients on A and 101 of 195 on B died, at any time in the records. 30 and 43 were followed beyond 36 months.

**The early and late picture may differ.** B's curve is higher for about two years, then the two meet. The death rate on B relative to A was 0.70 (0.43 to 1.15) in the first year and 1.22 (0.81 to 1.84) after it (below 1 favors B). Neither is clear of 1, so this is a hint, not a finding. It does mean:
- The single hazard ratio, 0.99 (0.71 to 1.39) (M2), hides the pattern. It **failed its check** and shouldn't be quoted as "no effect".
- The later ratio compares survivors, who may no longer be alike, so it isn't proof that B becomes harmful.
- The small gain in months comes from the first two years. These data don't support assuming that it grows later.

## Can the model be believed?
Details and figures: `validation.md`.

| Check | Verdict |
|---|---|
| C1 Covariates' effects steady over time | Holds |
| C2 Straight-line effects of age, ejection fraction, date | Holds. Slight bend with age |
| C3 Comparable patients on both drugs | Holds |
| C4 No single patient drives the answer | Holds |
| C5 Filled-in ejection fractions look real | Holds |
| C6 Drug's effect steady over time (M2 only) | **Serious.** [Figure](figures/c6.png). M1 doesn't need it |
| C7 Weights balance the groups (S2) | Holds |
| No unrecorded differences between the groups | **Can't be checked, and doubtful** |
| Lost patients like the rest | Can't be checked. See S3 |

No amendments. The fallbacks B1 and B2 weren't triggered for the main result. B2 was used for two sensitivity results.

## Sensitivity (difference in months lived, B − A)

| Doubt | Result |
|---|---|
| S1 Leave out the 58 patients without ejection fraction | +0.1 (-2.7 to +3.0) |
| S1 Their true values were 10 points lower than filled in | +1.4 (-1.2 to +4.1) |
| S1 ...10 points higher | +0.7 (-1.8 to +3.3) |
| S2 Weighting instead of a survival model | +0.9 (-1.7 to +3.5) |
| S3 Everyone lost to follow-up died that day | +1.4 (-1.2 to +4.1) |
| S3 Everyone lost lived to the end of the records | +0.8 (-1.8 to +3.3)* |
| S3 Only those lost on B died | -1.6 (-4.2 to +1.0) |
| S3 Only those lost on A died | +4.0 (+1.3 to +6.5)* |
| S5 First 24 months only | +1.1 (-0.5 to +2.6) |

*\*The survival model failed check C1 for kidney disease here, so these use the planned fallback, weighting. The failed model gave +0.9 (-1.6 to +3.4) and +3.9 (+1.3 to +6.3).*

Ordinary variations all say the same: a small difference, unclear direction. The last two S3 rows are deliberate, implausible extremes, but they show that **what happened to the 46 lost patients could decide the direction.** Finding out would help more than any further modeling.

**S4, unrecorded causes.** The main interval already includes no difference, so there is nothing to explain away (E-value for the interval: 1; for the 36-month risk ratio of 1.08 (0.87 to 1.35): 1.37). The worry is a hidden effect in either direction. The strongest recorded cause, kidney disease, was 1.30 times as common on B and tied to 1.47 times the risk of death, enough to shift a risk ratio by at most 1.08. Unrecorded severity could easily do as much. Patients on B had weaker hearts and more kidney disease, so if B also went to patients who were sicker in unrecorded ways, it is better than it looks here. They were also younger, so the opposite is possible.

## Exploratory, not planned
Letting the effect of age curve (prompted by C2): +0.9 (-1.6 to +3.5) months. This refit wasn't validated separately.

## Limits
- Doctors chose the drug. Symptoms, blood pressure, blood tests, other drugs and income aren't recorded.
- Not documented: how patients were selected, how deaths were found, whether anyone had taken the drug before, and whether they kept taking it. This compares *starting* B with *starting* A.
- Clinic visits were left out on purpose: they happen after the drug starts, and people who live longer have more of them.
- Three years at most. Nothing here says who benefits most: there are too few deaths to split.
- Not examined, but considered: effects by ejection fraction or kidney disease, clinic visits as an outcome, and staying on the drug.

## To run it again
`python fake.py`, then `fit.py`, `check.py`, `finish.py`, `write.py`. The plan (`plan.md`) was committed before the outcome was compared between drugs. All numbers come from `results.csv` and `check_numbers.csv`. Versions: `requirements.lock`.
