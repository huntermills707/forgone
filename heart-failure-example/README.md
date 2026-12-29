# Example: does a newer heart failure drug help patients live longer?

**The patients are simulated.** No real people or drugs are involved, so don't use the result for anything medical.

A Claude agent was given the data, the `analysis-spec` skill and that one question. It worked alone, without being told that the data were simulated or that the skill was being tested. Everything here except this file and `simulation/` is its work, unedited.

## Read it in this order
1. [`plan.md`](plan.md): the question, the model, and seven checks with what counts as failing. Committed before any survival comparison
2. [`validation.md`](validation.md): what each plot showed, and the verdicts. See C6
3. [`report.md`](report.md): the answer
4. `results.csv`: every fit, with the commit it came from

## What happened
The usual summary, one hazard ratio, came out at 0.99. That looks like "no difference", but its check failed: the plot shows the drug's effect changing over time.

![The log hazard ratio climbs over time](figures/c6.png)

The plan had foreseen this and used average months lived as its main answer. So this run used planned fallbacks, and needed no amendment.

## Against the truth
The effect and the data's flaws were drawn at random, and opened only after the report was finished.

| | Truth | Report |
|---|---|---|
| Months gained over 3 years | -0.25 | +1.1 (-1.5 to +3.7), inconclusive |
| Death rate on B relative to A | 0.45 for 6 months, then 1.35 | 0.70 in year one, 1.22 after |
| Effect of age | A straight line | A test hinted at a curve (p = 0.03), judged small |

## Good to know
- The agent used the version of the skill at commit `48ebca8`. Six clarifications have been added since, from its feedback
- Commit ids in the files refer to the study's own repository: `8cfa5c2` plan, `36a47dd` code and fits, `6ff826c` checks, `7dc5ca9` fallbacks, `9f98930` report
- To run it again: copy the folder out, commit it in a git repository of its own (the code records the commit), install `requirements.lock`, then `python fit.py`, `check.py`, `finish.py`, `write.py`
