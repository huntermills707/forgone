# Validating the plan

This guide is for **before** the outcome is opened. After fitting, `checks.md` takes over: does the model fit these data?

Before opening the outcome, and again whenever an amendment changes a method. `python tools/statplan.py validate` answers parts 1 and 2. Part 3 needs judgment.

## 1. Is the plan complete?
Every item filled in, every assumption covered by a check or an argument.

## 2. Would the method give the right answer?
Every M, S and B item has a `validation`. Sensitivity analyses and fallbacks carry much of the credibility, so they get the same care. Match the effort to the method:

| Method | Enough |
|---|---|
| Standard model, plenty of data, its own standard errors | `argued:` with the reason it can be trusted **here**, plus a swap test (`settings.md`) |
| Bootstrap, several chained steps, few clusters, small n, rare events | `simulation` |
| Same code as M1 with a small change: other codes, other exclusions, one more covariate | `same as M1:` with the reason (S and B only) |
| Double ML, treatment over time, switching, or `class: other` | `simulation`, always. The script insists |

**The simulation must run the whole chain:** prepare, fit, postprocess, uncertainty. Testing the regression alone says nothing about the bootstrap around it.
1. Simulate data shaped like the real data: same n, clustering, missingness, exposure share, and covariates (use the real predictors, since the outcome is hidden). Add a known effect. **Build it from the raw labels** (`plan == "app"`), not from your analysis code's own 0/1 column, or a flipped code will pass.
2. Make it hard in the way you fear: curved confounding, dropout, unequal clusters. A test the method can't fail shows nothing.
3. Put the analysis in one function in `src/`, and call **the same function** on the real data later.
4. `sp.log_simulation("M1", truth=, estimates=, ses=)`, or `intervals=` for a bootstrap. Leave runs that failed as missing: they are counted, and more than 5% is a failure. 100 runs or more, 300 is better. Time one run first. Save slow runs as `work/sim_M1_{sp.method_id('M1')}.csv`, so results from an old method are never reused.

It also shows **power**: with the smallest effect worth caring about, how often does the interval exclude zero? Rarely? Say so now, or drop the question.

**Then run it with no effect:** the same simulation, `truth=0`. How often does it find something anyway? About 5% is right. The classes that always need a simulation need this too. For others the script reminds you.

**Read the whole line, not just "pass".**

| It says | Means |
|---|---|
| Coverage well under 95%, or effects found in more than 5% of null runs | **Fails.** Intervals too narrow, or a biased method |
| "wider than they need to be" | Passes, with a warning. Safe, but it hides real effects |
| "misses are one-sided" | Average coverage looks fine, but errors go one way |
| Stated against real standard error far from 1 | Where the interval problem comes from |
| Usual interval width | Wider than the smallest effect that matters? The study can't settle the question |
| Monte Carlo error | How far off these figures could be from too few runs |

**It can't detect confounding.** A pass means the method measures the comparison well, not that the comparison is fair.

**A planned fallback (B)** needs its own `validation`. If it is likely to be used, simulate the whole rule: in every run do the check, then fit whichever model it points to.

**If it fails,** change the method, not the simulation. A pass is tied to the exact method. Change the class, formula, `adjusts_for`, preparation, post-processing, uncertainty, exclusions or missing-data method, and it must be shown again. The test logged last is the one that counts, also when it repeats an earlier result. A notebook that logs a test is part of it: if its code changes, run it again.

## 3. Is it the right analysis?
Try to break the plan, as a hostile reviewer would:
- Does the reported number answer the question, in units someone can act on?
- When was each covariate measured? Could the exposure have affected it?
- Who had to survive, stay or be recorded to be in the data?
- What else could produce this result, and would the plan notice?
- Does anything learn from the outcome and then get tested on it? (Selection, tuning, cut points, cross-fitting.)
- Which single choice, made differently, would most likely change the answer? Is it an S item?
- If the result is null, will the interval be narrow enough to mean something?

## After the results

| Doubt | How to address it |
|---|---|
| Model assumptions | C items, plot and numbers: `checks.md`. This is the main one |
| One unit drives it | Influence, or leave one cluster out |
| It depends on my choices | S items |
| Something unmeasured, or recorded wrongly | `bias.md` |
| Would it hold elsewhere? | Only new data can say |

Judge sensitivity results by whether the estimate and interval would change a decision, not by p crossing 0.05. Analyses that share a flaw will agree. Predictive accuracy doesn't validate an effect.
