# Report: does the 12-week exercise program improve knee function compared with usual care?

## Answer
Yes. At 12 weeks, patients in the exercise program scored **6.6 points higher** than usual-care patients on the 0 to 100 knee-function scale (95% interval 4.9 to 8.2; p < 0.001). The comparison is adjusted for site and for each patient's starting score. The lower end of the interval is just under the 5-point threshold set for a meaningful effect, so the benefit is clearly present, and probably meaningful, but its size is not known precisely. One data problem matters for this answer: site C's 12-week scores appear to be entered on the reverse scale. The estimate depends on how that is handled. If it is left as recorded, the estimate is 3.2 points (interval 1.1 to 5.2), so the site C scores should be confirmed at the source before the result is relied on.

## Question and estimand
- Cause question: does the program change knee function, compared with usual care? The exposure was randomized by lottery within each site, so the comparison is fair.
- Estimand: mean 12-week score (`score_12wk`, 0 to 100, higher is better), program minus usual care, among the 611 patients in the file, adjusted for site and baseline score. Reported in points.
- Role: confirmatory. One test, so no multiple-comparison correction.

## Primary model (M1)
`score_12wk ~ group + score_start + C(site)`, ordinary least squares, HC3 robust standard errors, on the corrected data. Program minus usual care: **+6.58 points (4.92 to 8.23)**. Baseline score and site are adjusted for, the latter as the randomization stratum.

## Data problem: site C
In site C, 12-week scores fall as baseline rises (slope −0.64). In the other seven sites they rise (slopes +0.52 to +0.73). Replacing site C's scores with 100 minus the recorded value gives a slope of +0.64 and a residual spread (10.5) matching the other sites (11.1). This points to a reversed scale for the whole site. The correction was applied to every site C row by that site-level rule, not by group or by effect. Dropping site C entirely gives 6.34 (4.48 to 8.20), which agrees with M1.

## Sensitivity analyses
| Analysis | Program minus usual (points) | 95% interval | Validated |
|---|---|---|---|
| M1 (site C corrected) | 6.58 | 4.92 to 8.23 | Yes, C1 to C5 |
| S1: site C as recorded | 3.16 | 1.11 to 5.20 | No: fails C5 by design; shown as the answer if the reversal were not real |
| S1: site C dropped (n = 501) | 6.34 | 4.48 to 8.20 | Yes, C1 to C4 (quick checks) |
| S2: M1 plus age and sex | 6.54 | 4.89 to 8.20 | Yes, C1 to C4 (quick checks) |

## Validation
All five planned checks hold for M1 (`validation.md`, figures in `figures/`):
- **C1 linearity in baseline:** holds. Trend 0.18 residual SD; spline test p = 0.50.
- **C2 constant spread:** holds. SD ratio 1.12; Breusch-Pagan p = 0.22.
- **C3 normal residuals:** holds. Middle gap 0.09 SD; tails slightly heavy, mild, and not affecting the mean.
- **C4 single influential points:** holds. Largest Cook's distance 0.02; largest single-patient change 0.14 SE.
- **C5 site C correction:** holds. Corrected site slopes all lie between 0.52 and 0.73, inside the planned range.

## Not tested
- Independence and randomization are argued from the design (README), not tested. Baseline scores are similar between groups (program 41.9, usual 42.5), shown as a description only.
- **Dropouts:** the file has no missing follow-up. Whether patients who left the study were removed before the file was made cannot be checked, so the result may not reflect those patients.

## Process notes
- Plan committed before fitting. Code committed before the fit (commit 8d6b420); results were written from that code.
- Before the plan was committed, I printed outcome means by site and group, a descriptive table. I did not test the group comparison then. The site C rule relies only on the within-site baseline relationship, so it does not depend on that table, but the table was seen.
- Fake-data check: one simulated dataset with the same structure and a true effect of 6 points. M1 recovered 5.3 (3.5 to 7.0), and the as-recorded version was biased to 3.6. This is a single run, not a coverage study.

## Files
- Plan: `plan.md`
- Code: `code/analysis.py` (fit and fake-data check), `code/validate.py` (checks C1 to C5), `code/validate_sens.py` (sensitivity checks)
- Results: `results.csv`
- Validation: `validation.md`, `figures/`
