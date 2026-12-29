# stats-plan

A [Claude skill](https://code.claude.com/docs/en/skills) for planning, validating, running and reporting a statistical analysis of data you already have. The plan is locked before the outcome is opened, and every later change is recorded with its reason and what had already been seen.

It is for inference: estimating an effect or testing a hypothesis. It doesn't cover predictive modeling, or designing a new study (sample size, randomization).

## How it works

**plan → validate → lock → execute → amend if needed → report**

- `plan.md` holds the questions, data, exclusions, models, checks and fallbacks.
- Outcome values stay hidden by the project's loader until the plan is locked and its methods are validated, with a swap test or simulated data.
- Every fit, assumption check and amendment is logged, and the report's tables are generated from those logs.
- A person approves the plan and each amendment, or Claude works autonomously and records what it decided.

It assumes good faith. The tools make honest work easy to show, but they can't stop someone from reading the raw file another way.

## Install

**Claude Code:** clone this repository, then copy the skill folder:

```sh
mkdir -p ~/.claude/skills
cp -r stats-plan ~/.claude/skills/
```

**Claude app:** upload `stats-plan.skill` where you manage skills.

Then ask for what you need, such as "Help me plan an analysis of whether coaching lowered blood pressure in `clinic.csv`."

## Requirements

- Python 3.10 or later. The core tools use only the standard library. Python analyses, figures and non-CSV data also need pandas, numpy, scipy, statsmodels and matplotlib, and some model classes need more packages.
- [Quarto](https://quarto.org) to render the report.
- For analyses in another language, that language:

| Language | State |
|---|---|
| Python, R | Tested, with code for every model class |
| Julia | Client tested, no model code |
| Stata, SAS | Clients written from the documentation and **never run in Stata or SAS**, no model code |
| Others | Through the command line: see [languages.md](stats-plan/references/languages.md) |

## What's here

| Path | Contents |
|---|---|
| `stats-plan/` | The skill's source: `SKILL.md`, guides, scripts, templates and tests |
| `stats-plan.skill` | The same, packaged for upload |
| `records-study-example/` | A finished study built from simulated patient records |
| `records-study-example.zip` | The example with its rendered pages. Unzip it and open `_site/index.html` |

The example was made with an earlier version of the tools and keeps its own copy of them. It shows what a finished project looks like, but doesn't pass the current version's checks.

## Development

Run the tests after changing anything in `stats-plan/scripts/`:

```sh
pip install pandas numpy scipy statsmodels matplotlib pytest pytest-xdist
pytest -n auto stats-plan/tests
```

The R and Julia tests are skipped if those programs aren't installed. The R tests need the `jsonlite` package.

`stats-plan.skill` isn't rebuilt automatically. After committing a change to `stats-plan/`, rebuild it from the committed files, then commit the package:

```sh
git archive --format=zip -o stats-plan.skill HEAD stats-plan
```

## License

[MIT](LICENSE)
