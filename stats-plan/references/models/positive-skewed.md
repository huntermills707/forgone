# Positive, skewed outcomes

**Use when** values are positive with a long right tail: costs, length of stay, concentrations. **Estimates** a ratio.

| Goal | Model |
|---|---|
| Ratio of **means** (budgets, totals) | Gamma GLM with log link and robust errors |
| Ratio of **medians or geometric means** (a typical person) | Linear model on the log |
| Many exact zeros | Two parts: `binary` for any, then gamma for how much. Combine for the overall mean |

| Assumption | Check | If it fails |
|---|---|---|
| Spread grows with the mean | `diagnose.py fit --family gamma` | Robust errors already protect the interval. Otherwise try another family |
| Linear on the log scale | Same figure, along each predictor | Spline |
| No zeros or negatives | `sp.outcome_shape()` | Two-part model |
| Independent rows | Argue from the design | `gee` with a gamma family |

**Code:** `code/LANGUAGE/positive-skewed`

**Traps**
- Turning log-scale results back with exp() gives geometric means, not means
- log(cost + 1) depends on the currency unit
- A few huge values can dominate a mean. Report influence, and don't trim them without a plan
- Length of stay ended by death isn't just skewed. See `competing-risks`
