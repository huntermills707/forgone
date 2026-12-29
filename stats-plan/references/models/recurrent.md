# Repeated events

**Use when** the same event can happen more than once: hospital admissions, seizures, equipment failures. Analyzing only the first throws data away.

| Question | Use |
|---|---|
| How many events per person-year? | `count` with an offset. Simple, and often enough |
| Does the exposure change the event rate over time? | Andersen-Gill: a Cox model with one row per interval and robust errors |
| Does the effect differ for first and later events? | Stratify by event number (PWP). Hard to interpret as an overall effect |
| How much **time** is spent in hospital, with returns and deaths? | `multi-state` |
| Event stops when the person dies | Report death alongside, or a joint model (R `reReg`, `frailtypack`) |

| Assumption | Check | If it fails |
|---|---|---|
| Risk set correct: intervals don't overlap, and time in hospital isn't at risk | Check the rows per person | Rebuild the intervals |
| Correlation within person | Handled by robust errors, clustered on person | Always use them |
| Follow-up ending is unrelated to event rate | Argue, death above all | Report both events |
| Proportional effect | `diagnose.py cox` with `--entry` and `--id` | Separate periods |

**Code:** `code/LANGUAGE/recurrent`

**Traps**
- **Hiding the event column doesn't hide the outcome:** each event starts a new row, so rows per person is the event count. Before the lock, count rows for everyone together, never by group
- To check for a steady effect, split follow-up at one or two planned times and compare the ratios
- Ordinary standard errors here are too small, sometimes badly
- Adjusting for the number of earlier events removes part of the effect you want
- Repeated records of one event (transfers) aren't new events. Define a gap in the plan
