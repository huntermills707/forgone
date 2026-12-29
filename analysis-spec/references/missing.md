# Missing data: start with whether anything needs doing

## 1. Are complete cases enough?
What matters is **not the MCAR or MAR label, but whether missingness relates to the outcome after accounting for the model's covariates.**

| Why rows are incomplete | Complete cases |
|---|---|
| Unrelated to anything (MCAR) | Valid. Only precision is lost |
| Depends on covariates **in the model** | Valid |
| A covariate's value is missing because of that value (MNAR), but not because of the outcome | Valid for the regression coefficients |
| Depends on a variable **not** in the model that also relates to the outcome | **Biased**, even though this is MAR. Impute using that variable, or weight |
| Depends on the outcome | **Biased.** Exception: odds ratios from logistic regression, if missingness depends on the outcome alone |
| Depends on the outcome and the exposure together | **Biased**, logistic regression included |

These rules are for regression coefficients. Means, risks and prevalence are biased by any missingness related to the outcome's predictors, unless adjusted.

**Then choose complete cases when** the reason fits a valid row **and** the rows lost don't hurt precision much (often under 5-10%). Write the reason in the plan. "Under 5%" alone isn't a reason if those rows are the sickest patients.

## 2. The model class matters

| Class | Handles |
|---|---|
| Mixed model (likelihood) | Missing **outcomes** that depend on earlier observed outcomes. No imputation needed |
| GEE | Missing visits unrelated to outcomes. Otherwise use weights, imputation, or a mixed model |
| Cox, competing risks | Unknown event times, through censoring. Not missing covariates |
| Bayesian | Missing values can be modeled as parameters |
| Any model | Missing outcome with complete covariates: imputing it adds nothing unless other variables predict it |

## 3. When to do more

| Method | Use when |
|---|---|
| Multiple imputation | Covariates are missing, the reason involves the outcome or variables outside the model, or too many rows would be lost |
| Inverse probability weighting | Whole records are missing, and you can model who is missing |
| Missing category or indicator | "Not recorded" is information in itself, or a baseline covariate in a randomized trial. Otherwise it leaves confounding |
| Single value (mean, last observation) | Avoid. It invents precision, and usually bias |

## 4. If you impute
- Include the outcome and everything in the analysis model, plus variables that predict missingness. (For survival, include the event indicator and cumulative hazard.)
- At least as many datasets as the percentage of incomplete rows, and 20 or more. Combine with Rubin's rules.
- Each imputed dataset needs its own draw of the imputation model's parameters, not only new noise around one fit. Otherwise intervals are too narrow. Standard packages do this, hand-written code often doesn't.
- Fix the seed. Match interactions and curves with the analysis model.

## 5. Check the assumption, not only the method
The data can't show whether missingness depends on unseen values. Plan an S item: complete cases against imputation, or shift imputed values over a plausible range, and report how the estimate and interval move. Name the shift where the conclusion changes, if there is one: an interval that already includes no effect has none. Show missingness against the observed variables.
