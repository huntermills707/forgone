# Categorical outcomes

**Use when** there are three or more categories. Ordered (pain none, mild, severe): proportional odds. Unordered (discharge home, rehab, other): multinomial.
**Estimates** the odds of a higher category (one number), or the odds of each category against a reference (several).

| Assumption | Check | If it fails |
|---|---|---|
| Same odds ratio at every cut (ordered model) | Fit a logistic model at each cut, compare the estimates, and draw `diagnose.py fit` for each | Report the separate cuts, a partial proportional odds model (R `ordinal`), or multinomial |
| No sparse categories | Count by exposure group. Under about 10 is a problem | Merge by meaning, decided before seeing results |
| Independent rows | Argue from the design | R `ordinal::clmm`, or `bayesian` |

**Code:** `code/LANGUAGE/ordinal`

**Traps**
- Averaging category codes assumes equal steps. It is sometimes a fair approximation with five or more levels. Say so
- When the odds are clearly not proportional, the single odds ratio is still an average, but it can hide opposite effects
- With an unordered outcome, one hypothesis becomes several tests. Name the primary contrast
