# Choosing a model class

Choose from the question and how the data were generated, not from which model gives the best p-value.

## 1. Outcome and structure

| Outcome | One row per independent unit | Repeated or clustered |
|---|---|---|
| Continuous | `linear` | `mixed` or `gee` |
| Yes/no | `binary` | `gee` or `mixed` |
| Count or rate | `count` | `gee`, `mixed` or `recurrent` |
| Positive and skewed (cost, stay) | `positive-skewed` | `gee` with a gamma family |
| Ordered or unordered categories | `ordinal` | `bayesian` or R `ordinal` |
| Time to one event, some not yet observed | `cox` | `cox` with clustered errors |
| ...and another event can prevent it | `competing-risks` | |
| Same event can happen again | `recurrent` | |
| Moves between states, back and forth (home, hospital, dead) | `multi-state` | |

## 2. Does something override that?

| Situation | Go to |
|---|---|
| Randomized, simple comparison | `two-group`. Adjusting for a strong baseline predictor with `linear` or `binary` adds precision |
| One exposure, many covariates or unknown shapes, n above about 500 | `double-ml` |
| Observational, and the question is causal | `causal-design`, then an outcome model from above |
| Treatment is decided again and again, and what it changes guides the next decision | `time-varying` |
| People stop, switch, or start late, and the question is about treatment as taken | `treatment-switching` |
| One or few series over time, or a policy change | `time-series` |
| Strong prior knowledge, small groups, or a model nothing else fits | `bayesian` |
| Combining published estimates | `meta-analysis` |

Load only the matching guide in `references/models/`.

## 3. Choices that change the question, not just the fit
- **GEE or mixed?** GEE gives the average difference between populations. A mixed model gives the difference for units with the same random effects. That is a change within a unit only if the exposure varies within units, and is separated from differences between them. For yes/no outcomes these are different numbers. Mixed models tolerate dropout better. GEE needs more clusters
- **Odds ratio, risk ratio or risk difference?** They answer different questions. With common outcomes, odds ratios lie further from 1 than risk ratios
- **Hazard ratio or survival difference?** If the question is "do they live longer?", plan the difference in average survival time up to a fixed date (restricted mean survival time) from the start, with the hazard ratio beside it. A hazard ratio needs roughly proportional hazards to summarize well. Restricted mean survival time and risk at a fixed time don't
- **Cause-specific or subdistribution hazard?** Cause-specific for mechanism, cumulative incidence for actual risk
- **The reported number** can be computed from the model afterwards, so choose the model for fit and structure, and the scale afterwards: `postprocessing.md`
- **Which language?** Both cover every class here. R is stronger for yes/no or count mixed models, ordinal data with unequal odds or clusters, Fine-Gray, small-sample mixed models and meta-analysis. One project uses one language, named in the plan
- **Mean or median?** Totals and budgets need means, even when the data are skewed

## 4. Compare two or three candidates before deciding

| Candidate | Answers our question? | Assumption most likely to fail here | If it fails | Verdict |
|---|---|---|---|---|

Put the winner in M, and the others beside it with one reason each. If a rejected model addresses a real doubt, make it an S item.

## 5. What may data tell you before the plan is committed?
- **Safe:** predictors, missingness, the outcome's overall distribution, the design, the exploration part
- **Not safe:** fitting candidates to the outcome and picking one by its effect or p-value
- **If you must let data choose** (such as Poisson or negative binomial), write the rule in the plan now: "negative binomial if dispersion exceeds 1.5, once the mean fits"

## Not covered
Survey-weighted designs (R `survey`), spatial models, structural equation models, dose-response curves over many levels, genomics. Joint models of a marker and an event, states seen only at visits, and treatment that changes in continuous time. Several biases at once (`bias.md` takes them one by one). **Don't reach for the nearest ordinary regression instead:** for treatment over time it gives a clean-looking wrong answer. State the assumptions, and look up the method before writing the plan.
