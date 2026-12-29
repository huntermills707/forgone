# Traps

Things that are easy to get wrong and don't announce themselves.

## Effects from observational data
- Describe the trial you wish you could run. Eligibility, assignment and start of follow-up must fall at the same moment. Groups defined by the future ("completed treatment") had to survive to qualify.
- Prefer new users over current users, and an alternative treatment over no treatment.
- Draw the causes before choosing adjustment. Adjust for common causes, never for something the exposure affects or a common effect of two causes. Leaving out an arrow is the strong claim.
- A column named `diabetes` may mean one billing code, ever. Ask whether it is wrong equally often in both groups.
- Say what an unrecorded cause would need to do to explain the result (E-value, or a named confounder with plausible values). A negative control is better when one exists.
- Difference-in-differences with staggered dates: two-way fixed effects can mislead. Instruments: F > 10 doesn't protect the interval, so report Anderson-Rubin. Don't bootstrap nearest-neighbor matching.
- Coefficients of adjustment variables aren't effects.

## Treatment that changes, or people who switch
- If treatment changes something that guides the next treatment, ordinary regression is wrong with or without adjusting for it. Use g-methods (weighting, g-computation, TMLE), with an established package.
- Censoring people when they switch is biased if they switch because of how they are doing. It needs weights. "As started" and "as taken" are different questions: name the primary.
- Look at the largest weights and how many people follow each strategy before opening the outcome.

## Time to event
- Death isn't censoring if it prevents the outcome. Use cumulative incidence, and always report the competing event: a drug can cut readmissions by killing people.
- If hazards aren't proportional, a hazard ratio is an average that can hide a reversal. Report risk or restricted mean survival at a set time.
- Repeated events: cluster errors on the person. Rows per person already reveal the outcome.

## Repeated or clustered data
- Clusters limit you, not rows. Below about 40, use a mixed model, small-sample corrections or a wild cluster bootstrap.
- GEE answers for the population, mixed models for the individual. For yes/no outcomes the numbers differ, and both are right.
- Include a random slope if the effect of interest varies within units. Omitting it makes intervals too narrow.
- Bootstrap whatever was sampled (people, clinics), and redo every step that used the data.
- Interrupted time series: model the autocorrelation. Newey-West is too narrow in short series.

## Outcome and scale
- With common outcomes, odds ratios overstate risk ratios. They also shift when covariates are added, without confounding.
- Costs and totals need means: a gamma model with a log link, not a logged outcome.
- Counts: include the follow-up offset. Rule out a missing curve or group before blaming overdispersion.
- Adjust for baseline rather than analyzing change scores.
- Don't split continuous variables, least of all at the cut with the best p-value.
- When the coefficient isn't the answer, average predictions over people, within the range they could actually have.

## Missing data
- Complete cases are fine for regression coefficients unless missingness relates to the outcome given the model's covariates. The percentage missing isn't the argument.
- When imputing, include the outcome, and match the analysis model's interactions and curves.

## Subgroups and many tests
- Test the interaction. "Significant in women, not in men" isn't a difference. It needs about four times the sample.
- Report every subgroup examined. Among many, one will look good by chance.
- An idea that came from these data can't be confirmed on the same rows. Split by person first, or call it exploratory.

## Machine learning for adjustment
- Cross-fit, with each person or site in one fold and all preprocessing inside the folds. Tune on prediction error, never on the effect.
- It fixes the shape of adjustment, not unmeasured confounding.

## Bayesian and meta-analysis
- "Flat" priors are still choices. Check prior predictions before seeing results, and vary the prior as a sensitivity analysis.
- Pooled estimates: report tau and the prediction interval, not only I². Use Hartung-Knapp intervals with few studies.

## Software
- Text categories sort alphabetically: the reference group or the event can flip silently. Code 0/1 yourself.
- Formulas drop rows with missing values without a word. Compare n.
- Joins on duplicate or missing keys multiply rows. Check counts before and after.
- GEE in some packages treats unsorted rows as separate clusters.

## Wording
- A large p-value isn't "no effect". Say what the interval rules out.
- Without a design that supports cause, write "associated with", and name the weakest assumption.
