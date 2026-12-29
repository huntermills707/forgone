# Hidden bias, in numbers

After the main result: what would it take to be wrong? Pick what fits the biggest doubt, and plan it as an S item or name it in the plan. These describe possibilities. They don't correct the result.

## An unrecorded cause
**How strong would it have to be?** `sp.evalue(1.42, 1.20, 1.68, "hazard ratio")` gives the E-value: the risk ratio that something unrecorded would need with **both** exposure and outcome to explain the result away. `common=True` if over about 15% have the outcome.

Compare it with something real: how strongly do your **recorded** confounders relate to both? An E-value of 1.3 is weak if age has 2. There is no cutoff.

**What if it is a particular thing?** Better, when you can name it: `sp.hidden_confounder(1.42, 1.20, 1.68, share_exposed=[.3, .4], share_unexposed=.2, risk_ratio=[1.5, 2, 3])` shows the result corrected for each combination. Take the values from the literature, and say where they come from.

## An outcome recorded imperfectly
`sp.misrecorded_outcome(risk_exposed, n, risk_unexposed, n, sensitivity=(.7, .85), specificity=(.98, 1), same=True)`

- **Same errors in both groups:** a ratio usually moves toward 1, so the real effect is larger. With a rare outcome, **specificity** matters most: a few false cases swamp the real ones
- **`same=False`** when one group is watched more closely. Then it can go either way

## Negative controls: a test, not a calculation
Run the same model on something the exposure **can't** affect, but the same hidden causes would.
- **Outcome:** a drug for sleep and later ingrown toenails
- **Exposure:** something similar that can't work, or the same exposure after the outcome

Near no effect: some reassurance. A clear "effect": the design is letting bias through, and the main result has at least that problem. Plan it before the lock, as an S item, and ask if there are enough events to see anything.

## How to report it
"To explain this away, something unrecorded would have to raise both the chance of drug A and the risk of a fall by 2.2 times. Age, the strongest recorded cause, does so by about 1.5." Then say what is most likely missing.

Not covered: exposure recorded wrongly, and several biases at once (probabilistic bias analysis, R `episensr`). Say so if they matter most.
