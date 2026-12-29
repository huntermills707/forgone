# Counts and rates

**Use when** the outcome is a number of events per unit. If follow-up time differs, include its log as an **offset**. **Estimates** a rate ratio.

| Assumption | Check | If it fails |
|---|---|---|
| Variance equals the mean (Poisson) | `diagnose.py fit --family poisson`: dispersion above about 1.5, **after** ruling out a missing curve or group | Negative binomial, or robust errors |
| Number of zeros fits | Same command | Negative binomial first. Zero-inflated only if some units could never have an event |
| Independent rows | Argue from the design | `gee`, `mixed` or `recurrent` |

Write the rule in the plan: "Poisson, or negative binomial if dispersion exceeds 1.5".

**Code:** `code/LANGUAGE/count`

**Traps**
- Forgetting the offset. People followed longer have more events
- Using linear regression on a rate per person: people with little follow-up get as much weight as everyone else
