---
name: stats-plan
description: Plan, validate, run and report a statistical analysis of existing (retrospective) data in Python, R, Julia, Stata, SAS or another language, with a person approving each step or autonomously, from a locked, versioned plan with every change justified. Helps turn data and ideas into testable hypotheses, and choose a model class (linear, logistic, count, ordinal, GEE, mixed, survival, competing risks, repeated events, multi-state, time series, causal designs, time-varying treatment, double machine learning, Bayesian, meta-analysis), plus bootstrapping. Use when someone asks which test or model to use, wants a statistical analysis plan, a study analysis or a hypothesis tested properly, or wants to preregister, amend a plan, handle a missing or sparse data source, separate confirmatory from exploratory results, control repeated testing, or check a report against its plan. Also use in any project that contains plan.md and tools/statplan.py. For inference, not predictive modeling. Not for a quick one-off chart or summary statistic.
---

# Stats plan

The plan is the source of truth. It will change, and that is fine: the aim is to make each change visible, with its reason and **what had already been seen**. A change made before the outcome is opened is free. The same change made after is a new, exploratory analysis, apart from two narrow exceptions (`amendments.md`).

## First

**Look at the data first.** Run `python scripts/statplan.py qa FILE`: does it look the part, what is missing, are any values mixed? It shows the first rows, types, hidden missing codes, mixed formats, duplicates, and columns that can't be told apart. Look further by hand if something seems off. This is ordinary QA, outcome column included, and **needs no disclosure**.

**What waits until the plan is locked is comparing the outcome between groups,** or relating it to a predictor: that is what could steer the plan. Ask the person about anything that looks wrong, or in autonomous mode decide and note it in the plan.

- **Existing project** (has `plan.md` and `tools/`): run `python tools/statplan.py status`, and continue from there.
- **New project:** run `python scripts/statplan.py init DIR --language python` (or `r`, `julia`, `stata`, `sas`, any other) from this skill's folder. Ask which language if it isn't clear. Add `--openspec` if the project uses OpenSpec. Then work inside DIR.
- **"Logs are in format 1":** the project is older than these tools. Run `python scripts/statplan.py upgrade DIR` from this skill's folder. It keeps a backup.
- **Goal is prediction**, not understanding an effect: this skill doesn't cover it. Leakage and test-set handling need different rules. Say so.
- **Designing a new study** (sample size, randomization): not covered yet. Say so.
- **Quick look, no claims to defend:** skip the machinery. Offer it if the result will be reported.

## Files

| File | Purpose |
|---|---|
| `plan.md` | Current plan. Items have ids: H hypothesis, Q question, D data, V variable definition, E eligibility, P preprocessing, I missing data, M model, C check, B fallback if a check fails, S sensitivity |
| `amendments.md` | Every change since the lock, written by the script |
| `models.csv` | Every fit (F), exploration fit (X), fake-data test (T, and N with no effect), swap test (W) and assumption check (K) |
| `notebooks/*.qmd` | Only the ones this analysis needs. Each holds plots, decisions and results that cite plan ids |
| `src/` | Reusable code: cleaning, simulation, slow fits |

## Good faith

This skill assumes good faith, from people and agents. It can't stop anyone who wants to cheat, and doesn't try to. It makes the honest path the easy one: the reasons, counts and changes a reviewer will ask for are written down as you go. A refusal from the script is a reminder, not an accusation. **Starting over is fine:** delete the project and begin again. If results from the old one are known, one line in `prior_knowledge` says so.

## The loop

**plan → validate → execute → amend and validate again, if needed → report**

1. **Plan** (`plan.md`). As simple or complex as the question. A model item can describe a whole chain: `prepare` → `formula` → `postprocess` → `uncertainty`. Leave out what isn't needed.
2. **Validate** before opening the outcome: `statplan.py validate`. Is the plan complete, has each method been shown to work, and is it the right analysis? A standard model needs a reason and a quick swap test, which catches flipped signs. Double ML and treatment over time need a full fake-data test. Sensitivity analyses and fallbacks are validated too, often by "same as M1" with a reason.
3. **Lock**, then **execute**. Log every fit.
   **Check each fitted model:** read the plot, then the numbers, and log both (`checks.md`). If an assumption fails, repair the model's form. A repair is noted, but isn't another test. If the plan has a fallback (B) for it, no amendment is needed.
4. **Amend** when something has to change. If that changes a method, its validation is out of date, and the script won't log a fit until it is validated again.
5. **Report** from the logs. Done when `check --final` shows 0 problems and the project renders cleanly. That means the records, data and code agree with each other, not that the analysis is right.

## Who decides

| `mode` | Who signs off | How |
|---|---|---|
| `review` (default) | The person, on the first plan and every amendment | Show the plan and the validation result, wait for a yes, then `--approved-by "name"`. Never fill in a name without it |
| `autonomous` | The agent, only if the person asked for no involvement | `--self-review "..."`, choices recorded in `assumed`, and stop rules: load `autonomous.md` first |

## Guides

There is no fixed pipeline: include a step because this analysis needs it, and give a reason if a reviewer would miss one. Load only what the current step needs, from `references/`. For most plans that is `plan.md`, `choose-model.md`, one model guide with its code, `settings.md` and `validation.md`.

| When | Guide | Notebook |
|---|---|---|
| The question is vague, or ideas are wanted | `formulate.md` | `add hypotheses` |
| An effect, from existing records: target trial, what variables mean, what to adjust for | `design.md` | |
| Treatment decided more than once, switching, stopping, starting late | `models/time-varying.md`, `models/treatment-switching.md` | |
| Who is in the study: rules, counts, baseline table | `cohort.md` | `add cohort` |
| Choosing a model | `choose-model.md`, then one file in `models/`, and its code in `code/python/` or `code/r/` | |
| Writing the plan | `plan.md` | |
| The answer isn't a coefficient: marginal effects, contrasts | `postprocessing.md` | |
| The interval needs care: clusters, bootstrap, several steps | `uncertainty.md` | |
| Writing code: settings, defaults, direction of effects | `settings.md`, then `code/LANGUAGE/pitfalls.md` once | |
| Validating, before the outcome and after method changes | `validation.md` | `add simulation` |
| Comparing the data with the plan | `eda.md` | `01-explore` (always there) |
| Joins, time zero, derived variables, cut points | `preprocessing.md` | `add preprocessing` |
| Anything is missing. Often the answer is "drop those rows, because..." | `missing.md` | `add missing`, only if doing more than that |
| Not Python or R | `languages.md` | |
| Fitting and logging | `modeling.md` | `add models` |
| Checking assumptions: plots, numbers, repairs | `checks.md`, then the plot's guide in `plots/` | `add checks` |
| What would it take to be wrong? E-values, misrecorded outcomes, negative controls | `bias.md` | |
| "For whom does it work?" | `subgroups.md` | |
| Something has to change | `amendments.md` | |
| Reporting | `report.md` | `99-report` (always there) |

`add` means `python tools/statplan.py add STEP`. A small analysis can put models and checks in one notebook.

Before locking you may look at predictors, missingness, `sp.outcome_shape()` and the exploration part, but not the outcome.

## Languages

Ideas are in the guides, code is in `code/LANGUAGE/`, and the rules are in one script that every language calls. Guides write calls the Python way: in R, `sp.log_fit()` is `sp_log_fit()`, same arguments. Code was tested in both against the same simulated data. **Julia, Stata, SAS and any other language** use the same script: read `languages.md`. There is no model code for them, and the Stata and SAS clients have never been run in Stata or SAS. Say so.

## Rules

1. **After QA, read data in the project with `sp.load()`.** Fill in `outcome` and D1 in the plan first, or `load` can't know what to hide. Outcome values stay hidden unless `outcome=True`, which needs a locked plan and a reason. The exception is `part="explore"`, if the plan sets one aside.
2. **Log every fit on real data, including the ones that didn't work.** Use `log_fit(None, question=...)` for anything unplanned.
3. **If the plan is wrong, stop.** Edit `plan.md`, run `amend`, then carry on. Don't quietly work around it.
4. **Never edit `models.csv`, `amendments.md` or `.statplan/` by hand,** and never pick an amendment type to get a better status.
5. **Decisions that belong to the person, in review mode:** which hypotheses to test, the estimand, the adjustment variables, exclusions, and any change that turns a confirmatory question exploratory. Propose with a reason, then ask.
6. **Errors from the script are the process working.** Fix the cause. Don't bypass them.

7. **Look up defaults, don't recall them.** Set every choice that affects the number explicitly, and record it in `settings`.
8. **Choose a model by the question and the data structure,** never by fitting several and keeping the one with the best p-value.

## Rendering

`quarto render` in the project folder runs everything top to bottom and builds the review site in `_site/`. Only a clean render counts as the result, and changing data, plan, `src/`, notebook code or tools calls for a new one. Re-rendering doesn't add duplicate log entries, provided random seeds are fixed. Quarto installs with `pip install quarto-cli`.
