# Mixed (multilevel) models

**Use when** outcomes repeat or cluster, and you want change **within** a unit, variation **between** units, or valid results when dropout depends on earlier outcomes.

| Assumption | Check | If it fails |
|---|---|---|
| Random effects match the design | Every repeated unit has a random intercept. Add a random slope if the effect of interest varies within units | Leaving out a needed slope makes intervals too narrow |
| Shape of the mean | `residuals-fitted` against each numeric predictor | Spline |
| No cluster drives the result | Change in the estimate without each cluster in turn, in standard errors: sizes in `dfbetas` | Check its record, report with and without |
| Residual spread and shape | `scale-location`, `qq` | Allow the variance to differ. Transforming the outcome changes the question |
| Random effects roughly normal | `random-effects` | Matters little for the main effects |
| Missing outcomes explained by observed ones | Argue. Compare those who drop out | Sensitivity analysis |
| Cluster effects unrelated to predictors | Split the predictor into cluster mean and within-cluster part, and compare | Use the within-cluster part |

**Size:** under about 5-10 groups, the between-group variance is poorly estimated. Use a fixed effect for group instead, but only if the exposure varies within groups. If whole groups are exposed, compare group averages (a t interval on groups needs those averages roughly normal).

**Yes/no and count outcomes:** use R (`lme4`, `glmmTMB`), a Bayesian model in either language, or `gee` if a population average answers the question.

**Traps**
- "Boundary" or "singular" warnings mean a variance is near zero. Standard errors can then be absurdly large. Simplify the random part, or compare group averages, by a rule set in the plan
- With few groups, intervals need adjusted degrees of freedom (Satterthwaite or Kenward-Roger). R has them, `statsmodels` doesn't
- Several levels (visits in patients in hospitals) need a random effect for each
