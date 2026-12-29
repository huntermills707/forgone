# Execute

1. **Look at the data first,** with the list below. Compare with D1. If they differ, amend now, while it is free. Don't relate the outcome to the exposure or a predictor before the plan is committed, with one exception: checking that the outcome was **recorded** the same way everywhere, with the exposure groups pooled. Never print the outcome by site and group together.
2. **Prepare** in code, never by hand in the file. Count rows before and after every join and exclusion.
3. **Try the code on fake data** with a known, strong effect, coded like the real data (same labels and types). It catches flipped events, swapped reference groups, wrong scales and forgotten offsets. Include **every fallback,** on data with the problem that would trigger it. Then compare the code with each item of the plan, checks included: a mismatch is free to fix now. For small samples, few clusters, bootstraps or several chained steps, simulate a few hundred datasets, with and without an effect: is the estimate centered on the truth, and do 95% intervals cover it about 95% of the time? See *Reading a simulation*.
4. **Fit** what M1 says, with every option that affects the number set explicitly. Fix seeds.
5. **Record** every fit on the real outcome in `results.csv`, including failed and unplanned ones: plan id, commit, planned or not, n, estimate, interval, p, scale, validated or not, note. A set of refits (bootstrap, leave-one-out) is one row. Have the code write the rows, with the diagnostic and sensitivity numbers the report will quote, such as dispersion or an E-value. "Validated" starts as "not yet", and is filled in after validation. The commit stays the one the fit ran from.
6. **Save the software versions** in the language's usual lock file, or the session information.
7. **Keep what validation needs:** residuals, fitted values, the rows used.
8. Tick the task in `plan.md`, and validate before interpreting the estimate. Validate the main model **before running the sensitivity analyses:** they show what each possible repair would do to the answer, and the repair should be chosen without knowing that.

If the plan turns out to be wrong or impossible, stop and amend. Don't quietly work around it.

## First look at the data
- First rows, types, ranges, rows per person, exact duplicates
- Missing values, and codes or words that mean missing: 999, -1, "unknown"
- **Columns that always go together.** If the exposure is one of them, its effect can't be separated
- Values piled up at one number or at the edge of the range: a cap, a default, a detection limit
- Dates in several formats, or day and month in doubt. Outcomes dated before exposures
- One category written several ways, mixed units, numbers stored as text
- **One site, batch, rater or period unlike the rest.** For each, look at the outcome's average and spread, and how it relates to its own baseline or another strong predictor. A slope that reverses in one site suggests a scale entered upside down, though every value is in range and the overall distribution looks normal
- Claimed randomization: are the groups alike on everything recorded beforehand?

## Choices in preparation
Anything here that could change the answer goes in the plan.
- **Time zero and windows:** when follow-up starts, and which dates count for the exposure, covariates and outcome
- **Cut points:** keep variables continuous unless a threshold means something. Never choose one by its p-value
- **Rare categories:** merge by meaning, before seeing the outcome
- **Outliers:** fix errors, keep real values, and use a robust method or a sensitivity analysis
- **Transformations:** a log changes the question to ratios, and log(x + 1) depends on the units
- **Sources that disagree:** which one wins, and flag the rows

## Reading a simulation
| It shows | Means |
|---|---|
| Coverage well under 95%, or effects found in far more than 5% of null runs | Fails: biased, or intervals too narrow |
| Coverage near 100% | Safe, but too wide. It hides real effects |
| Misses mostly on one side | Average coverage looks fine, but errors go one way |
| Mean standard error unlike the spread of the estimates | The source of an interval problem |
| Usual interval wider than the smallest effect that matters | These data can't settle the question |
| More than about 5% of runs fail | Find out what is special about them |

Check that enough runs were made for these figures to be stable: 300 give coverage within about 2.5 points. A pass says nothing about confounding.

## Silent mistakes
- **Never silence warnings from a fit.** Record them. "Converged" isn't enough: a mixed model can report it with a standard error of 100,000,000. Check that standard errors and variances are plausible
- Text categories sort alphabetically, so the reference group or the event can flip. Code 0/1, or set the levels
- Formulas drop rows with missing values. Compare the fit's n with the data
- Duplicate or missing keys multiply rows in a join
- Some GEE functions treat unsorted rows as separate clusters. Sort by cluster and time
- Predictions may be on the link scale (log odds), not the outcome's
- The same model in two packages can differ in ties, dispersion, degrees of freedom and type of standard error
