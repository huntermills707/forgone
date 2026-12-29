# analysis-spec

A [Claude skill](https://code.claude.com/docs/en/skills) that brings spec-driven design to statistical programming. You develop an idea into a plan, run it, and validate the fitted models by reading diagnostic plots and tests. When an assumption fails, the plan is amended and the analysis runs again.

```mermaid
flowchart LR
    idea([Idea]) --> plan[Plan]
    plan --> execute[Execute]
    execute --> validate{Validate}
    validate -->|holds| report([Report])
    validate -->|fails| amend[Amend]
    amend --> plan
```

## The idea

In spec-driven design, as practiced in software with tools such as [OpenSpec](https://github.com/Fission-AI/OpenSpec), people and AI agree on a written spec before any code is written, and changes go through the spec first. Here, the analysis plan is the spec:

| Spec-driven design | Here |
|---|---|
| Agree on the spec before writing code | Approve and commit `plan.md` before running the analysis |
| Acceptance criteria | The model's assumptions, each with a plot, a number and what counts as failing |
| Test the code against the spec | Validate the fitted model: read the plots, then the numbers, and give a verdict |
| Propose a change to the spec, then implement it | Amend the plan, then run and validate again |

**Validation is the core.** Code that runs without errors can still fit the wrong model. A fit isn't treated as a result until its plots have been looked at and its assumptions judged. Because plots can't reveal a flawed design, the plan itself is reviewed before anything runs. A failed check is one of the main reasons to amend the plan, along with data that aren't as expected, mistakes, and surprising results.

Statistics adds one concern: a plan changed after seeing the results can be bent to fit them. So each amendment records what had already been seen.

OpenSpec isn't required. If your project uses it, the skill includes an OpenSpec schema that makes each amendment a change with its own tasks.

## Does it help?

In a [test](evaluation/) with 48 fresh agents on simulated data, 21 of 24 agents using the skill found the main flaw in their data and dealt with it, against 8 of 24 without it. Smaller models gained more than Opus. It used 2 to 3 times the tokens, and the final intervals contained the truth about equally often either way.

## Scope

It is for inference: estimating an effect or testing a hypothesis. It doesn't cover predictive modeling, or designing a new study (sample size, randomization). It works in any language: Claude writes the code from the current documentation. The rules are instructions, not enforced guarantees.

## Install

**Claude Code:**

```sh
git clone https://github.com/huntermills707/forgone
mkdir -p ~/.claude/skills
cp -r forgone/analysis-spec ~/.claude/skills/
```

**Claude app:** upload `analysis-spec.skill` where you manage skills.

Then ask for what you need, such as "Help me plan an analysis of whether coaching lowered blood pressure in `clinic.csv`."

## What's here

| Path | Contents |
|---|---|
| `analysis-spec/SKILL.md` | The workflow |
| `analysis-spec/assets/plan.md` | The plan template |
| `analysis-spec/assets/openspec/` | An optional OpenSpec schema |
| `analysis-spec/references/` | A guide for each phase, loaded only when needed |
| `analysis-spec/references/models/` | 19 model classes: when to use each, its assumptions, how to check them, and what to do if they fail |
| `analysis-spec/references/plots/` | 20 diagnostic plots: how to read each, what noise looks like, and how large a departure matters |
| `analysis-spec.skill` | The same, packaged for upload |
| [`heart-failure-example/`](heart-failure-example/) | A full study made by an agent using this skill, on simulated patients, compared with the truth |
| [`evaluation/`](evaluation/) | The test with and without the skill: protocol, data, reports, grades and limits |

After committing a change to `analysis-spec/`, rebuild the package and commit it:

```sh
git archive --format=zip -o analysis-spec.skill HEAD analysis-spec
```

## License

[MIT](LICENSE)
