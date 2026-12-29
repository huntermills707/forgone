# Treatment that changes over time

**Use when** the exposure is decided again and again (monthly doses, staying on a drug), and something it **changes** also **guides the next decision**. Pain leads to the drug, the drug lowers pain, and pain affects the outcome.
**Not when** the question is about one decision at the start, whatever happens later: that is `causal-design`, `cox` or `linear`, with baseline covariates only. It is simpler, and often the better question.

**Why ordinary regression fails:** adjusting for pain removes the part of the effect that works through pain. Not adjusting leaves it confounded. In a test with a true effect of -4.0, regression gave -0.9 unadjusted, -2.4 adjusted for the first value, -1.6 adjusted for all values, and TMLE gave -4.1.

**Estimates** the average outcome if everyone followed strategy A, against everyone following B, with nobody leaving. For switching, stopping and "start within three months", also read `treatment-switching.md`.

## 1. Plan
- **Strategies,** in words a clinician could follow: "always", "never", "treat when pressure is 160 or more". Not "average dose 0.6"
- **Interval length:** how often decisions are really made. Short intervals give empty cells, long ones hide the order of events
- **Order within an interval:** covariates known at its start → treatment → left or not → outcome
- **Arrows,** with one name per moment: `pain0 -> drug0`, `drug0 -> pain1`, `pain1 -> drug1`. In the question, `exposure: drug0, drug1`. In the model, `adjusts_for: drug0: pain0; drug1: pain0, pain1`. `statplan.py causes` checks each decision separately

## 2. Data: one row per person per interval

| person | time | pain | drug_prev | drug | left | outcome |
|---|---|---|---|---|---|---|
| 1 | 0 | 6 | 0 | 1 | 0 | 0 |
| 1 | 1 | 4 | 1 | 1 | 1 | |

Time runs 0, 1, 2 without gaps. Rows stop at the event. Someone who leaves gets `left = 1` on the last row. The code refuses anything else.

## 3. Estimator

| | Needs to be right | Interval |
|---|---|---|
| `weighting` | Models for treatment and for leaving | Bootstrap |
| `gcomp` | Models for the outcome | Bootstrap |
| `tmle` | **Either** set | Own formula, fast |

With 1,500 people, three decisions and middling overlap, 240 simulated studies each:

| 95% intervals that held the truth | Yes/no outcome | Same, no effect | A value | Same, no effect |
|---|---|---|---|---|
| `weighting` | 92% | 91% | **85%** | **88%** |
| `gcomp`, right model | 93% | 93% | 94% | 93% |
| `tmle` | 94% | 93% | 95% | 95% |

So `weighting` alone is the weakest when some weights are heavy: its estimate shifts, and its intervals are too narrow.

**Default:** `tmle` as M1, and `weighting` or `gcomp` as S items. They lean on different models, so agreement means something. All three share the assumption about unrecorded causes, so agreement says nothing about that.

A **marginal structural model** ("per extra month on treatment") uses `stabilized()` weights in an ordinary model with errors clustered on person. Use it when the question is about a dose, or two strategies are followed by too few people.

| Assumption | Check | If it fails |
|---|---|---|
| Everything that guides a decision and affects the outcome is recorded, **at every decision** | `statplan.py causes`, argue, negative control | Say so, `bias.md` |
| Enough people follow each strategy | `support()`, then `diagnose.py support` | Shorter follow-up, a more realistic strategy |
| Leaving is explained by what is recorded | Argue. Why do people leave? | A worst case, as S |
| Treatment and outcome models fit | The other estimator as S. `diagnose.py balance` for one interval at a time, among people with the same earlier treatment, with `stabilized()` weights | Splines, interactions, more history |

**Always validate by simulation,** with feedback in it, and once with no effect. An argument isn't accepted.

**Code:** `code/LANGUAGE/time-varying`

## Traps
- **History is more than the last value.** Leaving out values from two intervals back shifted g-computation by about 5% in our tests. Include earlier values and earlier treatment, or say why the last one is enough
- **Poor overlap doesn't announce itself.** When treatment followed pain closely, weighting gave -3.0 for a true -4.0, with a tidy interval. Look at the largest weights before the lock, not after
- **`bound`** caps weights at 1/bound (default 0.01, so 100). It is a choice: put it in `settings`, and try another as S
- Treatment that nobody ever stops: pass `decided=` so that chances are only modeled where there was a choice
- Don't include anything measured after the treatment in the same interval
- Two strategies nobody would follow for a year have no answer here, whatever the software prints
- Not covered: doses with many levels, machine learning for these models (R `ltmle`, `lmtp`), decisions in continuous time
