"""Writes validation.md and report.md from the templates below, with numbers from results.csv and check_numbers.csv."""
import pandas as pd
r = pd.read_csv("results.csv"); n = pd.read_csv("check_numbers.csv").set_index(["check", "number"]).value; o = pd.read_csv("check_numbers_s.csv")
def g(i, q="rmst_diff"): return r[(r["item"] == i) & (r.quantity == q)].iloc[0]
def E(i, q="rmst_diff", f="{:.1f}"): return f.format(g(i, q).estimate)
def I(i, q="rmst_diff", f="{:+.1f}"): x = g(i, q); return f"{f} ({f} to {f})".format(x.estimate, x.low, x.high)
def H(q): return I("M2", q, "{:.2f}")
def c(k, s, f="{:.2f}"): return f.format(n[k, s])
def P(q, s="M1"): x = g(s, q); return "{:.0f}% ({:.0f}% to {:.0f}%)".format(*(100 * z for z in (x.estimate, x.low, x.high)))
m1 = g("M1"); fc, chk = g("M1").commit, g("M2", "hr_after_12m").commit
bad = o["item"].isin(["S3-lostA-die", "S3-all-live"]) & (o.check == "PH kidney")
kd = o[bad].set_index("item"); rest = o[~bad]

open("validation.md", "w").write(f"""# Validation

Fits from commit {fc}, checks run at {chk} (`check.py`, `finish.py`; `model.py` is the same in both). Imputation-dependent numbers are averages over 40 datasets. Every figure was opened and read. All checks were done as planned except where noted.

### C1 (M1): covariates have proportional hazards. Holds
![](figures/c1.png)
Plot: smoothers should be flat. Age, sex, EF and date wander gently around their averages. Kidney disease starts higher in the first 8 months, then levels off. Numbers: change in beta: age {c('C1','age: change in beta')}, male {c('C1','male: change in beta')}, EF {c('C1','ef: change in beta')}, kidney {c('C1','kidney: change in beta')}, date {c('C1','year: change in beta')} (limit 1). Largest range {c('C1','kidney: range in SDs')} SD (kidney), noise limit about 0.55. All within noise. Kidney disease is close to the size limit, so S2, which doesn't use this assumption, matters. Action: none.

### C2 (M1): age, EF and date act linearly. Holds, noted for age
![](figures/c2.png)
Plot: smoothers should be flat at 0. EF and date are. Age has a shallow S over the middle and tails that lift at the sparse ends. Numbers: departure {c('C2','age: range in SDs')} SD age, {c('C2','ef: range in SDs')} EF, {c('C2','year: range in SDs')} date (noise about 0.42, limit 0.8). Spline against line: age p = {c('C2','age: p of mean chi2')}, EF {c('C2','ef: p of mean chi2')}, date {c('C2','year: p of mean chi2')}. For age the test sees something and the plot says it is small, so B1 isn't triggered. Unplanned: a refit with an age spline is in the report, labeled exploratory.

### C3 (M1, M2, S2): comparable patients on both drugs. Holds
![](figures/c3.png)
Plot: both groups span the same range, about 0.3 to 0.85, with nothing near 0 or 1. Numbers: {100*n['C3','share of B outside A']:.1f}% of B and {100*n['C3','share of A outside B']:.1f}% of A outside the other's range (limit 25%). Largest weight {c('C3','largest weight','{:.1f}')}; effective sample {c('C3','effective n, A','{:.0f}')} of 155 on A, {c('C3','effective n, B','{:.0f}')} of 195 on B.

### C4 (M1): nobody drives the answer. Holds
![](figures/c4.png)
Plot: no spike stands out. Numbers: largest change {abs(n['C4','largest change, SEs']):.2f} SE (limit 1). Averaged over 10 imputations, not 40, for speed.

### C5 (M1): imputed EF is believable. Holds
![](figures/c5.png)
Plot: same shape as the measured values, slightly to the left. Numbers: mean {c('C5','mean imputed','{:.1f}')} against {c('C5','mean measured','{:.1f}')}, SD ratio {c('C5','SD ratio imputed/measured')}, {100*n['C5','share outside 10-80']:.2f}% outside 10 to 80.

### C6 (M2 only): the drug's hazard ratio is constant. **Serious**
![](figures/c6.png)
Plot: the smoother should be flat. It climbs steadily, from about −0.8 (favoring B) to +0.8 (favoring A), crossing no effect at about 13 months. The log-log curves start apart with B lower, close, and cross near the end. Numbers: change in beta {c('C6','change in beta')} (limit 1), range {c('C6','range in SDs')} SD (noise about 0.55): beyond both. Log-log gap change {c('C6','log-log gap change')} (noise about 0.8, limit 0.85): alone, within noise. These curves are cumulative and respond late, so the worst number decides.
Hazard ratio before 12 months {H('hr_before_12m')}, after {H('hr_after_12m')}. Each interval includes 1, so the change of direction is suggested, not established.
Action: as planned, M2 is called an average and the two periods lead. M1 doesn't use this assumption.

### C7 (S2): weights balance the groups. Holds
![](figures/c7.png)
Plot: all weighted points sit at 0. Numbers: largest weighted difference {max(abs(v) for (k, s), v in n.items() if k == 'C7' and 'weighted' in s):.3f} (limit 0.25).

### C1 and C2 for the S1 and S3 models. Hold, except C1 **serious** in two
![](figures/s_checks.png)
One imputed dataset each. For all but two, the largest departure is {rest.range_sd.max():.2f} SD and the largest change in beta {rest.change_in_beta.max():.2f}: within the limits. Kidney disease drifts downward over time in two S3 extremes: lost A patients died (change {kd.change_in_beta['S3-lostA-die']:.2f}, range {kd.range_sd['S3-lostA-die']:.2f} SD) and all lost patients lived ({kd.change_in_beta['S3-all-live']:.2f}, {kd.range_sd['S3-all-live']:.2f} SD). Both are over the limit of 1 and at or just past the noise limit (0.53 to 0.55).
Action: fallback B2 (weighted Kaplan-Meier), as planned. Afterwards: {I('S3-lostA-die')} became {I('S3-lostA-die-B2')}, and {I('S3-all-live')} became {I('S3-all-live-B2')}. The weights use the same predictors as S2, which only discharge information enters, so C7 covers them apart from small differences in imputed EF.
S5 uses the M1 fit, so M1's checks cover it.

### Code
Coefficients match `lifelines` to within {n['code','largest gap from lifelines coefficient']:.4f}. On 400 fake datasets like this one, 95% intervals held the truth 94% of the time, with and without an effect (`fake.txt`).

### Argued
- **No unmeasured confounding: can't tell, and doubtful.** Severity, blood pressure, other drugs and income aren't recorded. See S4.
- **Uninformative loss: can't tell.** {E('D1','lost_A','{:.0f}')} of 155 on A and {E('D1','lost_B','{:.0f}')} of 195 on B were lost, a similar share. See S3.
- **Independence:** one row per patient. Doctors and hospitals aren't recorded.
""")

open("report.md", "w").write(f"""# Does heart failure drug B help patients live longer than drug A?

**These data don't show that it does, and can't rule it out.** Over the first three years after leaving hospital, patients starting B lived an estimated {E('M1')} months longer on average than similar patients starting A, with a 95% interval from {-m1.low:.1f} months shorter to {m1.high:.1f} months longer. The interval holds both no difference and a difference worth having (I took 1.5 months as the smallest that matters). It makes a gain of 4 months or more unlikely, provided the two groups are comparable once adjusted, which can't be verified.

This is a comparison of patients whose doctors chose the drug, not a trial. Read every difference as "associated with".

![](figures/survival.png)

*Share alive, adjusted for age, sex, ejection fraction, kidney disease and discharge date.*

## Q1: planned result

| Within 36 months of discharge | A | B | B − A (95% interval) |
|---|---|---|---|
| Months lived, on average (M1) | {E('M1','rmst_a')} | {E('M1','rmst_b')} | **{I('M1')}** |
| Risk of death | {100*g('M1','risk_a').estimate:.0f}% | {100*g('M1','risk_b').estimate:.0f}% | {100*g('M1','risk_diff').estimate:+.0f} points ({100*g('M1','risk_diff').low:+.0f} to {100*g('M1','risk_diff').high:+.0f}) |

{E('D1','deaths_A','{:.0f}')} of 155 patients on A and {E('D1','deaths_B','{:.0f}')} of 195 on B died, at any time in the records. {E('D1','at_risk_36m_A','{:.0f}')} and {E('D1','at_risk_36m_B','{:.0f}')} were followed beyond 36 months.

**The early and late picture may differ.** B's curve is higher for about two years, then the two meet. The death rate on B relative to A was {H('hr_before_12m')} in the first year and {H('hr_after_12m')} after it (below 1 favors B). Neither is clear of 1, so this is a hint, not a finding. It does mean:
- The single hazard ratio, {H('hr')} (M2), hides the pattern. It **failed its check** and shouldn't be quoted as "no effect".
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
| S1 Leave out the 58 patients without ejection fraction | {I('S1-complete')} |
| S1 Their true values were 10 points lower than filled in | {I('S1-minus10')} |
| S1 ...10 points higher | {I('S1-plus10')} |
| S2 Weighting instead of a survival model | {I('S2')} |
| S3 Everyone lost to follow-up died that day | {I('S3-all-die')} |
| S3 Everyone lost lived to the end of the records | {I('S3-all-live-B2')}* |
| S3 Only those lost on B died | {I('S3-lostB-die')} |
| S3 Only those lost on A died | {I('S3-lostA-die-B2')}* |
| S5 First 24 months only | {I('S5-24m')} |

*\\*The survival model failed check C1 for kidney disease here, so these use the planned fallback, weighting. The failed model gave {I('S3-all-live')} and {I('S3-lostA-die')}.*

Ordinary variations all say the same: a small difference, unclear direction. The last two S3 rows are deliberate, implausible extremes, but they show that **what happened to the 46 lost patients could decide the direction.** Finding out would help more than any further modeling.

**S4, unrecorded causes.** The main interval already includes no difference, so there is nothing to explain away (E-value for the interval: {E('S4','evalue_limit','{:.0f}')}; for the 36-month risk ratio of {I('M1','rr','{:.2f}')}: {E('S4','evalue','{:.2f}')}). The worry is a hidden effect in either direction. The strongest recorded cause, kidney disease, was {E('S4','kidney disease: link to drug','{:.2f}')} times as common on B and tied to {E('S4','kidney disease: link to death','{:.2f}')} times the risk of death, enough to shift a risk ratio by at most {E('S4','kidney disease: most it could shift','{:.2f}')}. Unrecorded severity could easily do as much. Patients on B had weaker hearts and more kidney disease, so if B also went to patients who were sicker in unrecorded ways, it is better than it looks here. They were also younger, so the opposite is possible.

## Exploratory, not planned
Letting the effect of age curve (prompted by C2): {I('X1-age-spline')} months. This refit wasn't validated separately.

## Limits
- Doctors chose the drug. Symptoms, blood pressure, blood tests, other drugs and income aren't recorded.
- Not documented: how patients were selected, how deaths were found, whether anyone had taken the drug before, and whether they kept taking it. This compares *starting* B with *starting* A.
- Clinic visits were left out on purpose: they happen after the drug starts, and people who live longer have more of them.
- Three years at most. Nothing here says who benefits most: there are too few deaths to split.
- Not examined, but considered: effects by ejection fraction or kidney disease, clinic visits as an outcome, and staying on the drug.

## To run it again
`python fake.py`, then `fit.py`, `check.py`, `finish.py`, `write.py`. The plan (`plan.md`) was committed before the outcome was compared between drugs. All numbers come from `results.csv` and `check_numbers.csv`. Versions: `requirements.lock`.
""")
