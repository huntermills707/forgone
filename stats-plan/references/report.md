# Report and final check

1. Write `notebooks/99-report.qmd`. Keep the three generated sections (`results_table`, `amendments_table`, `disclosures`). They come from the logs, so they can't leave anything out.
2. Answer each confirmatory question first, by id: estimate, interval, then what it means in practice against the smallest effect worth caring about.
3. Put numbers in sentences with `sp.quote("M1")`, which gives the logged estimate and interval. The final check compares typed estimates, intervals and p-values with the log, and stops at one that matches nothing. It can't catch a right number in a wrong sentence, or a wrong claim about a threshold.
4. Use the **adjusted** p-value for confirmatory questions.
5. Mention unplanned fits by id (F7), and call them exploratory. Suggest what new data would confirm them.
6. State what was planned but couldn't be answered, and why.
7. Not Python or R? See the end of `languages.md`.
8. `quarto render`, then `python tools/statplan.py check --final`. Fix every problem. Mention any remaining warning in the report.

## Wording
- A large p-value means the study didn't detect an effect. Give the interval and say what it rules out, not "no effect".
- With observational data, say "associated with", unless the design and stated assumptions support cause. Say which assumption is weakest.
- "Exploratory" results suggest. They don't show or confirm.

## What the check can't see
It compares the plan, data, code, logs and report. Clean means they agree with each other. It doesn't know whether the question is right, whether an adjustment variable belongs, or whether someone looked at the data elsewhere. Say this if someone treats a clean check as proof.

Read the rendered site once from top to bottom, as a reviewer would.

## What the final check compares
Every result with **the data files, the code in `src/` and in the notebooks, the files in `tools/`, and the method in the plan** it came from. Words in a notebook don't count. Fake-data tests are compared with the notebooks that log such tests, one by one. If any of them changed since, it names the results and asks for a new render. The report prints a record number that ties a copy of it to the project.

Software versions are written to `requirements.lock.txt` (`r-versions.txt` in R, `NAME-versions.txt` for others) at the lock. A later difference is a warning: render again, and if the results hold, `statplan.py freeze`.

