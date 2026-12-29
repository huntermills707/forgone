# Influence and outliers in Cox models: dfbeta(s) and deviance residuals

## dfbetas (scaled)
Checks: does one subject move a coefficient? Each value is the change in the coefficient, in standard errors, when that subject is dropped.

1. **Read the y label first.** "dfbetas" is in standard errors. "dfbeta" is in raw coefficient units, and its size means nothing without the coefficient and its standard error. If neither is known, answer "can't tell" and ask for them.
2. Find the largest absolute value.

This describes the sample you have, so skip the noise comparison.

- Under 0.5: no clear problem
- 0.5–1: mild
- Over 1: serious, because one subject moves the estimate by more than its own uncertainty

Traps: the 2/√n line flags several subjects in most healthy datasets. A point that stands out *relative to the others* can still be tiny in absolute terms. Values larger early or late are normal, since risk sets change.

## Deviance residuals
Checks: subjects the model predicts poorly. Roughly symmetric around 0.

- Beyond ±3: worth a look. In 1,000 subjects, a few beyond ±3 are expected.
- Positive: event earlier than predicted. Negative: survived longer than predicted.
- Heavy censoring produces a dense cloud of small negative values. That is normal, not a violation.
- An outlier here need not be influential. Check dfbetas.

## Consequences and fixes
Check the record for errors, refit without the subject, and report both hazard ratios if they differ in a way that matters.

## The numbers beside it
The largest change in the exposure's estimate when one person or cluster is dropped, in standard errors.

## Lean on
**Numbers.** The plot shows only who it is.
