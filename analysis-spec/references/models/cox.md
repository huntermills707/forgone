# Time to one event

**Use when** the outcome is how long until something happens, and some people haven't had it yet. **Estimates** a hazard ratio, best shown with survival curves.
**Not when** another event can prevent this one (`competing-risks`) or it can repeat (`recurrent`).

| Assumption | Check | If it fails |
|---|---|---|
| Clear time zero, exposure known by then | Argue. Exposure defined later creates immortal time | Start the clock later (landmark), or make exposure time-varying. If the exposure depends on how people are doing, that isn't enough: `time-varying` |
| Censoring uninformative, given covariates | Argue. Why do people leave? | Weighting (`treatment-switching`), or a best and worst case analysis |
| Proportional hazards | `schoenfeld`, or `loglog` curves | Covariate: stratify on it. Exposure: report an average, with the effect by period. Restricted mean survival time is a new question, so plan it or call it exploratory |
| Functional form | `martingale` | Spline |

**Size:** very roughly 10 **events** per coefficient. Events matter, not people.

**Traps**
- "Responders lived longer" is immortal time bias: they had to live long enough to respond
- For an answer in time units instead of hazards, plan restricted mean survival time, or use an accelerated failure time model
- Median survival can't be read if the survival curve never falls to 50%
- A hazard ratio of 0.5 doesn't mean living twice as long
