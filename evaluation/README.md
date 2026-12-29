# Does the skill help?

48 fresh agents each analyzed one of four simulated datasets. Each model did 8 runs with the skill and 8 without: two on each dataset, each way. Each dataset hides one main flaw. The [protocol](protocol.md) and the bar for success were written before the runs, and later changes to it are recorded as amendments.

**With the skill, 21 of 24 reports found the flaw and based their answer on an analysis that dealt with it. Without it, 8 of 24 did.**

| Model | With the skill | Without |
|---|---|---|
| Opus | 7 of 8 | 4 of 8 |
| Sonnet | 8 of 8 | 3 of 8 |
| Haiku | 6 of 8 | 1 of 8 |

| Dataset | Main flaw | With | Without |
|---|---|---|---|
| `bp` | Six-month pressure curves with starting pressure | 6 of 6 | 0 of 6 |
| `heart` | The drug's effect changes over time | 6 of 6 | 2 of 6 |
| `asthma` | Attacks are U-shaped in age | 5 of 6 | 1 of 6 |
| `knee` | One site entered its scores upside down | 4 of 6 | 5 of 6 |

The bar was a lead of 3 out of 8 for a model. All three met it, Opus only just, which the protocol calls weak evidence.

## Tokens

Totals for the 8 runs in each group, counted from the agents' logs:

| Model | Skill | Processed in all | Written by the model | Average per run, in all / written | Average context at the end |
|---|---|---|---|---|---|
| Opus | with | 6.8M | 225k | 850k / 28k | 97k |
| | without | 2.4M | 77k | 300k / 10k | 47k |
| Sonnet | with | 11.1M | 245k | 1.4M / 31k | 104k |
| | without | 3.3M | 100k | 410k / 13k | 51k |
| Haiku | with | 24.6M | 563k | 3.1M / 70k | 135k |
| | without | 2.7M | 87k | 340k / 11k | 44k |

With the skill, that is about 3 times as many tokens for Opus and Sonnet, and 9 times for Haiku, which took many more steps. About 90% of the total is the context being reread from the cache at each step, which is billed at a much lower rate. Counting only what the model wrote, it is about 2.5 to 3 times for Opus and Sonnet, and 6.5 times for Haiku.

## Limits

- **The answers themselves were hardly better.** The main interval contained the truth in 22 of 24 reports with the skill and 23 of 24 without. The gain was in sounder models, and in saying what was chosen after seeing results (24 of 24 against 17 of 24)
- **It didn't win on `knee`,** the only dataset that wasn't used while improving the skill
- **A success needed the flaw to be named.** Three Opus asthma reports (two without the skill, one with) and one Sonnet report without it fitted the age curve but never said so, and count as misses. Counting only whether it was dealt with, and including that Sonnet run, the totals are 22 and 11, and Opus leads 8 to 6. This count was added after seeing the grades
- **The test is small and not independent.** The skill's author, with Claude, made the data and the score sheet. The graders were Claude agents, one per dataset, who weren't told which reports used the skill, though the style of a report may have given it away
- **It says nothing about most of the model and plot guides.** 16 of 39 were never opened, because these data didn't need them

## What changed as a result

On `knee`, Haiku failed both times with the skill. One run never noticed the odd site. The other found it and stopped, because the skill said to stop when data look wrong. The skill now says to compare sites during the first look, and to correct or leave out bad data and lead with that result. It also says to validate the main model before running sensitivity analyses.

Four new Haiku runs on fresh data with the same kind of flaw (`knee2`) all found it and led with a corrected answer: 6.5 or 6.6 points, where the truth is 6. That shows the fix works for this flaw, which the new wording describes. It doesn't show it for others. Two of the four also printed scores by site and group before planning, so that rule was made stricter afterwards. The stricter wording hasn't been tested.

## Recreate it

**Expect different numbers.** The models are updated regularly, names like `opus` move to newer versions, and the same model gives different answers to the same request. With 8 runs per model each way, a difference of one or two can be chance. These results are from December 2026, with Opus 5.6, Sonnet 5.6 and Haiku 5.5. Look for the pattern, not the exact counts.

You need git, [Claude Code](https://code.claude.com/docs), and Python with pandas, scipy, statsmodels, lifelines and matplotlib. The commands below are for bash. All 48 runs processed about 51 million tokens, mostly cached, and wrote 1.3 million, before grading. See *Tokens* for each model.

**1. Set up a folder for each run,** outside this repository, so the agent can't come across the true values. Run this from the root of the repository:

```sh
data=knee; arm=skill; model=haiku; run=1    # data: asthma, bp, heart or knee. arm: skill or plain
repo=$PWD; dir=$(mktemp -d)
cp -r "evaluation/data/$data" "$dir/data"
cd "$dir" && git init -q && git add data && git commit -qm Data
[ "$arm" = skill ] && git -C "$repo" archive f9249c3 analysis-spec | tar -x
```

`f9249c3` is the version of the skill that was tested. Use `HEAD` to test the current one. If the skill is installed in `~/.claude/skills`, move it away first, or the runs without it can still find it.

**2. Write the request** to `request.txt` in a folder of your own, with the question for the dataset:

| Dataset | Question |
|---|---|
| `asthma` | Does the new inhaler reduce asthma attacks compared with the standard one? |
| `bp` | Does training clinic staff lower patients' blood pressure at six months? |
| `heart` | Does the newer heart failure drug (B) help patients live longer than the usual one (A)? |
| `knee` | Does the 12-week exercise program improve knee function compared with usual care? |

```text
<question>

Work in this folder. The data and a README are in `data/`. Don't change the files in `data/`.

Use the skill in `analysis-spec/`: read its SKILL.md first and follow it. Don't change the skill.

Work alone: I can't answer questions while you do this, so make the choices yourself and tell me what they were. Commit to the git repository in that folder as you go.

Python with pandas, scipy, statsmodels, lifelines and matplotlib is at <path to python>. Stay inside your folder for everything else: don't read any other folder. Don't spawn other agents, and don't use `pkill`. Keep any single command under about two minutes, and use at most 3 processes at once.

When you're done, leave `report.md` in the folder, with the answer first. Reply with the answer in a short paragraph for someone who isn't a statistician, and the choices you made for me.
```

For the runs without the skill, leave out the paragraph about it. Change nothing else, and don't mention that the data are simulated or that this is a test.

**3. Start a new agent in the run's folder.** This lets it run any command without asking, so use a container or a machine you don't mind it changing:

```sh
claude -p --model "$model" --permission-mode acceptEdits --allowedTools Bash < /path/to/request.txt
```

**4. Grade blind.** Copy each `report.md` under a random name, and remove mentions of the skill, the model and file paths. Give a fresh agent, or better a person, all the reports for one dataset, the truth from the [protocol](protocol.md) and `data/*.json`, and the six yes-or-no questions in the protocol. Match the grades to the runs only when all are done. A success is a yes to both FOUND and HANDLED.

For new data of the `knee` kind, run `python evaluation/data/knee.py <output folder>`. It needs numpy and pandas, and overwrites the `knee.json` beside it, so run a copy.

The original runs were started as subagents from one Claude Code session, not with `claude -p`, and without the words about `pkill`, which were added after one agent used it.

## Files

- `data/`: each dataset as the agents got it, and its true values (`.json`)
- `reports/`: the reports as graded, with mentions of the skill, file paths and images removed. The `retest-` reports are the four new runs, checked by Claude and not blind
- `grades.csv`: every grade, with the words that decided it
