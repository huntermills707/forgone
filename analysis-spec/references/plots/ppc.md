# Posterior predictive check

Checks: could the fitted model have produced data like these? Dark line or bars = observed (y). Light lines or intervals = datasets simulated from the model (y_rep).

## Read it
1. **The light bundle is the noise reference.** Its width shows how much datasets of this size vary. No other table is needed.
2. Find where the observed line leaves the bundle. Check center, peak height, both tails, any hard limit such as 0, and spikes.
3. For bars (counts), check each observed bar against its interval, zeros first.

## Size
- **No clear problem:** inside the bundle nearly everywhere, brief excursions at the edge
- **Mild:** leaves the bundle steadily in one region, but the overall shape, center and spread match
- **Serious:** wrong shape altogether (skewed against symmetric, a second peak), a bar missing its interval by more than the interval's own width, or simulated values that are impossible, such as many negatives for a positive outcome

With large n the bundle is very thin, so a visible gap may be trivial. Judge the size of the gap against the height of the curve: under about 5% is small.

## Traps
- **The same data were used twice** (fit and check), so the check is lenient. A pass is weak evidence.
- **Smoothing** makes density curves spill past hard limits, and draws bumps for rounded data. Ask for an ECDF or bar version.
- **Only features you plot are checked.** A model can match the overall distribution and fail within groups or over time. Suggest a grouped check on whatever matters to the question.
- Prior predictive checks look the same but don't use the data. There, a wide mismatch is expected.

## Consequences and fixes
Misfit matters if it touches what you will report. Wrong tails ruin predictions of extremes, but may leave a mean effect intact. Skew: lognormal or gamma. Extra zeros: zero-inflated or hurdle. Wide tails: Student t or negative binomial.

## The numbers beside it
Compare a few numbers that matter (share of zeros, largest value, SD, the mean in each group) with their simulated distribution.

## Lean on
**Plot** for the overall shape. **Numbers** for the features your answer depends on. A model can match the overall curve and fail in the exposed group: check by group.
