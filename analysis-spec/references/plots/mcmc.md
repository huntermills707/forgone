# MCMC trace and rank plots

Checks: did the chains converge and mix, so the draws represent the posterior? This says nothing about whether the model fits.

## Trace plot
1. **Agreement:** do all chains cover the same range, at the same center, throughout?
2. **Drift:** does the level at the start match the level at the end?
3. **Mixing:** good chains look like dense noise, crossing the full range every few draws. Slow waves or flat stretches mean high autocorrelation.

- Chains agree, dense noise: no clear problem
- Chains agree, but slow waves are visible: **mild**, few effective draws
- A chain sits elsewhere, drifts, or gets stuck: **serious**

**Overlapping traces:** four chains drawn on top of each other are normal. Look for one color showing alone above or below the rest.

## Rank plot
In bayesplot, a panel titled "beta, 1" is parameter beta, chain 1, so four such panels are four chains. A missing y-axis is normal there: compare bar heights with each other.

Each chain's draws are ranked among all draws. Good = every chain's histogram is flat.

| Shape | Meaning |
|---|---|
| One chain tilted or piled to one side | That chain is offset: serious |
| U-shape in one chain, hump in others | That chain has wider spread |
| Uneven, wavy bars, no consistent tilt | Slow mixing: mild |

**Normal wobble:** a bar expecting m draws varies by about ±2√m (±14 at m = 50) for independent draws, and by more with ordinary autocorrelation. If most bars stay within ±30%, treat it as flat. Large systematic departures, with bars under half or over double the expected height, are serious.

## Traps
- **One chain can't show convergence.** Chains may be stuck in different places. Answer "can't tell" and ask for at least four.
- **Warmup included** gives an early transient that is harmless. Check whether the start was discarded.
- **Many draws on a narrow plot** look like solid noise even when mixing is poor. Ask for a zoomed trace or a rank plot.
- **Heavy-tailed posteriors** show occasional spikes that return at once. That is not sticking.
- One good parameter doesn't clear the others. Variance parameters usually fail first.

## Consequences and fixes
Serious: don't use any summaries. Mild: posterior means may be fine, but tail quantiles and intervals are unreliable. Confirm with R-hat (under 1.01) and effective sample size (over 400 total). Try longer runs, stronger priors or reparameterizing. Divergences are a separate warning: ask about them.

## The numbers beside it
R-hat under 1.01, over 400 effective draws, no divergences: `diagnose.py mcmc`.

## Lean on
**Numbers decide.** Good-looking traces hide poor mixing. The **plot** shows which chain or parameter is stuck, and so what to fix.
