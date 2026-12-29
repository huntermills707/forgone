# analysis-spec

A [Claude skill](https://code.claude.com/docs/en/skills) for planning, validating, running and reporting a statistical analysis of data you already have. The plan is locked before the outcome is examined, and every later change is recorded with its reason and what had already been seen.

## The idea

This project brings spec-driven design, as practiced in software with tools such as [OpenSpec](https://github.com/Fission-AI/OpenSpec), to this kind of statistical analysis. In spec-driven design, people and AI agree on a written spec before any code is written, and changes go through the spec first. Here, the analysis plan is the spec:

| Spec-driven design | Here |
|---|---|
| Agree on the spec before writing code | Commit and tag `plan.md` before examining the outcome |
| Propose a change to the spec, then implement it | Amend the plan, then rerun the analysis |
| Check the code against the spec | Check the recorded results and the report against the plan |

Statistics adds one concern: a plan changed after seeing the results can be bent to fit them. So each amendment also records what had already been seen, and a late change usually makes the result exploratory.

OpenSpec isn't required. If your project uses it, each amendment becomes a change proposal.

## Scope

It is for inference: estimating an effect or testing a hypothesis. It doesn't cover predictive modeling, or designing a new study (sample size, randomization).

## How it works

**look → plan → test the method on fake data → lock → run → report**

- `plan.md` is the spec. It's committed and tagged before the outcome is related to anything.
- Changes are commits too, each with a note on why and what had been seen.
- Every fit is recorded in `results.csv`, including the ones that failed or weren't planned.

There is no framework to install: the skill is two short Markdown files, and git keeps the record. Claude writes the analysis in whatever language you use, from the current documentation. The rules are instructions, not enforced guarantees, so review the git history of anything important.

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
| `analysis-spec/references/traps.md` | Statistical mistakes that are easy to miss, read as needed |
| `analysis-spec.skill` | The same, packaged for upload |
| `records-study-example/`, `.zip` | A study on simulated records, made with an earlier, script-based version of this skill |

After committing a change to `analysis-spec/`, rebuild the package and commit it:

```sh
git archive --format=zip -o analysis-spec.skill HEAD analysis-spec
```

## License

[MIT](LICENSE)
