# Normal Q-Q

Checks: normality of residuals (or of whatever was plotted). The outcome itself does not need to be normal in regression, so if raw y was plotted, say so.

## Read it
**First find which axis holds the observed values.** Swapping them reverses every shape.

| Shape | Observed on y (R, Python) | Observed on x (SPSS) |
|---|---|---|
| Right skew | Both ends above the line | Both ends below |
| Left skew | Both ends below | Both ends above |
| Heavy tails | Left end below, right end above | Left above, right below |
| Light tails, or two clusters | Left above, right below | Left below, right above |

Then measure along the observed axis, in SDs of the plotted variable:
1. **Middle gap:** largest distance from the line among the middle 90% (theoretical −1.6 to 1.6).
2. **End gap:** distance at the extreme points, and how many points leave the line together. A run of points matters more than one or two.

## Normal wobble (data are normal)
**The line matters.** A line through the quartiles (R `qqline`, ggplot2) is itself uncertain at small n, so normal data stray further from it than from a mean-and-SD line (SPSS, statsmodels `line='s'`).

| n | Middle gap 5% limit: mean/SD line | Middle: quartile line | End gap 5% limit: mean/SD | End: quartile | Most extreme abs(z): normal range |
|---|---|---|---|---|---|
| 30 | 0.57 | 0.97 | 0.9 | 1.35 | 1.8–2.9 |
| 40 | 0.48 | 0.82 | 0.9 | 1.35 | 1.9–3.0 |
| 100 | 0.34 | 0.55 | 0.9 | 1.2 | 2.3–3.4 |
| 500 | 0.16 | 0.25 | 0.9 | 0.95 | 2.8–3.9 |
| 5000 | 0.05 | 0.09 | 0.7 | 0.8 | 3.5–4.4 |

Typical gaps are a little over half the limit. End points wobble a lot at every n, so never judge on them alone.

## Size
- **Small:** middle gap under 0.15 and only the last few points stray, under 1 SD
- **Moderate:** middle gap 0.15–0.4, or a steady run of tail points straying by 1–2 SD
- **Large:** middle gap over 0.4, or tail points straying by more than 2 SD

Judge both: a small middle gap doesn't excuse a large tail gap. For a coefficient or mean from a few hundred rows or more, heavy tails mostly cost precision, so a plan may set a looser limit and say why. It can't for prediction intervals.

## Traps
- **Light tails never produce big gaps**, so check the last column instead. If both ends flatten and the most extreme point falls short of its range, the departure is beyond noise. Call it mild, because light tails do little harm to inference. Call it serious only if the middle gap is also large, which suggests two clusters or a missing group.
- **Line type.** A line through the quartiles (R `qqline`, ggplot2) follows the bulk, so tails stand out. A mean-and-SD line (SPSS, statsmodels `line='s'`) is tilted by outliers, so heavy tails also show as an S in the middle.
- **Staircase steps** are rounding. Judge the path through the steps.
- **Under about 15 points** nearly any shape fits. Answer "can't tell" unless it is extreme.
- **Non-normal residuals may be a symptom** of a missed curve, unequal variance or a mixture of groups. Check those first.

## Consequences and fixes
With a large sample, coefficient tests tolerate moderate non-normality. Prediction intervals don't, at any n. Heavy tails also make estimates sensitive to outliers: consider robust regression. For skew, consider a transformation or a GLM. With small n, consider a bootstrap or permutation test.

## The numbers beside it
Gaps in the middle and tails, in SDs, against the limits above. Shapiro-Wilk and Kolmogorov-Smirnov p-values mostly report the sample size: they miss strong skew at n = 20 and reject harmless wiggles at n = 5,000.

## Lean on
**Plot,** for the kind of departure: skew, heavy tails, two clusters or one bad value need different answers. **Numbers** to stop you reading noise at small n. Above about 50 rows, mild departures don't change conclusions about means.
