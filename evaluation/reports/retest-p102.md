# Report: does the 12-week exercise program improve knee function?

## Answer
Yes, on these data. Patients offered the 12-week program scored **6.6 points higher** on the 0–100 knee-function scale at 12 weeks than patients given usual care, after allowing for their starting score and site (95% confidence interval 4.9 to 8.2; p < 0.001). The lower end of that interval is just under the 5-point threshold used here, so the data fit a benefit of roughly 5 to 8 points. Whether that is large enough to matter clinically is a judgment for the person; no published threshold for this questionnaire was supplied. The estimate depends on one data repair: at site C the 12-week scores appear to have been entered upside down (see below). Without that repair the estimate is 3.2 points (1.1 to 5.2). Leaving site C out entirely gives 6.3 points (4.5 to 8.2).

In plain terms: the people who were randomly offered the program did noticeably better than those who were not. The comparison is between being offered the program and not being offered it, so it reflects the program as a whole, including people who did not attend.

## Choices made (working alone)
1. **Question type:** an effect of the program, from a randomized comparison (lottery within each of 8 sites). Estimand: difference in mean 12-week score, program minus usual care, intention to treat.
2. **Smallest effect that matters:** 5 points on the 0–100 scale. This is my choice, not a published threshold. Please confirm it.
3. **Model:** ordinary least squares of the 12-week score on group, starting score and site, with robust (HC3) errors. Starting score is adjusted for because it is more precise than a change score. Site is kept because it was the lottery's stratum. Age and sex are not adjusted for (randomization balances them; see the balance table in `code/06_balance.log`).
4. **Site C repair:** the 12-week scores at site C fall as starting score rises, while at the other seven sites they rise (slope −0.64 against +0.52 to +0.73). Reversing site C's scores (100 minus the score) makes its pattern match the others. I applied the repair to the whole site, decided before any group comparison, using only the baseline-to-outcome pattern within the site. I report the as-recorded and site-excluded results beside it. This is a judgment about data entry, not something the source confirmed.
5. **Checks:** the four plots and numbers in the plan (linearity, spread, normality, influence). All hold. Details in `validation.md`.
6. **Sensitivity and the one exploratory item:** a permutation test shuffling group within site (the lottery), and a baseline-by-group interaction (exploratory, not confirmatory).
7. **Multiplicity:** one confirmatory test, so no correction.

## Results

| Analysis | Rows | Difference (points) | 95% CI | Role |
|---|---|---|---|---|
| Main model, site C corrected | 611 | **6.6** | 4.9 to 8.2 | Primary |
| Main model, site C as recorded | 611 | 3.2 | 1.1 to 5.2 | Sensitivity |
| Main model, site C left out | 501 | 6.3 | 4.5 to 8.2 | Sensitivity |
| Permutation within site (lottery) | 611 | 6.6 observed; no shuffle reached it in 10,000 (p < 0.0001) | — | Sensitivity |
| Group × starting score interaction | 611 | −0.01 per starting point (−0.13 to 0.10), p = 0.82 | — | Exploratory |

The program's difference is 6.6 points at a starting score of 40 and 6.3 points at 60, with no clear sign that it varies with starting score.

Baseline balance by group (standardized differences, under 0.05 for age, starting score and sex): `code/06_balance.log`.

## Checks on the primary model (`validation.md`)
- **Linearity in starting score:** holds. A spline gives the same estimate (6.5) and does not improve the fit (p = 0.47).
- **Spread:** holds. The spread ratio is 1.15, well within the plan's limit.
- **Normality of residuals:** holds. The middle of the Q–Q plot is essentially straight; the tails are within noise.
- **Influence:** holds. No single row changes the estimate by more than 0.15 standard errors. Dropping any one site changes it by at most 0.53 standard errors.

## Limitations
- **Site C.** The primary result rests on a correction. The two alternatives (as recorded, or site C left out) bracket it: 3.2 and 6.3 points. Confirm at the source how site C entered 12-week scores.
- **Intention to treat.** The data hold no record of attendance, so the figure is the effect of being offered the program, not of taking part.
- **Not documented:** how many patients were lost to follow-up, and whether those who dropped out appear in the file. The file has no missing values; I assumed each enrolled patient has a 12-week score. Whether a loss to follow-up relates to the outcome is not known.
- **Threshold:** the 5-point threshold is my choice. The interval's lower end (4.9) is just under it.

## Files
- Plan (committed before the outcome comparison): `[path]`
- Results table: `[path]`
- Validation with figures: `[path]`, `[path]`
- Code: `[path]` (main fit `03_fit.py`, log `03_fit.log`)
- Data were read only; `data/` is unchanged. The skill in `analysis-spec/` is unchanged and not committed.
