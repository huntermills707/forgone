# Writing the plan

If the question isn't settled, start with `formulate.md`. To choose the model class, use `choose-model.md`. Interview the person, then draft. Ask at most a few questions at a time, most important first.

0. **An effect, from existing records?** Start with `design.md`: the trial you wish you could run, what the variables mean, and what to adjust for.
1. **Question and estimand (Q).** Who, what against what, which outcome and when, which summary. "Is X related to Y" is not enough. Ask for the smallest effect worth acting on. If it is a number, put it in the question's `threshold` field, on the scale of the results table (`0.85` for a ratio, `-5` for points). The report then says whether the whole interval clears it, and the fake-data test says how often it would.
2. **Confirmatory, exploratory or unanswerable.** If the data can't answer the question (the exposure always goes together with something else, or there is no comparison), set `role: unanswerable` and say why. A description of the data can be a separate exploratory question. Confirmatory means the answer will be claimed. Keep these few: each one in a family raises the bar for the others (Holm). Put questions that support one overall claim in the same `family`. The script can't tell whether related claims were put in separate families to make the bar lower, so say why if a reviewer would wonder. If the answer will be an estimate and its interval, with no claim of significance (always for Bayesian models), add `inference: estimation`: no p-value, and it isn't in the Holm count.
3. **Data (D).** What each source should contain, how often, and how much could be missing. Always fill in `fallback`. A fallback planned now costs nothing later.
4. **Eligibility (E).** Rules based only on what was known at the start of follow-up: `cohort.md`.
5. **Preprocessing (P).** Only steps with a real choice in them: `preprocessing.md`.
6. **Missing data (I).** The assumed reason, then the method. Complete cases are often right: `missing.md`.
7. **Models (M).** The `class`, why it fits the question and the data structure, and which classes were `rejected`. One primary model per confirmatory question. Alternatives go in S, not in extra M items.
8. **The whole chain (M).** Only fill in what applies: `prepare`, `postprocess` (`postprocessing.md`) and `uncertainty` (`uncertainty.md`). Then `settings`: `settings.md`, and `validation`: `validation.md`.
9. **Checks (C).** `statplan.py models CLASS` lists what each class must deal with. Cover each with a C item, or argue it in M's `argued`. Each C names the `plot` to read and the `numbers` beside it, and what happens if it fails. **Plan the likely ones as fallbacks (B):** `if_fails: use B1`, and B1 says what changes. That needs no amendment later, and the answer keeps its full weight.
10. **Sensitivity (S).** Aim at the biggest doubt, not the easiest variation. An S item starts from its `model`, and states only what differs. It needs a `validation` like any model: `same as M1: reason` is often enough.

Not every analysis needs P, I, S or a fake-data test. Leave out what isn't needed, and say why when a reviewer would wonder.

## Leakage has inference versions. Look for these
- **Adjusting for something the exposure affects** (a mediator, or anything measured after it starts). Ask when each covariate was measured.
- **Adjusting for a common effect** of exposure and outcome (a collider), including selecting the sample on one.
- **Groups defined by the future,** such as "completed the program". People must survive or stay to qualify (immortal time bias).
- **Machine learning inside an effect estimate** (double ML, learned weights). Predictions must come from data that didn't include that row, with whole people or sites in one fold.
- **Choosing the model and testing it on the same data.** Fix the model now, or split the data and say so.

If the person can't say why a variable is adjusted for, leave it out of M1 and offer it as a sensitivity item.

**Treatment decided more than once** (doses, staying on a drug), or people who switch: read `models/time-varying.md` before writing the question.

Finish: `python tools/statplan.py validate`, show the person the plan, and after they agree, `lock --approved-by "name"`. In autonomous mode, see `autonomous.md`. Commit to git at this point if the project uses it, so the timing can be verified independently.
