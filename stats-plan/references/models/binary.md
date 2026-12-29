# Binary outcomes

**Use when** the outcome is yes or no, with one row per independent unit. Decide the scale first:

| Report | Model |
|---|---|
| Risk difference (clearest for decisions) | Logistic, then average the predicted risks |
| Risk ratio | Poisson with robust errors |
| Odds ratio | Logistic. The only option for case-control data |

| Assumption | Check | If it fails |
|---|---|---|
| Linear on the logit scale | `diagnose.py fit --family binomial`: observed against fitted along the predictor | Spline |
| Enough events, no separation | Events in each exposure group; huge coefficients or errors | Fewer covariates, or a penalized (Firth) or Bayesian model |
| Independent rows | Argue from the design | `gee` or `mixed` |

**Size:** very roughly 10 events per coefficient, counting the rarer outcome. Simulate if close.

**Code:** `code/LANGUAGE/binary`

**Traps**
- Don't describe an odds ratio as "times more likely" when the outcome is common
- Adding a covariate changes an odds ratio even without confounding. Don't read that change as confounding
- Don't split a continuous outcome into yes/no just to use this
