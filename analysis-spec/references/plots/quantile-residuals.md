# Simulated (randomized) quantile residuals, DHARMa style

Checks: overall fit of a GLM or mixed model, such as Poisson, binomial or negative binomial. If the model is right, residuals are **uniform between 0 and 1**, not normal.

## Read it
**Left panel (uniform Q-Q).** Read the largest vertical distance from the diagonal, D, and its shape:

| Shape (observed on y) | Meaning |
|---|---|
| Below the line at the left, above at the right | Overdispersion: too many extreme residuals |
| Above at the left, below at the right | Underdispersion: residuals bunch near 0.5 |
| Above or below throughout | Predictions biased one way |

**Right panel (residual vs predicted).** The three quantile lines should sit flat near 0.25, 0.5 and 0.75. All three bending together means a wrong mean shape. Lines spreading apart or squeezing together means wrong dispersion.

## Normal wobble (model is right)
- Upper 5% limit for D is 1.36 / √n: 0.18 at n = 60, 0.10 at 200, 0.06 at 500, 0.03 at 2,000. Typical is about 0.6 of that.
- Right panel lines wander by about 1 / √(points per local window) each way, more at the ends.

## Size
- D under 0.04 small, 0.04–0.10 moderate, over 0.10 large
- Right panel lines off by under 0.1 small, 0.1–0.2 moderate, over 0.2 large, over a substantial share of the range

Use the worse of the two panels. A wrong mean shape can leave the left panel almost clean.

## Traps
- **Printed tests and red lines** mark significance, not importance. With large n they appear for trivial misfit. With small n their absence means little.
- Residuals are partly random, so small details change between runs. Suggest rerunning with another seed if the call is close.
- With grouped data, simulating without re-drawing the random effects changes what is checked.

## Consequences and fixes
Overdispersion makes Poisson and binomial standard errors too small, so p-values are too optimistic: use negative binomial, quasi-likelihood or a random effect. Underdispersion errs the other way. A bent right panel calls for a spline or a missing predictor. Excess zeros call for a zero-inflated or hurdle model.

## The numbers beside it
`diagnose.py fit` reports the dispersion ratio, expected against observed zeros, and the largest gap from the model's distribution. R: `DHARMa::testDispersion()`, `testZeroInflation()`.

## Lean on
**Numbers** for how much. **Plot** for why, and check observed against fitted first: a missing curve or group **looks like overdispersion**. In one test, a missing curve gave a dispersion of 20. Switching to a negative binomial would have hidden it. Fix the mean first, then recheck.
