# Log-minus-log survival curves

Checks: proportional hazards between groups. If it holds, the curves are parallel **vertically**: the gap between them stays constant, and equals the log hazard ratio.

## Read it
1. Ignore the first 20% of events, where curves jump on a handful of events, and the last few steps.
2. Read the vertical gap (group B − group A, keeping the sign) at about five places from there to the end.
3. **Gap change** = largest gap − smallest gap.
4. Note whether the curves converge, diverge or cross. Crossing means the gap changes sign.

## Normal wobble (proportional hazards, two equal groups)
| Total events | Gap change: typical | Upper 5% limit |
|---|---|---|
| 60 | 0.6 | 1.35 |
| 150 | 0.4 | 0.85 |
| 300 | 0.25 | 0.55 |
| 1000 | 0.15 | 0.3 |

Events are the total number of steps. If the number is unknown, estimate it from how fine the steps are.

## Size
Gap change under 0.3 small, 0.3–0.8 moderate, over 0.8 large. A crossing after the early events is large if the gap was at least 0.3 on one side.

## Traps
- **Log time stretches the early period**, so the noisiest part fills much of the plot. Early crossings mean little.
- **The curves are cumulative**, so they respond slowly. A late change in the hazard ratio looks much weaker here than it is. If the gap is still shrinking at the end, say so and ask for a Schoenfeld plot.
- **Curves need not be straight.** Straightness checks a Weibull model, not proportional hazards.
- Judge vertical distance, not the closest distance between the curves. Steep sections look closer than they are.
- These curves are usually unadjusted. A covariate can be non-proportional here but fine in the full model, or the reverse.

## Consequences and fixes
As for Schoenfeld plots: time-varying effect, stratification, split follow-up, or restricted mean survival time.

## The numbers beside it
The hazard ratio in two periods, or the change in the log hazard ratio from a Schoenfeld plot.

## Lean on
**Plot** for crossing curves. **Numbers** from the model for the rest: these curves are cumulative and unadjusted, so they respond late.
