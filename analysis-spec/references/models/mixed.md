# Mixed (multilevel) models

**Use when** outcomes repeat or cluster, and you want change **within** a unit, variation **between** units, or valid results when dropout depends on earlier outcomes.

| Assumption | Check | If it fails |
|---|---|---|
| Random effects match the design | Every repeated unit has a random intercept. Add a random slope if the effect of interest varies within units | Leaving out a needed slope makes intervals too narrow |
| Residual spread and shape | `diagnose.py residuals` | Transform, or allow the variance to differ |
| Random effects roughly normal | `diagnose.py qq`, n = number of groups | Matters little for the main effects |
| Missing outcomes explained by observed ones | Argue. Compare those who drop out | Sensitivity analysis |
| Cluster effects unrelated to predictors | Split the predictor into cluster mean and within-cluster part, and compare | Use the within-cluster part |

**Size:** under about 5-10 groups, the between-group variance is poorly estimated. Use a fixed effect for group instead.

**Code:** `code/LANGUAGE/mixed`

**Yes/no and count outcomes:** use R (`lme4`, `glmmTMB`), a Bayesian model in either language, or `gee` if a population average answers the question.

**Traps**
- "Boundary" or "singular" warnings mean a variance is near zero. Simplify the random part by a rule set in the plan
- With few groups, intervals need adjusted degrees of freedom (Satterthwaite or Kenward-Roger). R has them, `statsmodels` doesn't
- Several levels (visits in patients in hospitals) need a random effect for each
