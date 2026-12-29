# From fitted model to answer

A coefficient is often not the answer. Decide the reported quantity **first** (the estimand in Q), then write in the plan how to get it from the fit.

| You want | Do |
|---|---|
| Difference in risk or mean, averaged over these people | Predict for everyone with x = 1 and with x = 0, average each, subtract. Delta method or bootstrap for the interval |
| Ratio of risks | Same, but divide. Make the interval on the log scale |
| Effect of a realistic change in a numeric exposure | Same, with x = 30 against x = 20. Not "per one unit" when a curve is involved |
| Effect in a subgroup | Pass only that subgroup's rows. **Compare** groups with a contrast of contrasts, bootstrapped |
| Survival at a fixed time | Predict curves with everyone exposed and everyone unexposed, average, subtract, then bootstrap |
| Average time lived up to a fixed time (restricted mean) | Same curves, but subtract the areas under them up to that time |
| Original units after a log outcome | exp() alone gives geometric means. For ordinary means, use a gamma model (`positive-skewed`), or a smearing correction if the residuals have the same distribution in every group |

**Average over people, or at the average person?** They differ in curved models. Averaging over people is almost always what's meant. A person who is 0.4 female doesn't exist.

**Traps**
- Averages are for people like those in the data. Another population needs its own covariate mix
- Setting `x` to values these people could never have is extrapolation. Check overlap
- In observational data, a contrast is an adjusted comparison. It is an effect only if the causal assumptions hold
- Choosing among several contrasts after seeing them is repeated testing. The plan names one
