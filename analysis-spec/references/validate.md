# Validate: can the fitted model be believed?

Run this for M1, for any fallback or repair that replaces it, and for every sensitivity model whose estimate is reported. Those need only the checks their change could affect. If one wasn't validated, say so beside its number.

## For each check
Start from the check as the plan wrote it: its plot, its numbers and its `Fails if`. Fill in every one. If you replaced or skipped something, say so in the entry: a check that was changed quietly hasn't been passed.

1. **Draw it** with the language's standard tools, save it in `figures/`, and **open the image**.
2. **Read the plot first,** with its guide in `plots/`: *"The [line] should be [flat, straight, on the diagonal]. It [does what], [where]. [Groups, gaps, single points?]"*
3. **Then the numbers:** *"The largest departure is [size, in meaningful units]. Noise at this n reaches [limit]."* The guides give limits. If none fits, simulate from the fitted model, draw the same plot a few times, and compare.
4. **Verdict:** holds, mild, serious, or can't tell, by the table below.
5. **Write it** in `validation.md`:

```
### C1 (M1, commit 3f2a91c): linear in age. Serious
![](figures/c1.png)
Plot: smoother bends upward above 70. Numbers: range 1.1 SD, noise limit 0.35 at n = 500.
Lean on: both agree. As planned: yes.
Action: fallback B1.
Afterwards: the estimate moved from 2.1 to 1.4.
```

### The verdict
Compare the departure with the noise at this n first, then with its size, for **every** number the check lists. The worst number decides.

| Departure | Verdict |
|---|---|
| Within noise, with enough data to have seen a large problem | Holds, even if it is over the plan's limit |
| Within noise, but so few data that a large problem could look the same | Can't tell |
| Beyond noise, small in the guide's size table | Holds, noted |
| Beyond noise, larger than that, but under the plan's `Fails if` | Mild |
| Beyond noise, and over the plan's `Fails if`, or *large* in the guide if the plan gave no limit for that number | **Serious** |

A plan's limit can be looser than the guide's *large* only for a reason written in the plan. How far the estimate would move under a repair doesn't set the verdict: looking at that first turns repair into picking a result. Influence checks are the exception, since there movement is what's measured.

## Which plots

| Model | Plots | Numbers |
|---|---|---|
| Linear | `residuals-fitted`, `scale-location`, `qq`, `leverage` | Spline against line, SD ratio, change without the top points |
| Yes/no | `observed-fitted`, `calibration` | Largest gap in points, events per group |
| Count, cost | `observed-fitted`, `quantile-residuals` | Largest gap along each predictor, dispersion, zeros observed against expected |
| Ordinal | `observed-fitted` at each cut | Estimate at each cut |
| GEE, mixed | `observed-fitted` by exposure and visit, `residuals-fitted`, `scale-location`, `qq`, `random-effects` | Number of clusters, slope variation, change without each cluster |
| Cox, repeated events | `schoenfeld`, `loglog`, `martingale`, `dfbetas` | Hazard ratio by period |
| Competing risks, multi-state | `schoenfeld` for each event or move | Same |
| Time series | `acf`, `residuals-fitted` | Lag 1, seasonal lag |
| Weighting, double ML | `overlap`, `balance` | Effective sample size, largest weight |
| Difference-in-differences | `event-study` | Earlier trend carried forward |
| Treatment over time | `support`, `balance` | People and weights per strategy |
| Bayesian | `mcmc`, `ppc` | R-hat, effective draws, divergences |
| Meta-analysis | `funnel` | tau, prediction interval |

## Plot or numbers?

| Lean on the plot for | Lean on the numbers for |
|---|---|
| **What kind** of problem, and so what the repair is | **Whether** it is more than noise |
| Structure the number doesn't measure: clusters, bands, one odd point | Large samples, where everything looks a little wrong |
| Small samples, where tests have no power | Many panels, where one of twenty will look odd |

A test's p-value mixes size with sample size, so never decide on it alone: at n = 50 it misses real problems, at n = 50,000 it flags trivial ones. In the verdict table it counts only toward "beyond noise", never toward size: a small p-value with a small departure is "holds, noted".

| Plot | Numbers | Usually |
|---|---|---|
| Problem | None | A pattern the number doesn't measure. Trust the plot if it has a name and a place |
| None | Problem | A trifle in a large sample, or one point. Check the size |
| One cause | Another | The plot is usually right: a missed curve shows up as overdispersion or uneven spread |
| Unclear | Unclear | Can't tell. Say so, and add a sensitivity analysis that doesn't need the assumption |

## When a check fails
Look for the cause in this order, since earlier problems imitate later ones: **wrong or dependent rows → shape of the mean → spread → distribution → single points.**

| Finding | Usual repair | Same question? |
|---|---|---|
| A covariate bends | Spline or log | Yes |
| The exposure bends | Spline, and a contrast between two stated values | Yes, if the planned contrast is kept |
| One group or period is off | Add the term, from variables already adjusted for. With an exposure interaction, report the average effect | Yes. A **new** adjustment variable isn't a repair: see `amend.md` |
| Spread grows with the mean | Robust errors, or a gamma model | Yes, if the scale stays |
| Overdispersion, once the mean is right | Negative binomial or robust errors | Yes |
| Dependent rows | Clustered errors, mixed model or GEE | Mostly: yes/no outcomes change meaning |
| Hazards not proportional, covariate | Stratify on it | Yes |
| Hazards not proportional, **exposure** | Report it as an average, with the effect by period | Survival time instead is a **new** question |
| Autocorrelation | Model it | Yes |
| One site or batch differs in level or slope | Suspect how it was recorded. Correct or leave out the whole site, and show both | Yes, if chosen without looking at the exposure |
| One influential point | Check the record. Report with and without | Yes |

If the plan has a fallback for this, use it: no amendment is needed. Otherwise go to `amend.md`. Either way, **validate the new model too.**

Some assumptions have no plot: independence, uninformative censoring, no unmeasured confounding. Argue them from the design, and probe them with `bias.md`.
