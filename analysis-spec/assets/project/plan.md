# Analysis plan: TODO short title

- track: inference
- outcome: TODO_column_name
<!-- Every outcome column, spelled exactly as in the data files, so it can be hidden. If your code builds the outcome, also list the columns it is built from, and add:
- outcome_built: its_name
-->
- alpha: 0.05
- language: python
- mode: TODO review (a person approves the plan) or autonomous
- prior_knowledge: TODO results already known from these data, by anyone. Checking the file for quality doesn't count
<!-- Optional, only to generate hypotheses from these data. Set before looking:
- explore_share: 0.3
- split_by: person_id
-->

<!-- Items are "### M1: title" followed by "- field: value" lines. Keep the ids: the logs, notebooks and report refer to them. Only Q, D and M are always needed. Delete the rest, or say why a step isn't needed. -->

## Hypotheses considered
<!-- Optional. Every idea considered, including the ones not tested. -->

### H1: TODO idea
- claim: TODO if true, what we would see
- why: TODO the mechanism or earlier evidence
- rival: TODO the most likely other explanation, and what would tell them apart
- source: TODO theory, earlier study, or exploration part
- decision: TODO tested as Q1, or parked because

## Questions

### Q1: TODO the question in one sentence
- role: confirmatory
- from: H1
- family: primary
- estimand: TODO who, which exposure or treatment against what, which outcome measured when, and which summary (mean difference, hazard ratio)
- why: TODO why it matters, and the smallest effect worth caring about
- exposure: TODO optional, its name in the arrows below. If it is decided more than once: drug0, drug1
- outcome_variable: TODO optional, its name in the arrows below
- inference: test
- threshold: TODO optional, the smallest effect worth acting on, as a number on the results table's scale (0.85, -5)
- assumed: TODO autonomous mode only, what a person would normally decide here and what you chose

## Data

### D1: TODO source
- file: data/TODO.csv
- hides: TODO optional, for outcomes that are rows, such as code = W19
- planned: TODO rows, dates, how often it is measured, expected missingness
- fallback: TODO what you will do if it is missing or sparser than planned

## Target trial
<!-- Optional: for an effect, when nobody was randomized. See references/design.md. -->

| | The ideal trial | What these data allow |
|---|---|---|
| Eligible | TODO | TODO |
| Compared | TODO | TODO |
| Assigned | By lottery | TODO |
| Start | TODO | TODO |
| Follow-up | TODO | TODO |
| Outcome | TODO | TODO |

## What causes what
<!-- Optional. One arrow per line. A star means it isn't in the data. Check with `statplan.py causes`:
age, frailty* -> drug
age, frailty* -> fall
drug -> fall
-->

## Variable definitions
<!-- Optional. For the exposure, the outcome and the main confounders, if built from records. -->

### V1: TODO variable
- means: TODO what it should stand for
- built_from: TODO codes, dates, rules, or "not documented"
- wrong_when: TODO when it would be wrong, and whether equally in both groups

## Eligibility
<!-- Only what was known at the start of follow-up. -->

### E1: TODO rule
- rule: TODO
- why: TODO

## Preprocessing
<!-- Only steps that involve a choice: joins, time zero, derived variables, cut points, transformations. -->

### P1: TODO step
- step: TODO
- why: TODO

## Missing data
<!-- One item is enough. "None expected" and "complete cases, because..." are valid. -->

### I1: TODO variables
- applies_to: TODO
- assumption: TODO why values are missing, and why the method is reasonable for that
- method: TODO none needed, complete cases, imputation or weighting
- why: TODO

## Models

### M1: TODO primary model
- question: Q1
- class: TODO run `statplan.py models`
- formula: TODO
- adjusts_for: TODO optional, names from the arrows, separated by commas. For several decisions: drug0: pain0; drug1: pain0, pain1
- prepare: TODO optional, steps specific to this model that aren't P or I items
- postprocess: TODO optional, how the fit becomes the reported number (average risk difference, prediction at fixed values)
- uncertainty: TODO optional, if not the model's own standard errors (clustered, bootstrap by person with 1,000 samples)
- why: TODO including why each adjustment variable is there, and that none is affected by the exposure
- settings: TODO package and version, function, and every choice that affects the number, looked up in the installed documentation (`statplan.py models CLASS` lists them)
- validation: TODO simulation, or argued: why this standard method can be trusted with these data
- rejected: TODO other model classes considered and why not
- argued: TODO assumptions that follow from the design and can't be checked, with the reason

## Checks

### C1: TODO assumption
- model: M1
- assumption: TODO
- plot: TODO a guide in references/plots, or "not used: why"
- numbers: TODO the measurement or test, or "not used: why"
- if_fails: TODO "use B1", or the repair you expect. If the plot points to a different one, amend

## Fallbacks
<!-- Optional. What to do if a check fails, decided now. It starts from its model, and any field stated here (class, formula, settings, uncertainty) replaces the model's. The check's `if_fails` must name it. -->

### B1: TODO fallback
- model: M1
- change: TODO what is different
- why: TODO
- validation: TODO same as M1: why its test covers this too. Or argued: reason, with its own swap test. Or simulation

## Sensitivity

### S1: TODO alternative
- question: Q1
- model: M1
- change: TODO what is different from M1. If it is the class, formula, settings or uncertainty, add that field too
- why: TODO which doubt this addresses
- validation: TODO same as M1: why its test covers this too. Or argued: reason, with its own swap test. Or simulation
