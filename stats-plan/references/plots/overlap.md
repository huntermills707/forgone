# Propensity score overlap

Checks: positivity. Is there a comparable subject in the other group at every propensity score?

## Read it
1. For each group, find the region where the other group is **nearly absent** (its curve or bars are at about zero).
2. Estimate the share of each group that lies in such a region. Take the larger share.
3. Note mass piled near 0 or 1.

## Size
- Under 5%: no clear problem
- 5–25%: mild, some subjects have no counterpart
- Over 25%, or the main peaks barely overlap: serious

Noise matters little unless a group has under about 50 subjects, when gaps in the bars are chance.

## Traps
- **Different shapes are expected.** Groups should differ before adjustment. The question is shared range, not matching curves.
- **Density curves hide counts.** Each group is scaled to area 1, so a tiny group looks as large as a huge one. Curves also spill past the real data. Ask for a mirrored histogram.
- **Before or after weighting?** Weighted curves nearly match by design and can't show positivity problems.
- **Very good overlap with identical curves** may just mean the propensity model is weak, not that the groups are comparable.

## Consequences and fixes
Poor overlap means the estimate rests on extrapolation or on a few huge weights. Trim or restrict to the shared range, or use overlap weights, and say that the target population has changed.

## The numbers beside it
`diagnose.py overlap`: share outside the other group's range, and chances near 0 or 1. Largest weights and effective sample size.

## Lean on
**Plot** for where overlap is missing, and so whom the answer covers. **Numbers** for how many people that is.
