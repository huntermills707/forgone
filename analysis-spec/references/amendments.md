# Changing the plan

Never work around the plan. Change it.

1. `python tools/statplan.py status`: what has been seen?
2. Edit the affected items in `plan.md`.
3. Record it:

```
python tools/statplan.py amend --type data \
  --title "Home readings are monthly, not weekly" \
  --why "Device sync failed; 1.1 readings a month against 4 planned" \
  --impact "Less precise baseline. The weekly variability question can't be answered" \
  --approved-by "name"        # or --self-review in autonomous mode
```

The script finds which items changed, what had been seen, and the resulting status. Don't override it.

| Type | Use for |
|---|---|
| `data` | A source is missing, sparser, later or different than planned |
| `assumption` | A logged check failed, and the plan has no fallback (B) for it. Only for changing how a model is fitted |
| `results` | Anything prompted by seeing results: a new subgroup, outcome or model |
| `error` | A mistake: wrong units, wrong merge, a coding bug |

| Seen at the time | Status |
|---|---|
| Nothing, or predictors only | Still confirmatory |
| **The outcome was opened,** or results were logged | Exploratory, unless it is one of the cases below. A good reason doesn't undo having seen the answer |
| Same, and it is an error fix | Corrected: rerun, and show old and new |
| Same, and it **repairs** a model after a failed check | Repaired: still answers the planned question, noted with both results, **not counted as an extra test**. Conditions in `checks.md` |
| Same, but only explanations changed (`why`, `argued`, `validation`, titles) | No change |

## What is fixed once the outcome is open
Questions, estimands, thresholds, families, the set of tests, data, definitions, exclusions, missing-data handling, adjustment sets and primary methods. Opening is what counts, not logging a fit: whoever has the outcome could have fitted anything.

**So finish looking before you open it.** Missingness (`<outcome>_observed`), sparse sources and odd predictors can all be seen while the outcome is hidden, and changes are free until then.

A change to data, definitions, exclusions, preparation or missing-data handling reaches every model. An error fix can't change a question, a family, `alpha`, a model's class, or add or remove a model: the script calls that exploratory, and says why.

**`error` is the type most open to misuse.** Something is an error only if it would be wrong regardless of the result. If you would have left it alone had the result looked good, it is `results`.

Tell the person the status before recording an amendment that turns a confirmatory question exploratory. Write `--why` for a skeptical reader: what was expected, what was found, and with numbers.

**If the method changed, validate it again** before refitting: the script says which models, and refuses to log a fit until it's done. Then rerun every notebook that depends on the changed items.

**After a repair, keep the old fit in the notebook** so the reviewer can follow, but remove its `log_fit` and `log_check` calls (or run them only for the old plan version). They are already in the log.
