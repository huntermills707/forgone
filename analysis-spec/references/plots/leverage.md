# Residuals vs leverage

Checks: does a single observation drive the fit? Influence needs **both** high leverage (unusual x) and a large residual.

## Read it
1. Find points far from the bulk in the upper right or lower right. Influence lives there.
2. **Use Cook's distance.** R draws dashed contours at 0.5 and 1: note which points lie outside them. Python (statsmodels) and ggplot bubble plots show it as point size: read the size legend.
3. With no contours or legend, compute it: D = (r² / p) × h / (1 − h), where r is the standardized residual, h the leverage, and p the number of coefficients including the intercept.

## Noise
This plot describes the sample you have, so there is no noise comparison. Judge size directly.

## Size
- Largest D under 0.5: no clear problem
- 0.5–1: mild
- Over 1: serious

## Traps
- **High leverage with a small residual** is a "good" leverage point. It is not a problem, though the slope relies on it.
- **Large residual with low leverage** is an outlier, but barely moves the slope. Report it in one line.
- **The 4/n cutoff** flags points in most healthy datasets. Use it to pick points to look at, not to give a verdict.
- **Labeled points** are just the most extreme three. R labels them even when nothing is wrong.
- **Two nearby outliers** can mask each other, so each looks harmless alone.

## Consequences and fixes
Refit without the point and report how the coefficients change. Check for a data error first. Never delete a point only because it is influential: report both fits, or use robust regression.

## The numbers beside it
Cook's distance, and above all the **change in the reported estimate** without that row or cluster, in standard errors. Python: `fit.get_influence()`. R: `influence.measures(fit)`, `dfbetas(fit)`.

## Lean on
**Numbers.** Under about 0.3 standard errors of change, a strange-looking point doesn't matter for the answer. Search **every** row for the largest change: the largest residuals often aren't the most influential. The **plot** catches two or three outliers that hide each other, and rows that share a cause.
