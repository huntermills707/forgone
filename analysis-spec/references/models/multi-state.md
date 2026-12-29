# Moving between states

**Use when** people move between conditions, perhaps back and forth: home, hospital, dead. The question is about time spent, or the whole path, not one first event.
**Not when** one event is enough (`cox`), one event blocks another (`competing-risks`), or only the number of events matters (`recurrent`).

| Question | Use |
|---|---|
| How many days in hospital in the first year? | **Average time in a state** up to a fixed time. Usually the best primary measure: it counts returns, and deaths can't make it look good unnoticed if shown together |
| Chance of being in hospital on day 90? | State probability (Aalen-Johansen) |
| What does treatment do to one kind of move? | A cause-specific Cox model for that move, everyone at risk of it, errors clustered on person |

**Report every state,** death above all. Fewer hospital days because more people died isn't a success. They add up to the whole follow-up, so a table of days per state shows it at once.

**Data:** one row per stay: person, start, stop, state, next state (empty if follow-up ended there). The code refuses overlaps and stays that start in a different state from where the last one ended.

| Assumption | Check | If it fails |
|---|---|---|
| Leaving follow-up is unrelated to where people are heading | Argue | Weights, or a worst case |
| For state probabilities: nothing more, when everyone starts in the same state | Say where people start (`begin=`) | |
| For Cox models: how long someone has been in the state, or how they got there, doesn't matter | Add time since entry, or number of earlier stays | Keep it in the model, or reset the clock at each entry |
| Proportional effect, for each move | `diagnose.py cox --entry --id` per move | Separate periods, or report time in state |

**Adjusting:** give each person a baseline weight (`causal-design`), and pass it as `weights`. The bootstrap here treats weights as fixed. To include them, estimate them inside `sp.bootstrap(by=person)`.

**Code:** `code/LANGUAGE/multi-state`

**Traps**
- 1 minus Kaplan-Meier for one move treats the others as if they could be prevented
- Separate effects on each move don't add up to an effect on time in a state. Compute it
- Choose the time limit in the plan, within the follow-up most people have
- Not covered: moves seen only at visits (R `msm`), a marker and an event together (joint models, R `JM`)
