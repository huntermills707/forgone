# Calibration curve

Checks: do predicted risks match observed frequencies? 45° line = perfect.

## Read it
1. Confirm the axes: predicted on x, observed on y (some software swaps them).
2. **Gap** = observed − predicted at several predicted risks. Give it in percentage points.
3. **Pattern:**
   - Below the line at high risk and above at low risk (slope under 1): predictions too extreme, typical of overfitting
   - The reverse (slope over 1): predictions too timid
   - All on one side: overall risk is over- or underestimated
4. Look at the histogram or rug, if shown. Only judge where predictions exist.

## Normal wobble (perfect calibration)
For a bin with m cases and observed proportion p, the 95% margin is about 2 × √(p(1 − p) / m). At p = 0.5 that is ±20 points for 25 cases, ±10 for 100, ±3 for 1,000. With ten bins, m = n / 10. If intervals are drawn, use them, and expect about 1 in 20 to miss the line.

**You are picking the worst of several bins**, so the largest gap needs a wider margin. 5% limits for the largest gap, in points:

| n | Ten bins | Smooth curve, middle 90% |
|---|---|---|
| 250 | 26 | 13 |
| 500 | 18 | 9 |
| 1000 | 12 | 6 |
| 5000 | 5 | 3 |

A run of bins missing the same way is stronger evidence than any one bin.

## Size
Largest gap over a region holding at least 10% of predictions: under 4 points small, 4–12 moderate, over 12 large. If there is a decision threshold, the gap there matters most, and a smaller gap can be serious.

## Traps
- **Robust smoothers distort 0/1 outcomes.** Python's `lowess` does this by default (`it=3`), and so does R's `lowess` (`iter=3`). They push the curve toward 0 and 1, faking an S-shape with gaps near 10 points even at large n. If the curve is steep in the middle and touches or passes 0 or 1, ask for it with `it=0` before judging.
- **Same data used to fit and check** looks well calibrated by construction. Ask if this is a test set.
- **Smoother ends** drift where few predictions lie.
- **Few events** (under about 100) make any curve unreliable.
- **Good calibration is not good discrimination**, and the reverse. A model predicting the average for everyone is calibrated.

## Consequences and fixes
Miscalibration makes individual risks and threshold decisions wrong, though ranking (AUC) is unaffected. An overall shift needs a new intercept. A wrong slope needs shrinkage or logistic recalibration. A bent curve needs isotonic or spline recalibration.

## The numbers beside it
`diagnose.py calibration`: largest gap, in percentage points. Calibration slope and intercept: 1 and 0 are ideal. Avoid the Hosmer-Lemeshow test: its answer depends on the bins and the sample size.

## Lean on
**Plot** for where it fails, especially near a decision threshold. **Numbers** for whether the worst bin is just the worst of ten.
