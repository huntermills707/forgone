# Q-Q plot of random effects

Checks: normality of random intercepts or slopes in a mixed model.

## Read it
Load `qq.md` for shapes, measurements, normal wobble and size cutoffs. Use them with one change: **n is the number of groups**, not observations. Note the quartile-line columns: they matter most at the small n typical here.

## Traps
- **Under about 15 groups**, answer "can't tell" unless the shape is extreme.
- **Shrinkage hides problems.** The plotted values (BLUPs) are pulled toward 0 and look more normal than the true effects, most of all with few observations per group. A clean plot is weak evidence, so say so. A visible violation is likely to be stronger in reality.
- **A flat step or two clusters** suggests a missing group-level predictor, a more useful finding than non-normality itself.
- **One or two groups far from the line** are outlying groups. Name them if labeled.
- Unequal group sizes shrink by different amounts and can create heavy tails by themselves.
- Intervals in a caterpillar plot show uncertainty in each group. They don't test normality.

## Consequences and fixes
Fixed effects are quite robust to non-normal random effects. Predictions for individual groups, the variance components, and statements about new groups are not. Add a group-level predictor, or use a heavier-tailed or mixture distribution.

## The numbers beside it
`diagnose.py qq` on the group estimates, with n = number of groups. For whether an effect varies at all: its estimated SD against the size of the main effect.

## Lean on
**Plot,** weakly: use it to spot an outlying group. With under 15 groups neither can judge normality, so log "cant_tell". Main effects hardly depend on it.
