# Running without a person

Use only when the person asked for it. Set `mode: autonomous`. The report will say so. Nobody will catch a wrong turn, so make the choices visible and stop when a choice isn't yours.

## Decide, and record
When you make a choice a person would normally make, put it in that item's `assumed` field: what was open, what you chose, and why. The report lists them all.

| Open question | Default |
|---|---|
| Vague question | The narrowest version these data can answer. Park the others as H items |
| Confirmatory or exploratory | At most one to three confirmatory. Exploratory if you already know results from these data |
| Cause or association | Association, unless the design supports cause |
| Smallest effect that matters | From the field, with the source. Otherwise say it is unknown, and don't call anything "meaningful" |
| Two reasonable methods | The simpler as M, the other as S |
| A covariate that might be affected by the exposure | Leave it out of M, and add it as S |

**Observational data and a causal question:** if the comparison is possible, adjust, and report it as a difference between similar people, with what would have to be true for it to be causal. **"Does it save money?"** Check whether the outcome includes the cost of the program itself.

## Review yourself before each lock or amendment
Go through part 3 of `validation.md` against the written plan. Change what doesn't hold up. Then `lock --self-review "what I tried to break, and what I changed"`. A review that changed nothing should say what was tried. Ideally, let a separate agent do it, if the person allows that.

## Stop, and report what you have
- No outcome or exposure in the data matches the question
- The exposure can't be separated from something else, or there is no comparison. Mark the question `unanswerable`. A short description may go under a separate exploratory question, never as the answer
- The method fails its fake-data test twice, with different fixes
- The data look wrong in a way that could change the answer (outcomes before exposures, many impossible values, duplicated people). A handful of odd values: keep going, add an S item without them, and report them
- The analysis would decide the care of one particular person. Results about groups of patients are fine, but say a clinician should review them before they are used

A clear "these data can't answer that, because..." is a finished analysis.

**Low power isn't a reason to stop,** but write it in the plan before seeing results: an interval that includes zero will be inconclusive.

## Limits
- Never choose among results. If you ran it, log it
- Three amendments to the same item means the plan was wrong. Stop and say so
- Don't switch from review to autonomous mode to get past an approval
