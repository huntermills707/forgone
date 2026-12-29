---
name: analysis-spec
description: Spec-driven statistical analysis of existing data. The plan is the spec, committed before the outcome is examined, and every later change is recorded with what had already been seen. Use when someone wants a statistical analysis plan, a hypothesis tested or an effect estimated, asks which test or model to use, wants to preregister or amend a plan, or wants a report checked against its plan. For inference, not prediction, and not for quick charts or summaries.
---

# Analysis spec

`plan.md` is the spec. Analysis follows it, and changes go through it first. What matters is that a reader can see what was planned, what changed, and **what had been seen by then**.

Scale this to the stakes. A quick look needs no plan. A claim someone will act on does.

## Loop

1. **Look** at the data: structure, missingness, duplicates, impossible values, each column on its own. Don't relate the outcome to the exposure or any predictor yet: once seen, it can't be unseen.
2. **Plan.** Settle with the user what they are really asking (describe, associate or cause), then write `plan.md`. If the data can't answer it, say so and stop: that is a finished analysis.
3. **Test the method** on fake data with a known effect, using the code that will run on the real data. One large dataset catches flipped signs and wrong reference groups. For small samples, bootstraps, multi-step or unusual methods, simulate many, with and without an effect, and check bias and interval coverage.
4. **Lock.** Get the user's approval, then commit and tag `plan-v1`. If they asked you to work alone, list in the plan the choices you made for them.
5. **Run** the plan. Record every fit that uses the outcome in `results.csv`, including failed and unplanned ones: plan id, commit, n, estimate, interval, p, note. Check assumptions by plot and by size of departure, not by p-value alone.
6. **Report** each planned question first: estimate, interval, what it means in practice. Then everything else that was run, labeled exploratory, and every amendment. Reread the report against the plan, `results.csv` and the git log.

## Plan

Only what this analysis needs. Give items short ids (Q1, M1) so results can cite them.

- **Question:** who, what against what, which outcome and when, which summary measure. Smallest effect that matters. Confirmatory or exploratory
- **Already known** about these data, by anyone
- **Data:** sources, who is included, time zero, how key variables are built and when they'd be wrong
- **Model:** the primary one per question, why, what it adjusts for and why, how the interval is made, how missing data are handled
- **Checks,** and what you'll do if each fails. A fallback planned now costs nothing later
- **Sensitivity:** aimed at the biggest doubt
- **Multiplicity:** which tests count together. Default to Holm across confirmatory tests, counting planned ones that weren't run

## Changing the plan

Edit `plan.md`, add an entry under `## Amendments` (what, why, what had been seen), commit, and tag the next version. Then rerun.

| When it changed | The result is |
|---|---|
| Before the outcome was related to anything | Still confirmatory |
| After, for a mistake that is wrong whatever the result | Corrected. Show old and new |
| After, repairing the model's form because a check failed, same question | Still the answer. Show both, and say the interval understates the uncertainty |
| After, for any other reason | Exploratory |

In OpenSpec projects, make each amendment a change proposal.

## Ground rules

- Look up functions and defaults in the current docs for the installed version. Set anything that affects the number explicitly, and save package versions with the results.
- Choose the model by the question and how the data arose, never by comparing effects or p-values.
- Ask the user about the question, the adjustment set, exclusions, and anything that makes a confirmatory result exploratory.
- No git? Offer `git init`. Otherwise keep dated copies of the plan.

Before writing the plan, read the sections of [references/traps.md](references/traps.md) that apply.
