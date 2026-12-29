# Designing the study from data you already have

For questions about an effect. A description or a simple randomized dataset needs little of this: use the parts that apply. **Errors here can't be fixed by a better model.**

## 1. The trial you wish you could run
Fill in the table under *Target trial* in the plan. Where the two columns differ, that is a limitation or a design choice.

| | The ideal trial | What these data allow |
|---|---|---|
| **Eligible** | Who would be enrolled | Which rows, judged only on what was known at the start |
| **Compared** | Start A, or start B | How A and B are recognized in the records |
| **Assigned** | By lottery | Not random: which causes of the choice are recorded? |
| **Start** | The day of assignment | **The same kind of moment for everyone** |
| **Follow-up** | Until the outcome, or a fixed time | Until the outcome, the end of the records, or leaving |
| **Outcome** | Measured the same way in both groups | How it gets recorded, and by whom |
| **Contrast** | As assigned, or as actually taken | Usually "started A" against "started B". As taken: `models/treatment-switching.md` |

Three choices that prevent most bias:
- **Eligibility, assignment and start of follow-up happen at the same moment.** If follow-up starts before the exposure is known, people had to survive to be exposed. If it starts after, early harms are missed
- **New users, not current users.** People still on a treatment are the ones it suited
- **Compare with an alternative choice,** not with nothing, if there is one. People who get no treatment differ in more ways

## 2. Do the variables mean what they say?
A column called `diabetes` may mean one billing code, ever. For the exposure, the outcome and the main confounders, write a V item: what it should **mean**, what it is **built from**, and **when it would be wrong**. If the file doesn't say, write "not documented". Then ask: is it wrong **equally often in both groups**? If one group is seen more often, more gets recorded.

## 3. What to adjust for: draw the causes
Write arrows in the plan, one line each. A star marks something that isn't in the data:

```
age, frailty* -> drug
age, frailty* -> fall
drug -> fall
```

Give the question an `exposure` and an `outcome_variable`, and each model `adjusts_for`, all with the same names. Then `python tools/statplan.py causes` says which sets are enough, what not to adjust for, and what no recorded variable can fix. `sp.causes_figure()` draws it.

- **Draw what is known about the world, not what the data show.** Ask the person, or use the literature. Don't pick confounders by p-value
- **Leaving out an arrow is the strong claim,** not drawing it
- **Things that change over time** need a name per moment: `pain_before`, `pain_after`
- **An exposure decided more than once** needs one per decision: `exposure: drug0, drug1`. `causes` then checks each decision with what was known by then, and says if ordinary regression can't work: `models/time-varying.md`
- **Never adjust for** what comes after the exposure, or for a common effect of two causes, however well it predicts
- The tool follows the arrows. It can't know if they are right. If two drawings are plausible, use the second as an S item

## 4. Next
Who is in the study, counted: `cohort.md`. What an unrecorded cause could do: `bias.md`.
