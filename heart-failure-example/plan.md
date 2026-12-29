# Plan: does heart failure drug B help patients live longer than drug A?

Language and packages: Python (pandas, numpy, scipy, statsmodels, lifelines, matplotlib). Versions in `requirements.lock`.
Already known about these data: nothing about survival by drug or by any predictor. Before this plan was committed I looked at the predictors, missing values, drug against predictors, and the pooled death and censoring dates.
The person asked for this to be done without questions, so every choice here is mine. They are listed in the report.

## Question
### Q1: Among patients leaving hospital after a heart failure admission, does starting B rather than A lengthen life?
- Kind: cause. Observational data, so the answer is only as causal as the argument below.
- Estimand: difference (B − A) in mean months lived during the first 36 months after discharge (restricted mean survival time, RMST), starting B against starting A whatever happened later, averaged over all 350 patients.
- Why this summary: it says "how much longer", and does not need the drug's effect to be constant over time.
- Smallest effect that matters: 1.5 months of 36 (my judgement; no clinical source was given).
- Role: confirmatory. One estimate with an interval and no p-value, so no multiplicity correction.
- Precision: with 174 deaths I expect an interval of about ±2.5 to 3 months. **A result near zero will be inconclusive**, not evidence of no effect.
- Rivals: (a) B went to different patients: younger, but with weaker hearts and more kidney disease; (b) unrecorded severity or wealth steered the choice; (c) more patients of one drug were lost to follow-up; (d) survival changed over calendar time while the drug mix changed.

Parked: effect by ejection fraction or kidney disease (too few deaths to compare subgroups); does B change the number of clinic visits (another question); effect of staying on the drug (stopping and switching aren't recorded).

## Data
### D1: `data/heart_failure.csv`
350 rows, one per patient, 155 on A and 195 on B. Time zero is the discharge date, when the drug was started. No exclusions.

| | Ideal trial | These data |
|---|---|---|
| Eligible | Adults leaving hospital after heart failure | Same, as recorded. How patients were selected isn't documented |
| Compared | Start B, or start A | `drug`. Whether some took it before admission isn't documented |
| Assigned | Lottery | Doctor's choice. Age, sex, ejection fraction, kidney disease and date are recorded; symptoms, blood pressure, blood tests, other drugs and income aren't |
| Start | Discharge | Discharge, for everyone: no immortal time |
| Follow-up | Death or 36 months | Death, loss (46 people), or end of records on 2023-06-30 (130 people, after 18 to 54 months) |
| Outcome | Death, any cause | `status` on `last_date`. How deaths were found isn't documented |
| Contrast | As assigned | As started |

- `kidney_disease`, `ejection_fraction`: from the admission, so before the drug. `kidney_disease` definition isn't documented.
- `clinic_visits`: counted **between discharge and last_date**. It comes after the drug, and people who live longer have more. **Not adjusted for, in any analysis.**
- Missing: ejection fraction in 58 (17%; 13% on A, 19% on B). It was due to be measured before the drug and the outcome, so death can't cause it, but an unrecorded reason (too ill to scan) could. Too many rows to drop, and the drop is uneven: multiple imputation in M1, complete cases in S1.

Causes (star: not recorded):
```
age, sex, EF, kidney, date, severity*, wealth* -> drug
age, sex, EF, kidney, date, severity*, wealth* -> death
drug -> death
drug -> clinic_visits;  time alive -> clinic_visits
```
Closing the recorded paths needs age, sex, EF, kidney disease and discharge date. Severity and wealth stay open: S4.

## Model
### M1: primary, for Q1
- Steps: (1) impute EF by a linear regression on age, sex, kidney disease, date, drug, death indicator and cumulative hazard, drawing the parameters each time; 40 datasets. (2) Cox model, **stratified on drug**, with age, sex, EF, kidney disease and discharge date, all linear, Breslow ties. (3) Predict each patient's survival under B and under A, average over all 350, take the area to 36 months (1095.75 days), subtract. (4) Average over datasets.
- Interval: percentile bootstrap of patients, 2000 samples, seed 20230630, repeating every step with 5 imputations per sample.
- Also from the same fits: risk of death by 36 months for each drug, their difference and ratio.
- Why: stratifying on drug lets each drug have its own survival shape. Rejected as primary: ordinary Cox (assumes a constant hazard ratio, and a hazard ratio isn't "longer": kept as M2); weighting (heavier use of few people: kept as S2); complete cases (loses 17%: S1); competing risks (nothing prevents death).
- 174 deaths for 5 coefficients.

### M2: secondary description of Q1
- Same, but with drug as a covariate, giving the adjusted hazard ratio B/A. Same imputations and bootstrap. Supports Q1; not a separate test.

## Checks
"Range" is highest − lowest value of a lowess smoother (frac 2/3) over the middle 90% of x. Imputation-dependent numbers are averaged over the datasets; plots show the first one.

### C1: covariates have proportional hazards, for M1
- Plot: `schoenfeld`, one per covariate, from M1. Numbers: change in beta (binary, or per SD); range in SDs of the points against noise (about 0.55 at 174 events).
- Fails if: beyond noise and change over 1. Then: B2.
### C2: age, EF and date act linearly, for M1
- Plot: `martingale`, residuals of M1 against each. EF: only the people with it measured, since imputed values are linear by construction. Numbers: departure in SDs (noise about 0.42 at n = 350, 0.45 at 292); likelihood ratio, spline against line.
- Fails if: departure over 0.8. Then: B1.
### C3: comparable patients exist on both drugs, for M1, M2, S2
- Plot: `overlap`, mirrored histogram. Numbers: share outside the other group's range, largest weight, effective sample size.
- Fails if: over 25% outside. Then: amend, restricting to the shared range.
### C4: nobody drives the answer, for M1
- Plot: `dfbetas`, as change in the RMST difference in standard errors when each person is dropped.
- Fails if: over 1. Then: check the record, report with and without.
### C5: imputed EF is believable, for M1
- Plot: observed and imputed distributions. Numbers: mean, SD, share outside 10–80.
- Fails if: over 2% outside 10–80, or imputed SD outside 0.67–1.5 times the observed. Then: impute by predictive mean matching.
### C6: the drug's hazard ratio is constant, for M2 only
- Plot: `schoenfeld` and `loglog` for drug. Numbers: change in beta, range in SDs, gap change (noise about 0.8 at 174 events), hazard ratio before and after 12 months.
- Fails if: beyond noise and change in beta over 1, or gap change over 0.85. Then: call M2 an average and lead with the by-period ratios. M1 is unaffected.
### C7: weights balance the groups, for S2
- Plot: `balance`. Numbers: largest weighted SMD. Fails if: over 0.25. Then: don't report S2 as support.

Argued, because no plot can show them:
- No unmeasured confounding: **doubtful.** Doctors see much that isn't here. S4.
- Censoring uninformative: ending on 2023-06-30 is, given discharge date (in the model). The 46 lost are doubtful: S3.
- Independence: one row per patient. Doctors and hospitals aren't recorded, so clustering can't be handled.

## Fallbacks
### B1: if C2 fails
Natural cubic spline, 3 df, for the covariate that failed. Same estimand.
### B2: if C1 fails
S2 (weighted Kaplan-Meier, which has no hazard assumption) becomes the primary estimate. Same estimand.

## Sensitivity
Each repeats M1 with one change, 1000 bootstrap samples.
- **S1: missing EF.** Complete cases; and imputed values shifted by −10 and by +10 points.
- **S2: outcome model wrong.** Inverse probability weights (logistic, same covariates, for the average effect in everyone, uncapped), weighted Kaplan-Meier, same RMST difference.
- **S3: people lost.** Four extremes: every lost B patient died on the day lost and every lost A patient lived to the end of records; the reverse; all died; all lived.
- **S4: unrecorded cause.** E-value for the 36-month risk ratio and for its nearer limit, beside the same two links for the recorded confounders (age ≥ 68, EF ≤ 41, kidney disease, male).
- **S5: horizon.** 24 months instead of 36.

## Review
Tried to break it:
- *Timing:* `clinic_visits` is the tempting covariate and is after the drug. Excluded.
- *Fragility:* first draft had the hazard ratio as primary. If it changed over time the answer would have needed a new question, so RMST became primary.
- *Selection:* 46 people lost early could hide deaths in one group. Added S3.
- *Rivals:* calendar trend: discharge date added to the model. It also makes the end-of-records censoring ignorable.
- *Checks:* EF linearity on imputed values couldn't fail; restricted to measured ones.
- *Precision:* the interval probably exceeds the smallest effect that matters. Stated above.
- *Circularity:* nothing is selected using the outcome.

## Tasks
- [x] First look at the data (D1)
- [x] Try the code on fake data with a known effect, and with none; fallbacks; coverage (M1, B1, B2)
- [x] Fit (M1, M2)
- [x] Validate (C1–C7)
- [x] Sensitivity (S1–S5)
- [x] Report (Q1)

## Amendments
None yet.
