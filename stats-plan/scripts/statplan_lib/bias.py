"""Hidden bias, in numbers."""

import math

from .store import PlanError


def evalue(estimate, low, high, scale, common=False, sd=None):
    """How strongly would something unrecorded have to be tied to both exposure and outcome (risk ratio) to explain the result away?
    scale: risk ratio, rate ratio, hazard ratio, odds ratio (common=True if over about 15% have the outcome), or mean difference (give sd). Ratios, not logs."""
    if scale == "mean difference":
        if not sd:
            raise PlanError("Give sd=, the outcome's standard deviation.")
        rr = [math.exp(0.91 * v / sd) for v in (estimate, low, high)]
    else:
        if min(estimate, low, high) <= 0:
            raise PlanError("Give ratios, not logs.")
        if scale not in ("risk ratio", "rate ratio", "hazard ratio", "odds ratio"):
            raise PlanError(
                "scale must be risk ratio, rate ratio, hazard ratio, odds ratio or mean difference."
            )
        g = (
            (lambda v: math.sqrt(v))
            if common and scale == "odds ratio"
            else (lambda v: (1 - 0.5 ** math.sqrt(v)) / (1 - 0.5 ** math.sqrt(1 / v)))
            if common and scale == "hazard ratio"
            else (lambda v: v)
        )
        rr = [g(v) for v in (estimate, low, high)]
    e = lambda v: (lambda w: w + math.sqrt(w * (w - 1)))(v if v >= 1 else 1 / v)
    near = rr[1] if rr[0] >= 1 else rr[2]
    crosses = rr[1] <= 1 <= rr[2]
    return dict(estimate=round(e(rr[0]), 2), interval=1.0 if crosses else round(e(near), 2))


def hidden_confounder(estimate, low, high, share_exposed, share_unexposed, risk_ratio):
    """Result corrected for one unrecorded yes/no cause: its share in each group, and how much it multiplies the outcome's risk. Lists try every combination."""
    L = lambda v: list(v) if isinstance(v, (list, tuple)) else [v]
    out = []
    for a in L(share_exposed):
        for b in L(share_unexposed):
            for r in L(risk_ratio):
                k = (r * a + 1 - a) / (r * b + 1 - b)
                out.append(
                    {
                        "share, exposed": a,
                        "share, unexposed": b,
                        "its risk ratio": r,
                        "corrected": round(estimate / k, 3),
                        "low": round(low / k, 3),
                        "high": round(high / k, 3),
                    }
                )
    return out


def misrecorded_outcome(
    risk_exposed,
    n_exposed,
    risk_unexposed,
    n_unexposed,
    sensitivity,
    specificity,
    same=True,
    draws=20000,
    seed=1,
):
    """Risk ratio and difference if the outcome is recorded imperfectly. sensitivity, specificity: a value or a (low, high) range.
    same=False draws them separately for each group, as when one group is watched more closely. Includes sampling error."""
    import random

    g = random.Random(seed)
    pick = lambda v: g.uniform(*v) if isinstance(v, (list, tuple)) else v
    R, D = [], []
    bad = 0
    for _ in range(draws):
        s, c = pick(sensitivity), pick(specificity)
        s0, c0 = (s, c) if same else (pick(sensitivity), pick(specificity))
        q = [
            min(max(g.gauss(p, math.sqrt(p * (1 - p) / n)), 0), 1)
            for p, n in ((risk_exposed, n_exposed), (risk_unexposed, n_unexposed))
        ]
        t = [
            (q[0] + c - 1) / (s + c - 1) if s + c > 1 else -1,
            (q[1] + c0 - 1) / (s0 + c0 - 1) if s0 + c0 > 1 else -1,
        ]
        if not all(0 < x < 1 for x in t):
            bad += 1
            continue
        R.append(t[0] / t[1])
        D.append(t[0] - t[1])
    if bad > 0.2 * draws:
        raise PlanError(
            f"{bad / draws:.0%} of the draws are impossible: with that specificity there would be more false cases than recorded ones. Use a higher specificity."
        )
    R.sort()
    D.sort()
    q = lambda v, p: round(v[int(p * (len(v) - 1))], 4)
    return dict(
        risk_ratio=q(R, 0.5),
        rr_low=q(R, 0.025),
        rr_high=q(R, 0.975),
        risk_difference=q(D, 0.5),
        rd_low=q(D, 0.025),
        rd_high=q(D, 0.975),
        impossible_draws=f"{bad / draws:.1%}",
    )
