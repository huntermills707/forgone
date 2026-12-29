# Simple comparisons

**Use when** comparing groups without adjustment, usually in a randomized design. Most classic tests are simple regressions, so choose by the estimate you need, then report it with an interval.

| Data | Test | Estimate to report |
|---|---|---|
| Two independent groups, continuous | Welch t-test (the default) | Mean difference |
| Paired or before and after | Paired t-test | Mean of the differences |
| Three or more groups | One planned contrast, or an F test followed by Tukey | The contrasts |
| Two proportions | Newcombe interval; Fisher if counts are small | Risk difference |
| Ordinal or heavily skewed | Mann-Whitney | Probability that one group is higher |
| Unusual statistic, small n | Permutation test | The statistic itself |

| Assumption | Check | If it fails |
|---|---|---|
| Independent rows, or true pairs | Argue from the design | Paired test, `mixed` or `gee` |
| Groups comparable | Random assignment. Otherwise it is only a description | Adjust (`linear`, `binary`), or `causal-design` |
| Roughly normal means | Only matters under about 30 per group with strong skew | Permutation test |

**Code:** `code/LANGUAGE/two-group`

**Traps**
- Testing normality first, then picking the test, distorts the error rate. Decide by design
- Mann-Whitney doesn't compare medians, unless the two distributions have the same shape
- In a randomized trial, don't test baseline differences. Adjust for strong predictors chosen in advance
