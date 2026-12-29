# Double machine learning

**Use when** the question is the effect of **one** exposure, there are many covariates or their shapes are unknown, and machine learning can handle the adjustment. **Estimates** an average effect with an ordinary interval.
**Not when** a few well-understood covariates would do (`linear`, `binary`), or n is under about 500. It fixes the wrong *shape* of adjustment, **not** unmeasured confounding.

**How it works:** predict the outcome from the covariates, predict the exposure from the covariates, then relate what's left of each. Predictions always come from data that didn't include that row (**cross-fitting**). Without it, a learner that overfits leaks into the effect: in one test with large trees, 95% intervals covered the truth 86% of the time without it, and 95% with it. Small trees didn't show the problem, but you can't count on that.

| Assumption | Check | If it fails |
|---|---|---|
| No unmeasured confounding | Argue. Negative control or E-value | Another design (`causal-design`) |
| Overlap | Histogram of the predicted exposure probability by group. Look for values near 0 or 1 | Narrow the population, and say so |
| Cross-fitting respects the data | Rows from one person or site stay in one fold | Fix the folds |
| Sensitivity to the learner | Repeat with a very different learner, as an S item | Report the range |
| Learners predict well enough | Out-of-fold error against a linear model | Another learner, tuned on **prediction** error, never on the effect |

**Always validate by simulation.** Put the learners, folds, repeats and seed in the plan. `prepare`: anything learned from data (scaling, selection, imputation) goes inside the folds.

**Code:** `code/LANGUAGE/double-ml`

If the effect may differ between people and the exposure is 0/1, use the doubly robust version, which targets the average effect in everyone:

**Expect some leftover bias.** With curved confounding and n = 1,000, linear adjustment gave 1.14 for a true effect of 0.50. The code above gave about 0.52. Learners that are too simple left more (0.55).

**Traps**
- With a slow learner, 100 validation runs take hours. Boosted trees with few leaves are fast. Give each run one thread, and run several in parallel
- Adjusting for "everything available". Leave out anything the exposure affects. More covariates don't fix a bad one
- Clustered data also needs clustered errors: average `psi` or `score` within clusters first
- When people respond differently, the two versions answer different questions. Pick one in the plan
- The packages `DoubleML` and `econml` do the same with more options
