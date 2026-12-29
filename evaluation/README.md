# Does the skill help?

48 fresh agents each analyzed one of four simulated datasets: half with the skill, half without. Each dataset hides one main flaw. The [protocol](protocol.md) and the bar for success were written before the runs, and later changes to it are recorded as amendments.

**With the skill, 21 of 24 reports found the flaw and based their answer on an analysis that dealt with it. Without it, 8 of 24 did.**

| Model | With the skill | Without | Average tokens, with / without |
|---|---|---|---|
| Opus | 7 of 8 | 4 of 8 | 97k / 47k |
| Sonnet | 8 of 8 | 3 of 8 | 104k / 51k |
| Haiku | 6 of 8 | 1 of 8 | 135k / 44k |

| Dataset | Main flaw | With | Without |
|---|---|---|---|
| `bp` | Six-month pressure curves with starting pressure | 6 of 6 | 0 of 6 |
| `heart` | The drug's effect changes over time | 6 of 6 | 2 of 6 |
| `asthma` | Attacks are U-shaped in age | 5 of 6 | 1 of 6 |
| `knee` | One site entered its scores upside down | 4 of 6 | 5 of 6 |

The bar was a lead of 3 out of 8 for a model. All three met it, Opus only just, which the protocol calls weak evidence.

## Limits

- **The answers themselves were hardly better.** The main interval contained the truth in 22 of 24 reports with the skill and 23 of 24 without. The gain was in sounder models, and in saying what was chosen after seeing results (24 of 24 against 17 of 24)
- **It didn't win on `knee`,** the only dataset that wasn't used while improving the skill
- **A success needed the flaw to be named.** Three Opus asthma reports (two without the skill, one with) and one Sonnet report without it fitted the age curve but never said so, and count as misses. Counting only whether it was dealt with, and including that Sonnet run, the totals are 22 and 11, and Opus leads 8 to 6. This count was added after seeing the grades
- **The test is small and not independent.** The skill's author, with Claude, made the data and the score sheet. The graders were Claude agents, one per dataset, who weren't told which reports used the skill, though the style of a report may have given it away
- **It says nothing about most of the model and plot guides.** 16 of 39 were never opened, because these data didn't need them

## What changed as a result

On `knee`, Haiku failed both times with the skill. One run never noticed the odd site. The other found it and stopped, because the skill said to stop when data look wrong. The skill now says to compare sites during the first look, and to correct or leave out bad data and lead with that result. It also says to validate the main model before running sensitivity analyses.

Four new Haiku runs on fresh data with the same kind of flaw (`knee2`) all found it and led with a corrected answer: 6.5 or 6.6 points, where the truth is 6. That shows the fix works for this flaw, which the new wording describes. It doesn't show it for others. Two of the four also printed scores by site and group before planning, so that rule was made stricter afterwards. The stricter wording hasn't been tested.

## Files

- `data/`: each dataset as the agents got it, and its true values (`.json`)
- `reports/`: the reports as graded, with mentions of the skill, file paths and images removed. The `retest-` reports are the four new runs, checked by Claude and not blind
- `grades.csv`: every grade, with the words that decided it
