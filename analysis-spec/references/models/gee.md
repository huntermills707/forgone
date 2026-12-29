# GEE (generalized estimating equations)

**Use when** outcomes repeat within people or cluster within sites, and you want the **average difference in the population**. Works for continuous, yes/no and count outcomes.
**Not when** there are few clusters, dropout depends on earlier outcomes, or you want change within a person (`mixed`).

| Assumption | Check | If it fails |
|---|---|---|
| Mean model has the right shape | `diagnose.py fit --cluster ID --by` exposure and visit together | Add time as categories or a spline |
| Enough clusters (about 40 or more) | Count them | Bias-reduced errors, or a mixed model |
| Missing visits unrelated to outcomes | Compare earlier outcomes in those who drop out and those who stay | Mixed model, weights or imputation |
| Working correlation | Need not be right: robust errors protect the interval. A poor choice only costs precision | Compare exchangeable and independence as an S item |

**Code:** `code/LANGUAGE/gee`

**Traps**
- The number of clusters limits you, not the number of rows
- If a covariate changes over time, use the independence structure unless you can argue its history doesn't matter
- For yes/no outcomes, GEE odds ratios are closer to 1 than mixed-model ones. Both are right, for different questions
- Sort by cluster and time before using an autoregressive structure
