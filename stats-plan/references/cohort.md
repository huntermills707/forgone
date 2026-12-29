# Building the cohort, and describing it

## 1. Eligibility rules
One E item per rule, decided before the outcome is opened. Each uses **only what was known at the start of follow-up**.

- **Order matters** for the counts, not for who is left. Go from broad to specific
- **A rule about the future is a mistake:** "had at least one follow-up visit", "completed treatment", "survived 30 days". Start the clock later instead, for everyone
- **Enough history before the start** to know that someone is a new user, or free of the condition
- Missing data isn't an eligibility rule. It has its own item (I)

## 2. Apply and count
```
people = sp.cohort(d, [("E1: 65 or older", lambda d: d.age >= 65),
                       ("E2: first prescription", lambda d: d.earlier == 0)], id="person", by="drug")
sp.cohort_table()       # dropped and left at each step, by group
sp.cohort_figure()      # the flow diagram a paper needs
```
In R: `sp_cohort(d, list("E1: 65 or older" = function(d) d$age >= 65), id = "person", by = "drug")`.

**Read the counts.** One rule that drops most people, or drops one group much more, deserves a sentence: who does the answer still apply to?

## 3. Several files
Decide what one row means, then build it in `src/`: one row per person (or per start), with the start date, everything known **before** it, and the exposure. Check the row count after every join.

**When the outcome is an event in a long file** (a code in a diagnosis list), hiding a column doesn't work. Give the D item `hides: code = W19, W18`. `sp.load()` then leaves those rows out until the plan is locked. A rule that needs them, such as "no fall in the year before", is written now and applied after the lock.

**When your code builds the outcome from columns,** list those columns in `outcome` as well, so they are hidden, and say which name is built: `outcome: died_1y, death_date` with `outcome_built: died_1y`. Otherwise a name that is in no data file is taken for a spelling mistake, and nothing can be loaded or locked.

## 4. Baseline table
`sp.baseline(people, by="drug", cols=[...])`, or `sp_baseline()` in R: each group's values, the standardized difference, and what is missing. Every paper needs it.

- Include everything you adjust for, and what a reader would ask about
- **Differences over 0.1** are worth a look. **No p-values:** they measure the sample size, and the question is how different the groups are
- With weights, show it before and after: `weights="w"`
- It says nothing about what wasn't recorded
