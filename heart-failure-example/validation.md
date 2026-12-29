# Validation

Fits from commit 36a47dd, checks run at 7dc5ca9 (`check.py`, `finish.py`; `model.py` is the same in both). Imputation-dependent numbers are averages over 40 datasets. Every figure was opened and read. All checks were done as planned except where noted.

### C1 (M1): covariates have proportional hazards. Holds
![](figures/c1.png)
Plot: smoothers should be flat. Age, sex, EF and date wander gently around their averages. Kidney disease starts higher in the first 8 months, then levels off. Numbers: change in beta: age 0.29, male 0.43, EF 0.37, kidney 0.94, date 0.40 (limit 1). Largest range 0.42 SD (kidney), noise limit about 0.55. All within noise. Kidney disease is close to the size limit, so S2, which doesn't use this assumption, matters. Action: none.

### C2 (M1): age, EF and date act linearly. Holds, noted for age
![](figures/c2.png)
Plot: smoothers should be flat at 0. EF and date are. Age has a shallow S over the middle and tails that lift at the sparse ends. Numbers: departure 0.27 SD age, 0.26 EF, 0.06 date (noise about 0.42, limit 0.8). Spline against line: age p = 0.03, EF 0.65, date 0.84. For age the test sees something and the plot says it is small, so B1 isn't triggered. Unplanned: a refit with an age spline is in the report, labeled exploratory.

### C3 (M1, M2, S2): comparable patients on both drugs. Holds
![](figures/c3.png)
Plot: both groups span the same range, about 0.3 to 0.85, with nothing near 0 or 1. Numbers: 1.0% of B and 0.8% of A outside the other's range (limit 25%). Largest weight 6.1; effective sample 143 of 155 on A, 187 of 195 on B.

### C4 (M1): nobody drives the answer. Holds
![](figures/c4.png)
Plot: no spike stands out. Numbers: largest change 0.19 SE (limit 1). Averaged over 10 imputations, not 40, for speed.

### C5 (M1): imputed EF is believable. Holds
![](figures/c5.png)
Plot: same shape as the measured values, slightly to the left. Numbers: mean 40.4 against 41.5, SD ratio 0.99, 0.00% outside 10 to 80.

### C6 (M2 only): the drug's hazard ratio is constant. **Serious**
![](figures/c6.png)
Plot: the smoother should be flat. It climbs steadily, from about −0.8 (favoring B) to +0.8 (favoring A), crossing no effect at about 13 months. The log-log curves start apart with B lower, close, and cross near the end. Numbers: change in beta 1.60 (limit 1), range 0.76 SD (noise about 0.55): beyond both. Log-log gap change 0.68 (noise about 0.8, limit 0.85): alone, within noise. These curves are cumulative and respond late, so the worst number decides.
Hazard ratio before 12 months 0.70 (0.43 to 1.15), after 1.22 (0.81 to 1.84). Each interval includes 1, so the change of direction is suggested, not established.
Action: as planned, M2 is called an average and the two periods lead. M1 doesn't use this assumption.

### C7 (S2): weights balance the groups. Holds
![](figures/c7.png)
Plot: all weighted points sit at 0. Numbers: largest weighted difference 0.015 (limit 0.25).

### C1 and C2 for the S1 and S3 models. Hold, except C1 **serious** in two
![](figures/s_checks.png)
One imputed dataset each. For all but two, the largest departure is 0.50 SD and the largest change in beta 0.96: within the limits. Kidney disease drifts downward over time in two S3 extremes: lost A patients died (change 1.22, range 0.54 SD) and all lost patients lived (1.26, 0.58 SD). Both are over the limit of 1 and at or just past the noise limit (0.53 to 0.55).
Action: fallback B2 (weighted Kaplan-Meier), as planned. Afterwards: +3.9 (+1.3 to +6.3) became +4.0 (+1.3 to +6.5), and +0.9 (-1.6 to +3.4) became +0.8 (-1.8 to +3.3). The weights use the same predictors as S2, which only discharge information enters, so C7 covers them apart from small differences in imputed EF.
S5 uses the M1 fit, so M1's checks cover it.

### Code
Coefficients match `lifelines` to within 0.0003. On 400 fake datasets like this one, 95% intervals held the truth 94% of the time, with and without an effect (`fake.txt`).

### Argued
- **No unmeasured confounding: can't tell, and doubtful.** Severity, blood pressure, other drugs and income aren't recorded. See S4.
- **Uninformative loss: can't tell.** 21 of 155 on A and 25 of 195 on B were lost, a similar share. See S3.
- **Independence:** one row per patient. Doctors and hospitals aren't recorded.
