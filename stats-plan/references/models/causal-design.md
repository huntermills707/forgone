# Causal effects from observational data

**Use when** the question is "what would happen if", and exposure wasn't randomized. The design carries the argument, so choose it first. The outcome model is secondary.

| Design | Works if (can't be proven) | Check what you can |
|---|---|---|
| **Adjustment or weighting** | Everything that affects both exposure and outcome was measured | Balance under 0.1 (`diagnose.py balance`), overlap of propensity scores |
| **Difference-in-differences** | Without the change, both groups would have moved in parallel | Pre-period trends, and whether the plot could detect a harmful one |
| **Instrumental variable** | The instrument affects the outcome only through exposure | How strongly it moves the exposure: see *Weak instruments*. The exclusion can only be argued |
| **Regression discontinuity** | Units can't fine-tune which side of the cutoff they land on | Density at the cutoff, covariates smooth across it |

**Draw the causes first.** Adjust for common causes. Don't adjust for anything the exposure affects, or for common effects of exposure and outcome.

**Do the design first:** `design.md` has the target trial table and the arrows, `cohort.md` the eligibility rules.

**Code:** `code/LANGUAGE/causal-design`

**Weak instruments.** "F above 10" is out of date. It limits bias, not wrong intervals: with one instrument, the usual interval only holds its 95% at an F of about 105 (Lee and others, 2022). Whatever the F, report an **Anderson-Rubin interval**, which stays valid with a weak instrument, and the F computed with the same robust or clustered errors. The estimate describes only those whose exposure the instrument changed.

**Regression discontinuity:** use a local linear fit with the bandwidth and corrected intervals of `rdrobust` (Python and R), not a high-order polynomial.

**Always plan a sensitivity item:** see `bias.md`.

**Traps**
- When sites or doctors decide who is exposed, compare people within the same site: add an indicator for each site, and cluster the errors on site
- **Errors for weights.** Robust errors treat the weights as known. For the average effect in **everyone** (the code here) that is safe, only somewhat too wide. For the effect in **the treated**, or overlap weights, it can go either way: bootstrap the whole procedure, or use a package that accounts for it (R `WeightIt`, `PSweight`)
- **Errors for matching.** Don't bootstrap nearest-neighbor matching: it isn't valid there. Cluster on the matched pair or set, or use the package's own formula (R `MatchIt` guide, `Matching`)
- Extreme weights mean poor overlap. Trimming **people** changes who the answer is about. Capping **weights** keeps the people and adds some bias. Say which you did
- **Exposure decided more than once,** or people who switch: `time-varying`, `treatment-switching`
- With different treatment dates, plain two-way fixed effects can mislead. Use a staggered-adoption estimator (R `did`)
- Matching or weighting doesn't fix unmeasured confounding. Good balance isn't evidence of its absence
