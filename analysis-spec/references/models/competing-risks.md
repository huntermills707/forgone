# Competing risks

**Use when** another event prevents the one you study, such as death before readmission. Censoring those people and using 1 minus Kaplan-Meier **overstates** the risk.

| Question | Use |
|---|---|
| What is the actual risk by a given time? | Cumulative incidence (Aalen-Johansen) |
| Does the exposure change the rate among those still at risk? | Cause-specific Cox model: treat the other event as censoring |
| Does it change the cumulative incidence, as one number? | Subdistribution hazard (Fine-Gray). R only |

If people can come back from the first event (discharged, readmitted), use `multi-state`.

**Always report the competing event too.** A plan that works: one question on the rate of the event, one on the rate of the competing event, both by cause-specific hazards, and the actual risks of both at a fixed time as S items. A drug can "reduce readmission" by increasing deaths.

| Assumption | Check | If it fails |
|---|---|---|
| Clear time zero | Argue | See `cox` |
| Real censoring (end of study, lost) uninformative | Argue | Weighting |
| Proportional hazards, for **each** event | `schoenfeld`, once per event type | Separate periods, or report cumulative incidence at fixed times |
| Functional form | `martingale`, once per event type | Spline |
| Both events analyzed | Two models, both in the plan | |

The two event types don't have to be independent for these interpretations. They would if you wanted the risk "if nobody died", which the data can't show.

**Traps**
- A cause-specific hazard ratio below 1 doesn't guarantee lower actual risk. Show the cumulative incidence beside it
- Don't combine the events into one outcome unless they matter equally
