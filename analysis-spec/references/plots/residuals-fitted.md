# Residuals vs fitted

Checks: is the mean structure right (linearity)? Secondary: is the spread constant?

## Read it
1. **Trend.** Over the middle 90% of x, read the smoother's highest and lowest values. Range = highest − lowest. Divide by the SD of the scatter around the smoother: about a quarter of the height of the band holding 95% of points at one x position, not of the whole plot, which a curve would inflate.
2. **Spread.** At the left, middle and right, write down the heights between which about two thirds of the points lie. Half of each distance is the SD there. Highest / lowest = SD ratio. A gradual widening is easy to miss, so write the three numbers even if the plot looks fine. A scale-location plot measures this better.
3. **Shape.** A single bend (U or arch) means a missing curve. A step or clusters suggest a missing group.

## Normal wobble (assumption holds)
| n | Smoother range, SDs: typical | Upper 5% limit |
|---|---|---|
| 30 | 0.7 | 1.3 |
| 100 | 0.4 | 0.75 |
| 500 | 0.2 | 0.35 |
| 5000 | 0.06 | 0.11 |

## Size
- Trend range: under 0.5 SD small, 0.5–1.5 moderate, over 1.5 large
- SD ratio: under 1.5 small, 1.5–3 moderate, over 3 large

## Traps
- **Uneven x density.** Where points are sparse the band looks narrower, because few points rarely reach the extremes. This fakes a funnel. Compare typical spread, not the outer edge.
- **Smoother ends** flap where data are thin. Discount the outer 5% on each side.
- **Parallel diagonal stripes** come from a rounded or discrete outcome and are not a violation in themselves.
- **Two curved bands** come from a 0/1 outcome. Raw residuals can't be judged this way: suggest a binned residual plot, or simulated quantile residuals (DHARMa in R).
- **One huge residual** squashes everything else. Usually "can't tell" for the rest: ask for a replot with the axis limited to the bulk, and investigate the point.

## Consequences and fixes
- Nonlinearity biases coefficients and predictions at any n. Add a spline or transform a predictor.
- Unequal variance leaves OLS coefficients unbiased, but makes standard errors and prediction intervals wrong. Use robust (HC3) errors, weights, or a transformed outcome (a new question, so exploratory unless planned).

## The numbers beside it
Smoother range in residual SDs, against the noise limit above. **Targeted test:** refit with a 3-4 df spline and compare (F or likelihood ratio). RESET says that something bends, but not what or where.

## Lean on
**Plot** for the shape and which predictor causes it. **Numbers** for whether a faint bend is more than noise. In a large sample a tiny bend gives p < 0.001: go by the range in SDs, and by how far the reported estimate moves with the spline.
