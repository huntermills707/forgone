# Checking the fitted model

This decides whether the plan's model can be believed. **Read the plot and the numbers for every check,** then repair the model if needed.

## For each C item
1. **Draw and measure.** Export the outcome, fitted values and predictors to `work/`, and run `tools/diagnose.py`. The figure and the measurements come together.
2. **Look at the figure first.** Load its guide in `plots/`. Fill in: *"The [line] should be [flat, straight, on the dashes]. It [does what], [where]. [Groups, gaps, single points?]"*
3. **Then read the numbers.** Fill in: *"The largest departure is [size, in units that mean something]. Noise at this n reaches [limit]."*
4. **Combine,** and log both: `sp.log_check("C1", plot=, numbers=, saw=, measured=, figure=, lean=, action=)`.
5. **Repair if needed,** then repeat the checks on the repaired model.

| Model | Figure | Command |
|---|---|---|
| Linear, mixed | Residuals, spread, normality, influence | `ols`, or `residuals` from exported fits |
| **Yes/no, count, cost, GEE** | Observed against fitted, along predictors and by group | `fit --y --mu --family --x --by [--cluster]` |
| Cox, competing risks | Effect over time | `cox --time --event --x`, once per event type |
| Repeated events, late entry | Same | `cox ... --entry START --id PERSON` |
| Cox, functional form | Martingale residuals | `form --resid --x` |
| Time series | Autocorrelation | `acf --col --season` |
| Weighting, double ML | Overlap, balance | `overlap --p --group`, `balance --group --x --weights` |
| Difference-in-differences | Event study | `eventstudy --time --est --se` |
| Treatment over time, switching | Support for each strategy | `support`, from the table `support()` returns |
| Bayesian | Chains, simulated data | `mcmc --chains` |
| Meta-analysis | Funnel | `funnel --est --se` |

`statplan.py models CLASS` names the plots for each class. In R: `sp_diagnose("fit", file, out, y = , mu = , ...)`.

## Lean on the plot, or on the numbers?

| Lean on the plot when | Lean on the numbers when |
|---|---|
| Asking **what kind** of problem it is, and so what the repair is | Asking **whether** it is more than noise |
| The structure isn't what the number measures: clusters, bands, one odd point, a cap | The sample is large, and everything looks wrong a little |
| A verdict hangs on one or two points | Many panels: one of twenty will look odd |
| n is small, and tests have no power | The eye is unreliable: autocorrelation, convergence, spread, yes/no outcomes |

**Never lean on a p-value alone.** It mixes size with sample size. Ask how big the departure is, and whether the reported estimate would move enough to matter.

**When they disagree:**

| Plot | Numbers | Usually means |
|---|---|---|
| Problem | None | A pattern the number doesn't measure. Trust the plot if the pattern has a name and a place. Else noise |
| None | Problem | A large sample making a trifle significant, or one point. Check the size, and refit without the point |
| One cause | Another cause | The plot is usually right about the cause. A missing curve shows up in the numbers as overdispersion or uneven spread |
| Unclear | Can't tell | Too little data. Say so, and add an S item that doesn't need the assumption |

## Repairing the model

Fix in this order, and recheck after each: **wrong or dependent rows → shape of the mean → spread and dispersion → distribution → single points.** Earlier problems imitate later ones.

| Finding | Repair | Same question? |
|---|---|---|
| A covariate bends | Spline or log | Yes |
| The exposure bends | Spline, then a contrast between two stated values (`postprocessing.md`) | Yes, if the plan's contrast is kept |
| One group or period is off | Add the term. With an exposure interaction, report the average effect | Yes |
| Spread grows with the mean | Robust errors, or gamma with the same ratio | Yes, if the scale stays |
| Overdispersion, once the mean is right | Negative binomial, or robust errors | Yes |
| Hazards not proportional, covariate | Stratify on it | Yes |
| Hazards not proportional, **exposure** | Keep the hazard ratio as an average, and add the effect by period as S | A switch to survival time is a **new** question |
| Autocorrelation | Model it | Yes |
| Outlier | Report with and without | Yes |

**Which route?**
- The plan has a **fallback** for it (`if_fails: use B1`): fit it, `sp.log_fit("B1", ...)`, and repeat the check on it with `sp.log_check("C1", ..., on="B1")`. Its result takes M1's place, and the report shows both. This holds while C1 still fails: if a later reading of C1 replaces the failure, M1 is the answer again.
- It has none: **amend** with `--type assumption`, naming the check. Validate the new form (a swap test is often enough), refit, and repeat the checks.

## Is a repair another test?
**No, if it is a repair.** You are answering the same question once, with a model that fits. It is recorded and shown, before and after, but not counted in the Holm or Bonferroni correction. The script accepts it as a repair only if:
- a logged check of that model found a problem first (before or after the first fit is logged)
- the question, data, exclusions and measure stay the same
- it is at most the second repair of that model

Two rules it can't check:
- **Choose the repair from the residuals, before seeing what it does to the effect.** Trying forms until p < 0.05 is repeated testing, whatever it is called
- **Report both results.** If the conclusion changes, that is a finding, and belongs in the first paragraph

## What a repair costs
It isn't an extra test, but it isn't free: the form was chosen from the same data, and the interval doesn't include that. The results table therefore says how each answer came about:

| Label | Means | Read it as |
|---|---|---|
| **as planned** | The method fixed before the results | The full claim |
| **planned fallback** | A check failed, and a rule fixed beforehand chose another method | Nearly the same, and the simulation can test the rule itself: apply check and fallback inside every run |
| **repaired** | A check failed, and the new form was chosen after looking | Still the answer to the question, but the real uncertainty is larger than the interval shows, and nobody has measured by how much. With a large search or a small sample it can be a lot. If it is borderline, or the repair moved it a lot, say so in the first paragraph |

**So plan the likely repairs as B items.** It costs four lines now.
