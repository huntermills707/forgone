# Time to one event

**Use when** the outcome is how long until something happens, and some people haven't had it yet. **Estimates** a hazard ratio, best shown with survival curves.
**Not when** another event can prevent this one (`competing-risks`) or it can repeat (`recurrent`).

| Assumption | Check | If it fails |
|---|---|---|
| Clear time zero, exposure known by then | Argue. Exposure defined later creates immortal time | Start the clock later (landmark), or make exposure time-varying. If the exposure depends on how people are doing, that isn't enough: `time-varying` |
| Censoring uninformative, given covariates | Argue. Why do people leave? | Weighting (`treatment-switching`), or a best and worst case analysis |
| Proportional hazards | `diagnose.py cox`, or log-minus-log curves | Restricted mean survival time, separate periods, or stratify on a nuisance covariate |
| Functional form | `diagnose.py form` on martingale residuals | Spline |

**Size:** very roughly 10 **events** per coefficient. Events matter, not people.

**Code:** `code/LANGUAGE/cox`

**Traps**
- "Responders lived longer" is immortal time bias: they had to live long enough to respond
- For an answer in time units instead of hazards, use an accelerated failure time model
- Median survival can't be read if fewer than half have had the event
- A hazard ratio of 0.5 doesn't mean living twice as long
