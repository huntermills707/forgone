# Linear regression

**Use when** the outcome is continuous with one row per independent unit. **Estimates** a difference in means.
**Not when** rows repeat within units (`mixed`, `gee`), or the outcome is a time that may be unobserved (`cox`).

| Assumption | Check | If it fails |
|---|---|---|
| Linear shape for numeric predictors | `diagnose.py ols`, curve | Spline with 3-4 df |
| Constant spread | `diagnose.py ols`, spread | HC3 standard errors |
| Independent rows | Argue from the design | `mixed`, `gee`, or clustered errors |
| No single point dominates | Cook's distance | Report with and without, or robust regression |
| Normal residuals | Q-Q plot | Rarely matters for coefficients once n is above about 50. It does for prediction intervals |

**Size:** 10-20 rows per coefficient at the very least.

**Code:** `code/LANGUAGE/linear`

**Traps**
- For before and after data, adjust for the baseline. A change score is less precise, and misleads when groups start apart
- Logging the outcome changes the question to a ratio of geometric means
- Coefficients of the adjustment variables aren't effects. Don't interpret them (the "Table 2 fallacy")
