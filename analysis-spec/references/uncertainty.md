# Where the interval comes from

Write it in the plan when it isn't simply the model's own standard error.

| Situation | Use |
|---|---|
| Spread varies | Robust errors (HC3 with few rows. With thousands all versions agree) |
| Rows cluster in people or sites, many clusters | Clustered errors. "About 40" is a rough guide: more are needed if clusters differ a lot in size, or few of them are exposed. Unsure? Simulate with your cluster sizes |
| Fewer clusters | Mixed model, bias-reduced GEE, or wild cluster bootstrap |
| Reported number comes from several steps (weights, imputation, prediction, then a contrast) | Bootstrap the whole chain, unless one step is matching |
| Weights for the average effect in everyone | Robust errors are safe, a little wide. Other targets: `causal-design` |
| Treatment over time | Bootstrap people, or TMLE's own formula: `time-varying` |
| Few units, or an odd statistic, and **documented** random assignment | Permutation test, shuffling as the lottery did. Groups that merely look alike don't justify it |
| Several imputed datasets | Rubin's rules, with small-sample degrees of freedom |
| Imputation **and** a bootstrap | Bootstrap instead of Rubin's rules, not both: resample first, impute afresh in each sample (a few datasets, averaged), and take the interval from the spread across samples. Take the estimate itself from many imputations of the real data |
| Machine learning for adjustment | The influence function: `models/double-ml.md`. Don't bootstrap it |

## Bootstrap

- **Resample what was sampled.** With repeated visits, that is people. With patients in clinics, usually clinics. Resampling rows makes intervals too narrow
- **Redo every step that looked at the data:** imputation, variable selection, estimated weights, cut points. A step left out is treated as if it were known for certain
- **Fix the number of samples, the unit and the seed in the plan.** Changing the seed until p is under 0.05 is repeated testing
- Percentile intervals tend to be too narrow with few units, and lopsided for skewed statistics. Test by simulation when units number in the tens

**It doesn't work for** maximums and minimums, matching on nearest neighbors, estimates at a boundary (a variance near zero), or lasso coefficients. It doesn't fix bias either: a biased estimate gets a neat interval around the wrong number.
