# Does the 12-week exercise program improve knee function compared with usual care?

## Answer
Yes. Compared with usual care, people in the 12-week program scored **6.5 points higher** at 12 weeks on the 0–100 knee-function scale, after allowing for their starting score, age, sex and site (95% interval 4.9 to 8.2; p < 0.001). The interval is well above zero. Its lower end sits just under the 5-point difference I took as the smallest worthwhile effect, so the size is consistent with a worthwhile benefit but does not clearly show one.

**This depends on a data problem at site C.** At that site the 12-week scores run opposite to the starting scores, which looks like a scale entered upside down. I corrected it by reversing site C's 12-week scores (100 minus the recorded score) for every site C row. Without the correction, the difference is 3.1 points (1.1 to 5.2): still a benefit, but about half the size. Someone should confirm at site C's scoring and data entry that the scores were reversed. The data alone can't prove it.

In plain terms: the program helps. The size is roughly 6 to 7 points on a 100-point scale if site C's scores were entered backwards, and about 3 points if they were not.

## What the data are
611 people with knee arthritis at 8 sites (A–H), 303 in the program and 308 in usual care. Each person was assigned by lottery within their site. The file has one row per person, and no missing values. It does not record dropouts, so the answer applies to people who stayed in the study.

## Results
| Analysis | Difference (program minus usual), points | 95% interval | Notes |
|---|---|---|---|
| **Primary: adjusted, site C corrected** | **6.5** | **4.9 to 8.2** | Site, starting score, age, sex; robust standard errors |
| As recorded (site C not corrected) | 3.1 | 1.1 to 5.2 | Not fully diagnosed (see below) |
| Within-site permutation test (site C corrected) | 6.5 | p < 0.0001 | Shuffles group within site, as the lottery did |
| Site C left out | 6.3 | 4.4 to 8.1 | Seven sites; not fully diagnosed |
| Unadjusted, site C corrected | 6.2 | 4.0 to 8.4 | No adjustment; not fully diagnosed |

The three adjusted results are close, so the answer does not depend on which adjustments are used. The site C correction is the one choice that changes the size.

## Choices I made (working alone)
1. **Question:** the average difference in 12-week score (program minus usual care), for everyone assigned (intention to treat).
2. **Smallest effect that matters: 5 points** (about a third of an SD). I chose this; please confirm it before any decision uses it.
3. **Adjustment:** site (because the lottery was run within sites), starting score, age and sex. Age and sex were fixed in advance as baseline variables. The starting score and site are the important ones.
4. **Model:** ordinary least squares with robust (HC3) standard errors. Randomization makes this a fair comparison, and the starting-score adjustment is more precise than a change score.
5. **Site C correction:** a rule applied to the whole site, not to individual rows. I found the problem by comparing each site's starting and 12-week scores, which does not use the program or usual-care group. The reversed site now looks like the other seven (correlation with starting score +0.64, others +0.52 to +0.72; mean 52.2, within the other sites' range of 45.9 to 52.9). I did not choose the reversal because it changed the answer.
6. **Disclosure:** before I committed the plan, I printed site-by-group means of the 12-week score while looking for the scale problem. I did not test or model any group difference at that point. The plan records this in its "already known" section.
7. **No correction for multiple tests:** there is one confirmatory question.
8. **Missing data:** none, so no imputation.

## Checks (`validation.md`)
- **Randomization balance (C1):** holds. Standardized differences between groups are all under 0.05, and site counts match by group.
- **Scoring across sites (C2):** failed for site C as recorded (slope −0.64; the other sites are +0.52 to +0.73). Repaired by reversing site C. After the repair all eight sites are consistent.
- **Linearity (C3), constant spread (C4), normal residuals (C5), single influential rows (C6):** all hold. The largest change from dropping any one person is 0.14 standard errors. Dropping whole sites moves the answer by up to 0.5 standard errors (site G: −0.4 points). That is a sensitivity, not a failure.

## Limits
- The site C correction is inferred from the data. If site C's scores were entered correctly and the pattern has another cause, the answer is closer to 3 points.
- The reversed score range at site C reaches 100, while the others top out near 75–90. This is consistent with a reversal, but not proof of one.
- Dropouts are not in the file.
- The 5-point threshold is my choice.
- **Not fully diagnosed:** the as-recorded analysis (S1), the site-C-excluded analysis (S3) and the unadjusted analysis (S4) were estimated, but their assumption checks were not rerun. The primary model and the permutation test were checked (`validation.md`).
- Randomization is taken as described in the README. Balance on the recorded variables supports it but cannot prove it.

## Files
- Plan: `[path]` (committed before the analysis ran)
- Code: `[path]` and `code/write_results.py`
- Results: `[path]`
- Validation: `[path]`, figures in `[path]`
- Simulation check (known effect of 6 recovered as 6.4): `[path]`
- Software versions: `[path]`
- The analysis fits were run from commit 106ef4f; the report and later files are committed after it.
