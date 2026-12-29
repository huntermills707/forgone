# EDA with the outcome hidden

The goal is to compare the data with the plan, not to look for effects. `sp.load("D1")` removes outcome values and adds `<outcome>_observed`, so you can still study missingness.

For each source, check and write down:
- **Coverage:** rows, dates and measurement frequency against `planned`
- **Keys:** duplicates, unmatched ids, one row per what
- **Impossible or repeated values:** spikes at 0, caps, codes such as 999, unit mix-ups
- **Missingness:** how much, in which variables, and related to what
- **Can the comparison be made at all?** `statplan.py qa` flags columns that always go together. If the exposure is one of them, stop: `role: unanswerable`
- **Claimed randomization:** compare the groups on everything recorded beforehand. One small gap is normal. A pattern means asking how it was done
- **Baseline table:** `sp.baseline(d, by=, cols=)`, for how different the groups are
- **Overlap:** whether exposed and unexposed groups share the same covariate ranges

Write each finding as *finding, then decision, then the plan item it supports*. Put a plot next to any decision a reviewer might question.

**If a source is missing or sparser than planned:**
1. If the plan has a fallback for exactly this, use it, and still record it (`amend --type data`), since the plan text needs updating.
2. If not, stop and load `amendments.md`. Doing this now, before the outcome is opened, keeps the question confirmatory.

If the outcome sits in the same file as everything else, that's fine for QA: look at ranges, missing values and mixed values as for any other column. Don't compare it between groups or plot it against a predictor before the lock. Don't plot `<outcome>_observed` against the exposure and then change the question.
