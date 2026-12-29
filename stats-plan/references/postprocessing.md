# From fitted model to answer

A coefficient is often not the answer. Decide the reported quantity **first** (the estimand in Q), then write how to get it from the fit in M's `postprocess`.

| You want | Do |
|---|---|
| Difference in risk or mean, averaged over these people | `sp.contrast(fit, df, dict(x=1), dict(x=0))` |
| Ratio of risks | Same, with `measure="ratio"`. It returns the log ratio |
| Effect of a realistic change in a numeric exposure | `sp.contrast(fit, df, dict(x=30), dict(x=20))`. Not "per one unit" when a curve is involved |
| Effect in a subgroup | Pass only that subgroup's rows. **Compare** groups with a contrast of contrasts, bootstrapped |
| Survival at a fixed time | Predict curves with everyone exposed and everyone unexposed, average, subtract, then bootstrap |
| Original units after a log outcome | Avoid. Use a gamma model (`positive-skewed`). exp() gives geometric means |

**Code:** `code/LANGUAGE/postprocessing`

**Average over people, or at the average person?** They differ in curved models. `contrast` averages over people, which is almost always what's meant. A person who is 0.4 female doesn't exist.

**Traps**
- Averages are for people like those in `df`. Another population needs its own covariate mix
- Setting `x` to values these people could never have is extrapolation. Check overlap
- In observational data, a contrast is an adjusted comparison. It is an effect only if the causal assumptions hold
- Choosing among several contrasts after seeing them is repeated testing. The plan names one
- `contrast` works for linear, logistic, other generalized linear and GEE fits, without an offset. For anything else, predict twice and bootstrap
