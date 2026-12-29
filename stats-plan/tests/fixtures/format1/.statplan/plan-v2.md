# Analysis plan: Coaching and blood pressure

- track: inference
- outcome: sbp6
- alpha: 0.05
- language: python
- mode: review
- prior_knowledge: nothing

## Questions

### Q1: Does coaching lower blood pressure?
- role: confirmatory
- family: primary
- estimand: adults in the clinic, coached against not, mean difference in pressure at six months
- why: 3 points or more would matter
- threshold: -3

## Data

### D1: Clinic file
- file: data/clinic.csv
- planned: 400 rows, one per person
- fallback: complete cases

## Missing data

### I1: Nothing expected
- applies_to: all
- assumption: none missing
- method: none needed
- why: complete records

## Models

### M1: Linear model
- question: Q1
- class: linear
- formula: sbp6 ~ coach + spline(sbp0)
- adjusts_for: sbp0
- why: strong baseline predictor
- settings: statsmodels 0.15.0 ols(), model-based standard errors, coached minus not
- validation: argued: a standard linear model with four hundred independent people and a spline
- rejected: a t-test ignores the baseline
- argued: independent people; normal residuals matter little at this size; linear shape checked

## Checks

### C1: Equal spread
- model: M1
- assumption: equal spread, functional form, influence
- plot: residuals-fitted
- numbers: change in spread across fitted values
- if_fails: use B1

## Fallbacks

### B1: Robust errors
- model: M1
- change: the same line with errors that allow uneven spread
- why: uneven spread makes the usual errors wrong
- uncertainty: HC3
- validation: same as M1: identical code and estimate, only the standard error formula differs

## Sensitivity

### S1: No baseline
- question: Q1
- model: M1
- change: leave out the baseline pressure
- formula: sbp6 ~ coach
- why: shows how much the adjustment matters
- validation: same as M1: identical function with one covariate fewer
