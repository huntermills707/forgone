---
name: analysis-spec
description: Spec-driven design for statistical programming. Turn an idea into a plan, run it, validate the fitted models with diagnostic plots and tests, and amend the plan when an assumption fails. Use when someone wants a statistical analysis planned or carried out, a hypothesis tested, an effect estimated, a model chosen, model fit or assumptions checked, a diagnostic plot read, or an analysis plan written or amended. For inference, not predictive modeling, and not for a quick chart or summary.
---

# Analysis spec

The plan is the spec. Code implements it, validation tests it, and when validation fails the plan is amended before the code is.

```
idea → plan → execute → validate ──holds──→ report
         ↑                 │
         └───── amend ←──fails
```

Work out from the project which phase it is in, and continue there. If the person names a phase ("validate this model", "amend the plan"), do that one. Each works alone on an existing analysis, too.

| Phase | Do | Leaves | Read |
|---|---|---|---|
| **Idea** | Turn the question and the data into something testable. Check the data can answer it | A question, and the rival explanations | `idea.md`. For effects from observational data, `design.md` |
| **Plan** | Write the spec: question, data, model, **its assumptions, and how each will be checked** | `plan.md`, approved and committed | `choose-model.md`, then that model's guide in `models/` |
| **Execute** | Write and run code that does what the plan says | Code, fits, `results.csv` | `execute.md` |
| **Validate** | Draw and read the plots, run the tests, give a verdict on every assumption | `validation.md`, `figures/` | `validate.md`, then the guide in `plots/` for each plot |
| **Amend** | Change the plan because something failed or turned out different, then execute and validate again | An entry in `plan.md`, committed | `amend.md` |
| **Report** | Answer each question, with the evidence that the model can be believed | The report | below |

Guides are in `references/`. Load only what the current step needs. Others, when they apply: `missing.md`, `uncertainty.md` (clusters, bootstrap), `postprocessing.md` (the answer isn't a coefficient), `subgroups.md`, `bias.md`.

## Validation is the core

A fit isn't a result until its assumptions have been checked. For every check in the plan:

1. **Look at the plot.** Open the image, and say what it shows and where.
2. **Read the numbers** beside it: how large is the departure, and how large would noise be at this n?
3. **Decide:** holds, mild, serious or can't tell. Write it in `validation.md` with the figure.
4. **Act.** Serious means the planned fallback, or an amendment. Mild means saying what it does to the answer.

Never report from a p-value or a summary table alone, and never call a plot fine without opening it.

## Plan

Start from `assets/plan.md`, and leave out what this analysis doesn't need. Each model lists its assumptions as checks, with what would count as failing and what happens then. That makes them the spec's acceptance criteria. Items have short ids (Q1, M1, C1), so code, figures, results and amendments can point to them.

Show the person the plan and wait for a yes before running it. If they asked you to work alone, list the choices you made for them. Commit the plan before relating the outcome to anything: that is what separates a planned result from an exploratory one.

## Report

Answer each planned question first: estimate, interval, what it means in practice. Then the validation verdicts with the plots that decided them, what was amended and why, sensitivity results, and anything unplanned, labeled exploratory. A large p-value isn't "no effect": say what the interval rules out. Without a design that supports cause, write "associated with".

Finally, compare the report with `plan.md`, `results.csv` and `validation.md`. Every planned item is answered, or its absence explained.

## Throughout

- Choose and repair models by the question, the design and the diagnostics, never by which gives the better effect or p-value.
- Look up functions and defaults in the current documentation of the installed version, in whatever language the project uses.
- The person decides the question, the adjustment variables, exclusions, and changes that make a planned result exploratory.
- If the project uses OpenSpec, the plan is the spec and each amendment is a change.
