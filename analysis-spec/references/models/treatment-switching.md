# Switching, stopping, and starting late

**Use when** people don't stay with what they started: they stop, swap, or are lost, and the question is about the treatment **as taken**. Also for "start within three months".
**Read first:** `time-varying.md` for data layout, estimators and assumptions. This guide adds the strategies.

## Which question?

| Question | Analysis |
|---|---|
| "What if we choose A rather than B?" People then do what they do | **As started.** Ignore switching: `cox`, `causal-design`. Switching isn't censoring here |
| "What if people take A and stay on it?" | **As taken.** People stop counting when they leave their strategy, with weights that make up for who does |

Both can be right. Name the primary one. The gap between them is often the finding.

**Simply censoring people when they switch is biased,** if the reason also affects the outcome: people switch because they do badly. That is what the weights are for. Dropping switchers, or grouping people by what they ended up taking, is worse: they had to survive long enough to get there.

## Strategies

| Strategy | Treatment it prescribes |
|---|---|
| Stay on A, against stay on B (`a` = 1 on A) | Always 1, always 0 |
| Start within 3 intervals, then anything | Free until the 3rd interval, then 1 if not started. Free afterwards |
| Never start | Always 0 |
| Switch only if pressure is 160 or more | 1 if pressure is 160 or more, else 0 |
| Stopping is allowed after a side effect | Free after a side effect, else 1 |

"Free" means either is fine, and nobody is dropped for that choice.

**The grace period solves an old problem.** On day one, nobody can tell who will start next month. Here everyone counts toward **every** strategy they haven't broken yet, so no one's group depends on the future. Papers call this cloning, censoring and weighting. "Start within 3" then means: those who start early do so as they do now.

| Assumption | Check | If it fails |
|---|---|---|
| Reasons for switching that affect the outcome are recorded | Argue. This is the weak point: "felt worse" is rarely in the data | Report as started too, and `bias.md` |
| Reasons for leaving are recorded | Same. Leaving and switching have different causes, so they have separate models | A worst case, as S |
| Enough people keep to each strategy | `support` | A grace period, a shorter horizon, or a strategy that allows more |

**Always validate by simulation.** Let people switch for a reason that also affects the outcome.

## Traps
- Death isn't leaving. If it prevents the outcome, decide in the plan: count it in the outcome, or report it beside the result (`competing-risks`). Treating it as leaving asks "if nobody died"
- The end of the records isn't leaving for a reason, but it still counts as censoring. Put calendar time in the model for leaving
- Choose the grace period before looking at outcomes, and try one other as S
