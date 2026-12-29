# Report: does the 12-week knee exercise program improve knee function?

## Answer

Yes, but by a modest amount. At 12 weeks, people in the exercise program scored **6.6 points higher** on the 0 to 100 knee questionnaire than people on usual care (95% interval 4.9 to 8.2; M1 in `results.csv`). That gain is clear, and it is not explained by chance. The whole interval, however, sits below the 10-point gain I set as the smallest change that matters, so the program helps, but probably by less than a meaningful amount. The answer does not depend on how the data problem at site C is handled, once that site is corrected or excluded. It also holds with age and sex added, with a change-score model, and with robust errors. The size of the gain does not depend on a person's starting score.

## Plain-language version

Patients were assigned to the program or usual care by lottery within each of eight sites, so the two groups should be alike, and the difference between them can be read as the program's effect. The program group improved more, by about 6.6 points on a 100-point scale, and the true figure is very likely between about 5 and 8 points. Site C's 12-week scores look entered on a reversed scale, so I flipped them for that site. Without that correction the estimate shrinks to about 3 points, but the correction is well supported by the data. The data do not record who dropped out after enrolment, so that remains a limitation.

## Choices I made (you didn't specify these)

1. **The question:** the effect of the program versus usual care on the 12-week score, as a difference in points. I read the lottery as randomization, so the comparison is causal.
2. **Smallest effect that matters: 10 points.** This is my choice, in the range usually taken as a minimal important change on 0 to 100 knee questionnaires. You may want a different threshold. The conclusion "the interval is below 10" would change if you chose something lower.
3. **Primary model (M1):** ordinary regression of the 12-week score on group, adjusted for the baseline score and site. Site is included because the lottery ran within sites. Age and sex are in a sensitivity model only.
4. **Site C:** its 12-week scores are negatively related to baseline (slope -0.64), while the other seven sites are +0.52 to +0.73. I reflected the whole site (100 minus the recorded score). The rule was set before any comparison of groups and uses no group information. The results with site C as recorded (3.2 points, an invalid estimate because the data fail the check) and with site C excluded (6.3 points) are both reported.
5. **One confirmatory question**, so no correction for multiple tests.
6. **Missing data:** none in the file, so no imputation.
7. **Checks:** every assumption in M1 holds (linearity, constant spread, normal residuals, no single influential row, and the site C correction). Check C5 changed from the plan: its mean-residual number is zero by construction, so I judged the check on the within-site slopes instead. Recorded in `validation.md`.
8. **Sensitivity models** S2 to S5 were not validated separately. The S4 program coefficient is at a baseline score of zero, which is outside the data, so only its interaction term (about zero, no evidence the effect varies with starting score) is meaningful.
9. **Fix to the plan:** one cross-reference was corrected before any model was fitted (commit `8abd2d4`). No other plan changes were needed, so there are no amendments.

## Files

- Plan (committed before fitting): `[path]`
- Code: `[path]` (`analysis.py`, `fake_test.py`, `fit.py`, `validate.py`)
- Results: `[path]`
- Validation: `[path]`
- Figures: `[path]`
- Software versions: `[path]`

The fake-data test used a known +8 point effect and site C reversed, as in the real data. The pipeline recovered 8.15 on one run. Across 300 runs, the mean estimate was 8.02, and the 95% intervals covered the truth in 93% of runs. That is close to nominal, given the Monte Carlo error.
