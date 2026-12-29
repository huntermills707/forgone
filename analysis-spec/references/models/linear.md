# Linear regression

**Use when** the outcome is continuous with one row per independent unit. **Estimates** a difference in means.
**Not when** rows repeat within units (`mixed`, `gee`), or the outcome is a time that may be unobserved (`cox`).

| Assumption | Check | If it fails |
|---|---|---|
| Linear shape for numeric predictors | `residuals-fitted` | Spline with 3-4 df |
| Constant spread | `scale-location` | HC3 standard errors |
| Independent rows | Argue from the design | `mixed`, `gee`, or clustered errors |
| No single point dominates | `leverage`: Cook's distance | Report with and without, or robust regression |
| Normal residuals | `qq` | Rarely matters for coefficients once n is above about 50. It does for prediction intervals |

**Size:** 10-20 rows per coefficient at the very least.

**Traps**
- For before and after data in a **randomized** study, adjust for the baseline: it is more precise than a change score. When groups start apart for other reasons, the two answer different questions, and either can mislead. With a noisy baseline, adjusting can invent an effect. Choose by the design: `causal-design`
- Logging the outcome changes the question to a ratio of geometric means
- Coefficients of the adjustment variables aren't effects. Don't interpret them (the "Table 2 fallacy")
