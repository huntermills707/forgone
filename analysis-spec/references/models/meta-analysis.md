# Meta-analysis

**Use when** combining effect estimates from several independent studies. The search and inclusion rules matter more than the model. Put them in the plan as D and E items.

| Assumption | Check | If it fails |
|---|---|---|
| Studies estimate comparable things | Read them. Statistics can't tell you | Don't pool. Describe |
| Heterogeneity understood | tau, and the **prediction interval** (what a new study might find) | Planned subgroups or meta-regression, with 10 studies per covariate |
| No small-study effects | Funnel plot. Only with 10 or more studies | Compare common and random effects. Say the estimate may be too large |
| Independent estimates | Several results from one study? | One per study, or a multilevel model (R `metafor::rma.mv`) |

**Default:** random effects with Hartung-Knapp intervals. With under 5 studies, intervals are very wide. That is honest.

**Code:** `code/LANGUAGE/meta-analysis`

Analyze ratios on the log scale. Prefer R (`metafor`) for anything beyond a simple pooled estimate.

**Traps**
- I squared isn't the size of the variation. Report tau and the prediction interval
- Extracting only "significant" outcomes from papers rebuilds publication bias
- Don't choose common or random effects by a heterogeneity test. Decide by whether the studies truly share one effect
