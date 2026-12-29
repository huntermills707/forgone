# Martingale residuals vs a covariate

Checks: functional form. Does the covariate enter the log hazard as a straight line?

## Read it
**First find out which model the residuals come from.** It changes what "good" looks like.
- **Null model, or a model without this covariate:** the smoother shows the covariate's shape. Good = a straight line, *at any slope*. A slope is an effect, not a violation.
- **Model that includes the covariate:** good = flat at 0.
- Not stated: a clear overall slope suggests the first. Judge departure from a straight line either way.

Then, over the middle 90% of x, draw the best straight line through the smoother (or the zero line in the second case). **Departure range** = highest − lowest distance of the smoother from that line. Divide by the SD of the residuals (often about 0.8–1).

## Normal wobble (form is right)
| Subjects | Departure range, SDs: typical | Upper 5% limit |
|---|---|---|
| 30 | 0.7 | 1.3 |
| 100 | 0.4 | 0.75 |
| 500 | 0.2 | 0.35 |
| 5000 | 0.06 | 0.11 |

The limits are for a smoother using about two thirds of the points. With half of them, they are 10-20% higher.

## Size
Under 0.3 small, 0.3–0.8 moderate, over 0.8 large. These cutoffs are lower than for linear models because martingale residuals can't exceed 1, which compresses the shape.

## Traps
- **Lopsided points are normal.** Values are capped at 1 above and unlimited below. Don't call skew, a ceiling at 1, or two clouds (events above, censored below) a violation.
- **Smoother ends** flap where x is sparse.
- A robust smoother (R `lowess`) can sit away from 0 because of the skew. Judge its shape, not its height.

## Consequences and fixes
A wrong form biases the hazard ratio at any n. A bend suggests a spline, a transformation (log for a curve that flattens) or a threshold. Choose from subject knowledge as well as the plot.

## The numbers beside it
Departure from a straight line, in SDs. **Targeted test:** likelihood ratio, spline against straight line.

## Lean on
**Plot** for the shape to use: bend, plateau or threshold. **Numbers** for whether it is real, since these residuals are lopsided and fool the eye.
