# "For whom does it work?"

People nearly always ask this, and a subgroup that looks good is nearly always there: with 17 groups and no effect at all, at least one has p < 0.05 more often than not.

1. **Average effect first,** as its own confirmatory question.
2. **Test whether the effect differs,** not whether each group is significant. One interaction per characteristic, or one joint test of all of them. "Significant in women, not in men" is not a difference.
3. **Confirmatory only if named in advance** for a reason, with a direction. One or two at most. Several go in one family. If they are all primary, say why in the question's `several_models` field.
4. **Report every group you looked at,** as an exploratory question, in one figure with the overall effect as a line. Never only the good ones.
5. **Power is low.** Detecting a difference between groups takes about four times the sample needed for an average effect of the same size, or more. Say so before looking.
6. **Several categories** (site, age band) need a joint test with no single estimate. Log the p-value, with the statistic as `estimate`, no `se`, and `scale="F statistic"`. For the swap test, use one contrast from the same fit.

**Wording:** "hints that need a new test", with one or two groups to name in advance next time. Not "works for night shift".
