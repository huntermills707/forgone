# From data and ideas to a plan

Work through this with the person. Most of it is conversation, not code.

## 1. What kind of question is it?

| Kind | Example | Consequence |
|---|---|---|
| Describe | How common is readmission? | Few assumptions. Adjustment is rarely needed |
| Associate | Who is readmitted more often? | Adjust only for what sharpens the comparison. No causal words |
| Cause | Does the program reduce readmission? | Draw what causes what first. That decides the adjustment, not the data |
| Predict | Who will be readmitted? | Not covered here |

People often ask one and mean another. Settle this first.

These are existing data, collected before the question was asked. So also settle: who already knows results from them (`prior_knowledge`), why each record exists, and what was never recorded.

## 2. Generate hypotheses, and keep all of them
Sources, strongest first: theory or mechanism, earlier studies, how the data came about, patterns in these data.

For each idea write an H item: the **claim** (what we would see if true), the **why**, and the **rival** (the most likely other explanation, and what would tell them apart). An idea with no rival hasn't been thought through. An idea no result could contradict isn't a hypothesis.

Offer 3 to 6 candidates, including ones the person didn't mention. Useful prompts: What if the effect ran the other way? Who would it not work for? What else changed at the same time? What would a skeptic say?

Then the person picks. One to three become confirmatory questions. Record the rest as parked, with the reason. The report lists them.

**Ideas from these data need care.** Testing a pattern on the rows that suggested it is circular. Options:
- **Exploration split:** set `explore_share: 0.3` and `split_by: person_id` in the plan header, explore with `sp.load("D1", part="explore")`, and confirm on the rest. Costs power. Sensible with a few hundred units or more
- **Label it exploratory** and wait for new data. Better for small data
- Looking at predictors, missingness and the overall outcome distribution doesn't use up anything

## 3. What can these data answer?
For each candidate: is the exposure measured before the outcome? Is there a fair comparison group? Are there enough units or events for the smallest effect worth caring about (simulate if unsure)? If no, park it now.

## 4. Choose steps, not a pipeline
Include a step only if this analysis needs it.

| Step | Needed when |
|---|---|
| Target trial, cause arrows, variable definitions (V) | The question is about an effect, and nobody was randomized |
| Eligibility rules (E) and counts | Not every record belongs in the study |
| Preprocessing (P) | A choice is involved: joins, time zero, derived variables, cut points |
| Missing-data handling (I) | Something is missing. Often complete cases are fine: see `missing.md` |
| Post-processing (M's `postprocess`) | The answer isn't a coefficient: a risk difference, a contrast, a prediction |
| Uncertainty (M's `uncertainty`) | The model's own errors don't cover it: clusters, bootstrap, several steps |
| Fake-data test | The method is a chain of steps, unusual, or the sample is small: `validation.md` |
| Assumption checks (C) | Almost always. Some assumptions can only be argued (M's `argued`) |
| Sensitivity (S) | A specific doubt could change the answer |

For an effect from existing records, design the study next: `design.md`. Then choose the model class: `choose-model.md`.
