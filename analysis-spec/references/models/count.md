# Counts and rates

**Use when** the outcome is a number of events per unit. If follow-up time differs, include its log as an **offset**. **Estimates** a rate ratio.

| Assumption | Check | If it fails |
|---|---|---|
| Log-linear in numeric predictors, no group off. **Check this first:** a missed curve looks like overdispersion | `observed-fitted` along each predictor, and by exposure within groups | Spline, or the missing term |
| Spread fits | `quantile-residuals`: dispersion | Robust errors keep the interval honest. Negative binomial if it is above about 1.5 |
| Number of zeros fits | Same, zeros observed against expected | Negative binomial first. Zero-inflated only if some units could never have an event |
| Independent rows | Argue from the design | `gee`, `mixed` or `recurrent` |

**Use robust errors from the start.** With ordinary Poisson errors, a dispersion of only 1.4 already turns a 95% interval into a 90% one. Dispersion then only decides whether negative binomial is worth it, for precision or for predicting zeros. Write the rule in the plan: "Poisson with robust errors, or negative binomial if dispersion exceeds 1.5".

**Traps**
- Forgetting the offset. People followed longer have more events
- Using linear regression on a rate per person: people with little follow-up get as much weight as everyone else
