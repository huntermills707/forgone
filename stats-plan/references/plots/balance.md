# Covariate balance (Love plot)

Checks: after matching or weighting, are the groups comparable on **measured** covariates?

## Read it
1. Use the legend to find the **adjusted** points. Only these decide the verdict. Large unadjusted differences are why you adjusted.
2. With no legend or labels to tell the two sets apart, answer "can't tell" and ask. Don't assume the smaller set is the adjusted one.
3. Read the largest absolute adjusted standardized mean difference (SMD), and name the covariate.

This describes the sample you have, so skip the noise comparison and ignore p-values.

## Size
Largest adjusted SMD:
- Under 0.1: no clear problem
- 0.1–0.25: mild
- Over 0.25: serious

A strong predictor of the outcome matters more than a weak one. Treat it as one level worse if it is near a boundary, and say so.

## Traps
- **Signed or absolute axis.** On a signed axis, check both sides.
- **Raw differences for binary covariates** (some tools' default) aren't standardized and look small. Check the axis label.
- **Means only.** Variances, tails and interactions can still differ. Ask for variance ratios (0.5–2) for key covariates.
- Adjustment can make some covariates worse. Point these out.
- **Unmeasured confounding is invisible here.** Good balance never shows that there is none.
- Balance may have been bought by discarding many subjects. Ask for the remaining (or effective) sample size.

## Consequences and fixes
Residual imbalance leaves confounding in the estimate. Refine the propensity model (interactions, splines), use a caliper or exact matching on the worst covariate, or adjust for it in the outcome model.

## The numbers beside it
`diagnose.py balance`: standardized differences, and effective sample size.

## Lean on
**Numbers.** Never use p-values: they improve when you discard people. The **plot** shows which covariates got worse.
