# Amend

Change the plan first, then the code. Four things lead here:

| Prompted by | Example |
|---|---|
| **A failed check** without a planned fallback | Residuals bend with age |
| **The data** aren't what was planned | Monthly readings, not weekly |
| **A mistake** | Wrong units, a bad join |
| **The results** | An unexpected subgroup |

1. Edit the affected items in `plan.md`.
2. Add an entry under *Amendments*: what changed, what prompted it (for a failed check, its id and figure), **what had been seen by then,** why, with numbers, and the status.
3. Show the person and wait for a yes, unless they asked you to work alone. Commit **before** refitting.
4. Run again everything that depends on the change, and **validate the new model.** Keep the old result and verdict beside the new ones. A repaired model keeps its id and gains the amendment's: M1 becomes M1-A1.

## Status

| Situation | The result is |
|---|---|
| The outcome hadn't been related to anything, or a planned fallback was used by its rule | As planned |
| A check failed, and only the model's form changed: same question, data, exclusions and measure | **Repaired.** Still the answer, and not an extra test. But the form was chosen from these data, so the real uncertainty is larger than the interval shows. Report both |
| A mistake that would be wrong whatever the result | **Corrected.** Report both |
| Anything else after the outcome or results were seen, including a new adjustment variable, exclusion or outcome measure | **Exploratory** |

- Choose a repair from the diagnostics, and commit its form before looking at what it does to the effect. Trying forms until p < 0.05 is repeated testing
- If you would have left it alone had the result looked good, it wasn't a mistake
- After two repairs of the same model, step back: it is probably the wrong model, not the wrong form
- If a repair changes the conclusion, that is a finding. Say it early in the report
- Failures you can foresee belong in the plan as fallbacks. Those cost nothing later
