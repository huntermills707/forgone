# Observed against fitted means

Checks: does the model get the average right everywhere it matters? Works for **any** model that gives a fitted mean: yes/no, counts, costs, repeated measures. Use it where raw residuals can't be read.

**Draw:** observed means with 95% intervals in about ten equal-sized bins of each numeric predictor, and in each group, with the model's mean fitted value in the same bins. Add a smooth trend. With clustered data, use clustered intervals.

## Read it
1. **Along each numeric predictor:** dots are observed means in bins, the dashed line is the model, the red line is the observed trend. Look for a shape: both lines should bend together.
2. **By group:** black dots are observed, red dashes fitted. A group in the model's own terms always fits, so choose groups the model **doesn't** contain: exposure by visit, exposure by sex, or site when it isn't a term. A check that can't fail is no evidence.
3. **One end or one group?** A gap across the whole range means a wrong shape. A gap in one group means a missing term.

## Noise
You are picking the worst of several places, so widen the margin for the largest gap. A dot is off if its bar misses the dash by a clear distance, and about 1 in 20 will by chance.

## Size
| Outcome | Small | Moderate | Large |
|---|---|---|---|
| Yes/no, in percentage points | under 4 | 4-12 | over 12 |
| Count or cost, observed over fitted | under 10% off | 10-35% | over 35% |
| Continuous, in residual SDs | under 0.25 | 0.25-0.75 | over 0.75 |

A gap in the **exposure's** effect matters more than the same gap in a covariate.

## Traps
- Fitted values must be on the outcome scale (probability, count), not log odds or the log
- Bins at the ends hold extreme values. Don't chase the last dot
- A model fitted with splines on the same predictor will look good there by construction. Check other groups

## Consequences and fixes
A bend: spline or log for that predictor. A gap in one group: add that term. A gap in exposure by time or group: add the interaction, and report the average effect by averaging predictions, so the question stays the same.

## The numbers beside it
The largest gap along each predictor and by group. **Targeted test:** add the spline or the missing term, and compare.

## Lean on
**Plot** for the shape and place, and so the repair. **Numbers** for whether a gap is noise, above all with few events per group.
