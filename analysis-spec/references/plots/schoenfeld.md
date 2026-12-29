# Scaled Schoenfeld residuals (Cox model)

Checks: proportional hazards for one covariate, meaning its log hazard ratio beta(t) is flat over time. One plot per covariate: judge each separately.

## Read it
1. **Look at the smoother, not the points.** Point scatter is wide even in perfect models.
2. **Change in beta:** over the middle 90% of the x-axis, highest − lowest smoother value. exp(change) is the factor by which the hazard ratio changes.
3. **Zero crossing:** does the effect change direction? Only possible to see if the axis is on the beta scale (see traps).
4. **Band test:** if there is a confidence band, can a flat line fit inside it throughout? If so, the drift is within noise.
5. **Shape:** steady drift, early-only effect, or late change.

## Normal wobble (hazards are proportional)
n is the number of **events**, which is the number of points. Censored subjects are not plotted.

| Events | Smoother range, in SDs of the points: typical | Upper 5% limit |
|---|---|---|
| 30 | 0.7 | 1.3 |
| 60 | 0.5 | 0.95 |
| 100 | 0.4 | 0.75 |
| 500 | 0.2 | 0.35 |
| 5000 | 0.06 | 0.11 |

The limits are for a smoother using about two thirds of the points. With half of them, they are 10-20% higher.

This is for noise only. Size is judged on the beta scale. Flexible splines wobble somewhat more than the table.

## Size
Change in beta, for a binary covariate or per SD of a continuous one:
- under 0.3 small (hazard ratio shifts by less than about 1.35×)
- 0.3–1 moderate
- over 1 large (over 2.7×), or a clear change of direction

If the covariate's units are unknown, compare the change with the average beta: a change larger than the average effect is large.

## Traps
- **Two bands of points** just mean the covariate is binary. The bands often slope or curve even when hazards are proportional. Without a smoother, answer "can't tell" and ask for one.
- **Where is "no effect"?** R's `cox.zph` plots center on the coefficient, so 0 means HR = 1. Python's lifelines centers them on 0, so 0 means "the average effect" and crossing it says nothing about direction. If the smoother averages about 0, ask which it is.
- **Transformed time.** `cox.zph` spaces the x-axis by the Kaplan-Meier transform by default, so equal distances are not equal times. Read the tick labels.
- **The last few events** can swing the smoother hard, since few subjects remain at risk.
- **Printed p-values.** With thousands of events a tiny drift gives p < 0.001. With 40, a large one can give p = 0.3.

## Consequences and fixes
The single hazard ratio becomes a follow-up-dependent average, which hides a change of direction. For mild drift, report it as an average effect with that caveat. For serious drift, use a time-varying effect, split follow-up, stratify on a nuisance covariate, or report restricted mean survival time (a new question, so exploratory unless planned).

## The numbers beside it
Change in the log hazard ratio over follow-up. **Targeted test:** hazard ratio before and after one planned time. `cox.zph` p-values depend on the number of events.

## Lean on
**Plot** for the pattern: early only, fading or reversing. **Numbers** for whether the drift is noise, and how big. A reversal matters at any p-value. A drift from 0.70 to 0.75 doesn't, even at p = 0.001.
