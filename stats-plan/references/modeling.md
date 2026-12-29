# Fitting and logging models

1. `sp.load("D1", outcome=True, why="fit M1")`. It refuses if the plan is unlocked or has unrecorded edits.
2. Set every option in M1's `settings` explicitly. Run exactly what M1 says, with the same function the fake-data test used.
3. `sp.log_fit("M1", estimate=, se=, p=, n=, spec="sbp6 ~ coach + sbp0 + age", scale="mean difference")`. For ratios log the coefficient with `scale="log hazard ratio"`, and the table shows the ratio. Pass `low=` and `high=` for t-based or pooled intervals. A confirmatory fit needs an interval, and `p` unless its question says `inference: estimation`.
4. A fit that gave no usable answer is logged too: `sp.log_fit("M1", estimate=None, error="did not converge")`.
5. Then the S items, the same way. If a check fails and the plan has a fallback, `sp.log_fit("B1", ...)`.

## What the log does for you
- **Role is assigned, not chosen.** Planned models for a confirmatory question are confirmatory, a fallback whose check failed takes its model's place, S items are sensitivity, and everything else is exploratory.
- **Holm adjustment counts planned tests,** not only the ones you ran, so skipping one doesn't help. The set of tests is fixed once the outcome is opened.
- **Same result twice is logged once,** so re-rendering is safe. Any difference, also in the interval alone, is a new entry.
- **Impossible numbers are refused:** not finite, a standard error of 0 or less, p outside 0 to 1, an interval that runs backwards or misses its estimate.
- **A different result for the same item** is flagged until you run `statplan.py explain F3 "reason"`. A changed seed or a bug fix are reasons. "Looked better" is a new exploratory analysis.

## When something interesting turns up
Log it with `sp.log_fit(None, question="Q1", ..., note="prompted by ...")`. It appears in the report as exploratory. If the person wants to pursue it, that is an amendment of type `results`, and it needs new data to confirm.

## Don't
- Drop a covariate because its p-value is large, or add one because it helps the main effect
- Test for a difference between groups by comparing "significant here" with "not significant there". Test the interaction
- Report only the subgroup that worked. Log all of them
