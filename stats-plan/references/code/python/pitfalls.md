# Python pitfalls

Reproduced with statsmodels 0.15.0, lifelines 0.30.3 and pandas 2.3.3. Check again on other versions.

| Problem | What happens | Do |
|---|---|---|
| **`lifelines` Cox with `entry_col` and robust or clustered errors** | Errors about 35% too small. 95% intervals covered the truth 80% of the time | `statsmodels` `PHReg(..., entry=).fit(groups=)`. It agrees with R within 1.5% |
| **`PHReg` with `entry=` and `groups=`** | The clustered error is NaN if some row covers no event time, such as a stay after the last event. Seen in 51 of 100 simulated datasets | Drop those rows first. The estimate is the same: see `multi-state.py` |
| **Text as a yes/no outcome** in a `statsmodels` GLM | Levels sort alphabetically and "no" becomes the event, so every sign flips | Code it 0/1 yourself |
| **Text as a group variable** | Alphabetical reference: with "drug" and "placebo", you get placebo vs drug | 0/1, or `C(g, Treatment("placebo"))` |
| **`sm.families.NegativeBinomial()`** | Fixes the dispersion at 1. With a true 0.2, standard errors were 60% too large | `smf.negativebinomial`, which estimates it |
| **Missing values in formulas** | Rows are dropped without a message | Compare `fit.nobs` with `len(df)`. Drop rows first, so clusters and weights stay aligned |
| **`merge` on a key with missing values** | Missing matches missing, and rows multiply | Drop them first, and use `validate="one_to_one"` |
| **`mixedlm` without `re_formula`** | Random intercept only. In one test, the error for a slope was 30% too small | `re_formula="~time"` |
| **`OrderedModel` thresholds** | The second and later ones are logs of the gaps, not cut points | `model.transform_threshold_params(fit.params)` |
| **Newey-West errors in short series** | Intervals too narrow: 82-89% coverage at 96 months | `smf.glsar`, as in `time-series.py` |
| **`AalenJohansenFitter` with tied times** | Adds small random amounts to the times | Set `seed=` |
| **Heavily tied times** | `PHReg` defaults to Breslow and `lifelines` uses Efron, so estimates differ | `PHReg(..., ties="efron")` |
