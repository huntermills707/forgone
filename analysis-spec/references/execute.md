# Execute

1. **Look at the data first:** first rows, types, ranges, duplicates, codes that mean missing (999), mixed units. Compare with D1. If they differ, amend now, while it is free. Don't relate the outcome to the exposure or a predictor before the plan is committed.
2. **Prepare** in code, never by hand in the file. Count rows before and after every join and exclusion.
3. **Try the code on fake data** with a known, strong effect, coded like the real data (same labels and types). It catches flipped events, swapped reference groups, wrong scales and forgotten offsets. For small samples, few clusters, bootstraps or several chained steps, simulate a few hundred datasets, with and without an effect: is the estimate centered on the truth, and do 95% intervals cover it about 95% of the time?
4. **Fit** what M1 says, with every option that affects the number set explicitly. Fix seeds.
5. **Record** every fit on the real outcome in `results.csv`, including failed and unplanned ones: plan id, planned or not, n, estimate, interval, p, scale, note. A set of refits (bootstrap, leave-one-out) is one row.
6. **Keep what validation needs:** residuals, fitted values, the rows used.
7. Tick the task in `plan.md`, and validate before interpreting the estimate.

If the plan turns out to be wrong or impossible, stop and amend. Don't quietly work around it.

## Silent mistakes
- Text categories sort alphabetically, so the reference group or the event can flip. Code 0/1, or set the levels
- Formulas drop rows with missing values. Compare the fit's n with the data
- Duplicate or missing keys multiply rows in a join
- Some GEE functions treat unsorted rows as separate clusters. Sort by cluster and time
- Predictions may be on the link scale (log odds), not the outcome's
- The same model in two packages can differ in ties, dispersion, degrees of freedom and type of standard error
