# Review the plan before running it

Diagnostic plots show whether a model fits. They can't show that it is the wrong analysis. Try to break the plan, as a hostile reviewer would, and change what doesn't hold up. A fresh agent does this better, if the person allows one.

- **The question.** Does the reported number answer it, in units someone can act on?
- **Timing.** When was each covariate measured? Could the exposure have affected it?
- **Selection.** Who had to survive, stay or be recorded to be in the data?
- **Rivals.** What else could produce this result, and would the plan notice?
- **Circularity.** Does anything learn from the outcome and then get tested on it: variable selection, cut points, tuning?
- **Fragility.** Which single choice, made differently, would most likely change the answer? Is it a sensitivity analysis?
- **Precision.** If the result is null, will the interval be narrow enough to mean something?
- **Checks.** Does every assumption have a check or an argument? For each check, what would failing look like, and what happens then? Could it fail at all? Would a correct model pass at this n? With 30 rows, a limit of 0.5 SD on a residual smoother fails most correct models, so take limits from the plot's guide: its *large*, and beyond its noise limit. Totals by a group that is already in the model always match.

Note in the plan what the review changed, or what it tried if nothing changed.

## Several tests
Decide now which confirmatory tests support the same claim. Correct across them (Holm is a good default), **counting every planned test, including any that is never run.** Sensitivity analyses, fallbacks and repairs answer the same question again, so they don't count. Exploratory results aren't corrected, and don't confirm anything. Questions answered by an estimate and its interval, with no claim of significance, need no correction.
