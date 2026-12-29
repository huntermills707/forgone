# Hidden bias, in numbers

After the main result: what would it take to be wrong? Pick what fits the biggest doubt, and plan it as an S item or name it in the plan. These describe possibilities. They don't correct the result.

## An unrecorded cause
**How strong would it have to be?** The E-value is the risk ratio that something unrecorded would need with **both** exposure and outcome to explain the result away. For a risk ratio RR above 1 it is RR + √(RR × (RR − 1)). Below 1, use 1/RR first. Work it out for the interval's nearer end too. If the interval already includes no effect, skip the E-value, since there is nothing to explain away. Ask instead whether bias could be hiding an effect. To test another value than 1, such as the smallest effect that matters, use the ratio of the two. Convert other measures first, odds and hazard ratios too if over about 15% have the outcome.

Compare it with something real: how strongly do your **recorded** confounders relate to both? **Compute both links,** as risk ratios. A confounder tied by a to the exposure and b to the outcome can shift the result by at most a × b / (a + b − 1): with 1.3 and 1.6 that is only 1.09. An E-value of 1.3 is weak if age has 2. There is no cutoff.

**What if it is a particular thing?** Better, when you can name it: take its share in each group and its risk ratio r, and divide the result by (r·p₁ + 1 − p₁) / (r·p₀ + 1 − p₀). Tabulate plausible combinations. Take the values from the literature, and say where they come from.

## An outcome recorded imperfectly
Correct each group's risk as (observed + specificity − 1) / (sensitivity + specificity − 1), over a plausible range, with sampling error.

- **Same errors in both groups:** a ratio usually moves toward 1, so the real effect is larger. With a rare outcome, **specificity** matters most: a few false cases swamp the real ones
- **Different errors,** as when one group is watched more closely: it can go either way

## Negative controls: a test, not a calculation
Run the same model on something the exposure **can't** affect, but the same hidden causes would.
- **Outcome:** a drug for sleep and later ingrown toenails
- **Exposure:** something similar that can't work, or the same exposure after the outcome

Near no effect: some reassurance. A clear "effect": the design is letting bias through, and the main result has at least that problem. Plan it before relating the outcome to anything, as an S item, and ask if there are enough events to see anything.

## How to report it
"To explain this away, something unrecorded would have to raise both the chance of drug A and the risk of a fall by 2.2 times. Age, the strongest recorded cause, does so by about 1.5." Then say what is most likely missing.

Not covered: exposure recorded wrongly, and several biases at once (probabilistic bias analysis, R `episensr`). Say so if they matter most.
