# Event study: pre-trends

Checks: is parallel trends plausible for difference-in-differences? Judge the coefficients **before** treatment. Post-treatment ones are the effect.

## Read it
1. Find the reference period (fixed at 0 with no interval, usually −1).
2. **Fit a line by eye through the pre-period points**, including the reference. Slope = change per period.
3. **Carry the line forward** to the middle of the post-period. This is the bias if the trend simply continued.
4. Compare it with the average post-treatment coefficient: **bias share = carried-forward value / average effect**.
5. **Can the plot rule out a harmful trend?** Compare the half-width of the pre-period intervals with the average effect.

## Normal wobble
Each pre-period point varies within its interval. A pattern is beyond noise if several points on the far side miss 0 the same way, or if they rise or fall steadily by more than one interval half-width overall.

## Size
Bias share under 20% small, 20–50% moderate, over 50% large. If pre-trends run opposite to the effect, the effect is understated: report that.

**Can't tell:** pre-period intervals about as wide as the effect. "No significant pre-trend" then means nothing, because a trend large enough to explain the whole effect would not be detected.

## Traps
- **All pre-period intervals covering 0 is not evidence of parallel trends** by itself. Always do step 5.
- **A jump just before treatment** may be anticipation, or a dip that led to treatment.
- **End points that pool** many distant periods can jump for that reason alone.
- **Staggered adoption** with ordinary two-way fixed effects can create or hide pre-trends. Ask which estimator was used.
- Parallel pre-trends don't guarantee parallel trends afterwards. The assumption is about what can't be seen.

## Consequences and fixes
A continuing trend biases the effect directly. Consider sensitivity analysis that allows bounded trend violations (Rambachan and Roth, "honest DiD"), a better comparison group, or group-specific trends, which cost power.

## The numbers beside it
`diagnose.py eventstudy`: the earlier trend carried forward, as a share of the effect. A joint test of the early coefficients is weak: passing it proves little.

## Lean on
**Both.** Ask whether the plot **could** show a harmful trend. If the intervals are as wide as the effect, log "cant_tell", whatever the test says.
