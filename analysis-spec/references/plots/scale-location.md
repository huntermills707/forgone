# Scale-location (spread-level)

Checks: constant variance. The y-axis is sqrt(|standardized residual|), so the smoother follows spread.

## Read it
1. Over the middle 90% of x, read the smoother's highest (H) and lowest (L) heights off the axis.
2. **Implied SD ratio = (H / L)²**, because the axis is a square root. A line from 0.6 to 1.2 is a fourfold SD change, larger than it looks. Constant variance sits flat near 0.82.
3. Note the shape: rising, falling, or U-shaped. U-shapes count as much as slopes.
4. **For a U or an arch, move up one size level if the ratio is within a quarter of the next cutoff** (over about 2.3 for large). The smoother cuts across the bend, so the true change is bigger than it shows.

## Normal wobble (variance is constant)
| n | Implied SD ratio: typical | Upper 5% limit |
|---|---|---|
| 30 | 1.8 | 3.2 |
| 100 | 1.4 | 1.9 |
| 500 | 1.2 | 1.35 |
| 5000 | 1.05 | 1.1 |

For a smoother using about two thirds of the points, the usual default. With half of them the limits are about 4.2, 2.3 and 1.45 at n = 30, 100 and 500.

## Size
SD ratio under 1.5 small, 1.5–3 moderate, over 3 large.

## Traps
- **The y-axis may not start at 0.** Use the numbers, never the visual steepness.
- **Sparse ends** pull the smoother. Discount the outer 5% on each side, more if the points are very uneven.
- **A missed curve in the mean** inflates residuals where the fit is off and imitates unequal variance, often as a U or W. Ask for residuals vs fitted if the shape is U-like.
- Points bunched near 0 at the bottom are normal.

## Consequences and fixes
OLS coefficients stay unbiased. Standard errors, tests and especially prediction intervals are affected. Use robust (HC3) errors for inference, or weights, a variance model, or a log outcome when spread grows with the mean (a new question, so exploratory unless planned). Moderate changes rarely alter conclusions once robust errors are used.

## The numbers beside it
Highest to lowest residual SD. Breusch-Pagan and White tests answer only "is it exactly constant?"

## Lean on
**Numbers,** and the ratio, not the p-value: a gradual widening is easy to miss by eye and easy to exaggerate where points are dense. The **plot** tells you if it grows with the mean (another family, or log) or belongs to one group. If robust errors were planned, only a very uneven spread matters.
