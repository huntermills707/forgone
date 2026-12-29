# Bayesian models

**Use when** you have real prior knowledge, small samples, many small groups to share information, or a structure other tools can't fit. Also when the question is "how likely is an effect above X?"
**Not** as a way around repeated testing or a missing plan.

| Assumption | Check | If it fails |
|---|---|---|
| Priors reasonable | Prior predictive check: do simulated outcomes look possible? | Adjust **before** seeing results. Report a second prior as an S item |
| Chains converged | R-hat under 1.01, over 400 effective draws, no divergences (`diagnose.py mcmc`) | More draws, stronger priors, reparameterize |
| Model could have produced the data | Posterior predictive check | Change the family or structure, as an amendment |

**Code:** `code/LANGUAGE/bayesian`

Put the priors in the plan's `formula` field, and the seed in the code. Log it with `sp.log_fit(..., p=None, low=, high=)` using the credible interval, and say "credible interval" in the report.

**Traps**
- "Default" or "flat" priors are still choices, and can be extreme on the odds scale
- Family-wise p-value adjustment doesn't apply. Use a multilevel model for many comparisons, and still log every model fitted
- Comparing models by LOO or WAIC selects for prediction, not for the right causal effect
