# Preprocessing

Only choices that could change the answer go in the plan as P items. Renaming columns doesn't.

| Step | Decide and justify | Common mistake |
|---|---|---|
| **Joins** | The key, and the expected row count after | Duplicate keys silently multiply rows. Check counts before and after |
| **Unit of analysis** | One row per what? | Treating repeated visits as separate people |
| **Time zero** | When does follow-up start for each group? | Exposure defined after follow-up starts (immortal time) |
| **Exposure and outcome windows** | Dates, and what counts | A covariate measured after exposure |
| **Derived variables** | The formula, and why | Dividing by a noisy quantity |
| **Cut points** | Keep it continuous unless a threshold is meaningful | Choosing the cut by its p-value. A median split wastes data |
| **Transformations** | Because of the model or the units, not to pass a test | A log changes the question to ratios. log(x + 1) depends on the units |
| **Rare categories** | Merge by meaning, before seeing the outcome | Merging the ones that look alike in the results |
| **Outliers** | Fix errors. Keep real values, and use a robust method or a sensitivity analysis | Deleting points because they are far away |
| **Several sources** | What wins when they disagree | Mixing definitions or periods without a flag |

- Centering and scaling don't change an effect's meaning if you convert back. Do it for interpretation or convergence.
- **Fixes found in QA** (codes that mean missing, mixed spellings, mixed units, duplicates) are P items only if there was a choice. "999 set to missing" can go in one item listing all plain fixes. Do them in code in `src/`, never by hand in the file
- Report how many rows each step removes. A reviewer should be able to follow the count from raw file to analysis.
- Put reusable code in `src/`, and the decision with its evidence in the notebook.
- A step invented after seeing results is an amendment.
