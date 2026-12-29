# Analysis plan: Do people starting drug A fall more than people starting drug B?

- track: inference
- outcome: fall
- alpha: 0.05
- language: python
- mode: autonomous
- prior_knowledge: nothing

The data are simulated, for illustration.

## Questions

### Q1: Does starting drug A, instead of drug B, raise the risk of a first fall within a year?
- role: confirmatory
- family: main
- estimand: hazard ratio for the first recorded fall within 365 days, starting A against starting B, among people aged 60 or older starting either
- why: both drugs treat the same problem, so a clear difference would change which one to try first
- exposure: drug_a
- outcome_variable: fall
- threshold: 1.10
- assumed: a one-year window, and 10% as the smallest difference worth acting on

## Target trial

| | The ideal trial | What these data allow |
|---|---|---|
| Eligible | 60 or older, never used either drug, no recent fall | The same, using a year of records before the start |
| Compared | Start A, or start B | First prescription ever is A, or B |
| Assigned | By lottery | By the doctor. Age, sex and three conditions are recorded. Frailty isn't |
| Start | Day of assignment | Day of the first prescription |
| Follow-up | One year | One year, or the end of the records |
| Outcome | Every fall, asked for in the same way | Only falls that led to a coded visit |
| Contrast | As assigned | As started, whatever happened later |

## What causes what

- age, frailty* -> drug_a
- diabetes, osteoporosis -> drug_a
- age, frailty*, female, diabetes, osteoporosis -> fall
- age, frailty* -> diabetes
- age, female -> osteoporosis
- age -> hypertension
- drug_a -> fall

## Data

### D1: Patients
- file: data/patients.csv
- planned: one row per person, with birth year, sex and the dates their records cover
- fallback: none needed, the file is complete

### D2: Prescriptions
- file: data/prescriptions.csv
- planned: every prescription of drug A or B, with its date
- fallback: none

### D3: Diagnoses
- file: data/diagnoses.csv
- hides: code = W19, W18
- planned: every coded diagnosis, with its date. Falls are W18 and W19
- fallback: none

## Variable definitions

### V1: Diabetes
- means: has diabetes at the start
- built_from: at least one E11 code before the start
- wrong_when: missed if never coded, which should be equally likely in both groups

### V2: Fall
- means: any fall
- built_from: first W18 or W19 code after the start
- wrong_when: falls without a visit are missed, more often mild ones. People seen more often have more falls recorded

## Eligibility

### E1: Age
- rule: aged 60 or older at the start
- why: the question is about older people

### E2: History
- rule: at least 365 days of records before the start
- why: needed to know that they are new to both drugs, and which conditions they have

### E3: One drug
- rule: not both drugs on the first day
- why: they can't be placed in a group

### E4: No recent fall
- rule: no W18 or W19 code in the 365 days before the start
- why: the question is about a first fall. It needs the outcome codes, so it is applied after the lock

## Missing data

### I1: None as blanks
- applies_to: all
- assumption: no blanks. A condition without a code counts as absent, see V1
- method: none needed
- why: nothing is blank

## Models

### M1: Time to first fall
- question: Q1
- class: cox
- formula: Cox: time to first fall ~ drug_a + age + female + diabetes + osteoporosis + hypertension
- adjusts_for: age, female, diabetes, osteoporosis, hypertension
- why: follow-up differs between people, and the covariates are the recorded causes of the choice of drug
- settings: lifelines 0.30.3 CoxPHFitter, ties by Efron, model-based standard errors, event = fall code. Log hazard ratio, drug A (1) vs drug B (0); above 0 = falls sooner on A
- validation: argued: a standard Cox model with several hundred events and six coefficients
- rejected: logistic regression at one year ignores people whose records end early
- argued: time zero is the first prescription for everyone, and the drug is known that day. Censoring is the end of the records, unrelated to falls as far as is known

## Checks

### C1: Proportional hazards
- model: M1
- assumption: proportional hazards for the drug
- plot: schoenfeld
- numbers: change in the log hazard ratio over the year, against noise
- if_fails: report the hazard ratio for the first and last six months as S items

### C2: Shape for age
- model: M1
- assumption: functional form, a straight line for age
- plot: martingale
- numbers: departure from a straight line, against noise
- if_fails: spline for age

## Sensitivity

### S1: Negative control outcome
- question: Q1
- change: M1 with ear wax (H61) as the outcome
- why: neither drug can cause it, but frail people see doctors more. A clear difference would show hidden bias

### S2: No adjustment
- question: Q1
- change: M1 without covariates
- why: shows how much the recorded causes matter

### S3: Stricter fall definition
- question: Q1
- change: only code W19
- why: tests whether the answer depends on V2
