# Any language

The rules are in one place, `tools/statplan.py`, and every language calls it. It needs Python 3.10 or later and nothing else, unless the data file isn't CSV (then pandas) or you use `tools/diagnose.py` for figures (then numpy, pandas and matplotlib).

`python scripts/statplan.py init DIR --language NAME`. For several, name them in the plan: `language: stata, r`.

| Language | Client | State |
|---|---|---|
| Python | `import statplan as sp` | Tested, with code for every model class |
| R | `source("tools/statplan.R")` | Tested, with code for every model class |
| Julia | `include("tools/statplan.jl"); using .Statplan` | Client tested. No model code |
| Stata | `do tools/statplan.do` | **Never run in Stata.** Written from the documentation. No model code |
| SAS | `%include "tools/statplan.sas";` | **Never run in SAS.** Written from the documentation. No model code |
| Anything else | `statplan.py call`, below | The bridge is tested |

**Say so to the person** when a client is untested or there is no model code. Then compare the first entries in `models.csv` with what the software printed. Without model code, `settings.md` and the fake-data test matter more, not less.

## Calling it from anywhere
Write one `name=value` per line to a file, and run it. Nothing needs quoting, whatever the text contains:

```
item=M1
estimate=-5.2
se=0.8
p=0.0001
n=400
spec=sbp6 ~ coach + sbp0
scale=mean difference
```
```
python3 tools/statplan.py call log_fit --args work/args.txt --result work/answer.txt
```
The answer file starts with `ok` or `error`, then the text, for software that can't see an exit code. Short calls fit on the command line: `call quote item=M1`. JSON on standard input works too.

| Write | Means |
|---|---|
| `se=`, `se=.`, `se=NA` | Not given |
| `estimates=@work/sim.csv:b` | A column of a CSV file |
| `intervals=@work/sim.csv:low,high` | Two columns, as pairs |
| `steps=@work/cohort.csv` | A whole CSV file, as rows |

| Function | For |
|---|---|
| `data` | `item`, `outcome`, `why`, `explore`, `out`, `blank_missing`. Writes a CSV file with what may be seen. **The only way to read planned data** |
| `outcome_shape` | The outcome's overall distribution, before the lock |
| `log_fit`, `log_check`, `log_simulation`, `log_swap_test` | The log. Arguments as in the other guides |
| `log_cohort` | Eligibility counts: `steps`, with columns `step` and `left`. The first row is everyone |
| `log_versions` | `language=stata`, `versions=stata 18.0, reghdfe 6.12.3`. Then `statplan.py freeze` |
| `quote`, `method_id`, `validation_status` | One result as text, a method's id, whether it is validated |
| `pool`, `evalue`, `hidden_confounder`, `misrecorded_outcome` | Small calculations |

`contrast`, `bootstrap` and `baseline` exist in Python and R only. Use the software's own (`margins`, `bootstrap` in Stata), and validate the whole chain.

## The report, without notebooks
Python and R run inside the notebooks. For the others, the analysis is a script in `src/`, and the pages hold words, figures and generated sections:

1. Run the script, from the project folder. It logs everything.
2. `quarto render`. It first writes `work/sections/*.md` and `_variables.yml` from the logs, and the pages include them. `{{< var fit.M1 >}}` in a sentence gives the logged estimate and interval.

After changing data or code, do both again. The final check notices if either was forgotten.

## Adding a language
1. An entry in `scripts/languages.json`: file extensions, client, the file for its versions, and `versions`, a command that prints `name version` lines, if there is one.
2. A client, if calling the bridge by hand is tedious. It should only write arguments and read the answer. **Never put a rule in a client:** then two languages could disagree.
3. For model code, a folder `references/code/NAME/`, tested against the same simulated data as the others.

Until the client has been run in the real software, its `status` must say so.
