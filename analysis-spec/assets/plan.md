# Plan: TITLE

Language and packages:
Already known about these data:

## Question
### Q1: the question in one sentence
- Estimand: who, what against what, which outcome and when, which summary
- Smallest effect that matters:
- Role: confirmatory | exploratory
- Tests that count together, and the correction:

## Data
### D1: source
- File, one row per what, who is included, time zero
- If the question is about an effect: the ideal trial against what these data allow (`design.md`)
- How the exposure, outcome and key covariates are built, and when they would be wrong
- Missing: what, why, and how it is handled (if any, read `missing.md` first)

## Model
### M1: primary model for Q1
- Formula or steps:
- Why this model, and what was rejected:
- Adjusts for, and why each:
- Interval from (clusters or a bootstrap: `uncertainty.md`):

## Checks
<!-- The acceptance criteria: one per assumption that matters. -->
### C1: assumption, for M1
- Plot, from references/plots:
- Numbers:
- Fails if (a limit for each number, beyond noise at this n):
- Then: use B1 | amend | report as a limitation

Argued, because no plot can show them (independence, no unmeasured confounding):

## Fallbacks
### B1: used if C1 fails
- What changes from M1, answering the same question:

## Sensitivity
### S1: the biggest doubt, and the analysis that addresses it

## Review
What was tried to break this plan, and what changed:

## Tasks
- [ ] Prepare data (D1)
- [ ] Try the code on fake data with a known effect (M1)
- [ ] Fit (M1)
- [ ] Validate (C1)
- [ ] Sensitivity (S1)
- [ ] Report (Q1)

## Amendments
<!-- ### A1: what changed (items, date)
- Prompted by: failed check C1 | data limitation | mistake | results
- Seen so far: predictors | outcome | results
- Why, with numbers:
- Status: as planned | repaired | corrected | exploratory -->
