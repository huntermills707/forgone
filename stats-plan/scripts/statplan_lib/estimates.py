"""Post-processing and uncertainty, for Python analyses."""

import math

from .store import PlanError


def pool(estimates, ses, df_complete=None):
    """Rubin's rules with the Barnard-Rubin degrees of freedom."""
    import numpy as np
    from scipy.stats import t

    q, u = np.asarray(estimates, float), np.asarray(ses, float) ** 2
    m = len(q)
    b = q.var(ddof=1)
    T = u.mean() + (1 + 1 / m) * b
    lam = (1 + 1 / m) * b / T if T else 0
    df = (m - 1) / lam**2 if lam > 1e-12 else np.inf
    if df_complete:
        obs = (df_complete + 1) / (df_complete + 3) * df_complete * (1 - lam)
        df = 1 / (1 / df + 1 / obs) if np.isfinite(df) else obs
    s = math.sqrt(T)
    c = t.ppf(0.975, df)
    return dict(
        estimate=q.mean(),
        se=s,
        low=q.mean() - c * s,
        high=q.mean() + c * s,
        p=2 * t.sf(abs(q.mean()) / s, df),
        df=float(df),
        missing_info=float(lam),
    )


def contrast(fit, df, a, b, measure="difference"):
    """Average prediction with everyone set to `a` against everyone set to `b`, e.g. contrast(fit, df, dict(x=1), dict(x=0)).
    fit: a statsmodels formula fit. Uses the fit's own (robust, clustered) covariance through the delta method. measure: difference or ratio.
    The interval is for people like those in df. Bootstrap if they should count as a random sample."""
    import numpy as np
    from scipy.stats import norm

    if measure not in ("difference", "ratio"):
        raise PlanError("measure must be difference or ratio.")
    from patsy import dmatrix

    info = getattr(fit.model.data, "design_info", None) or getattr(fit.model.data, "model_spec", None)
    if info is None:
        raise PlanError("contrast() needs a model fitted with a formula.")
    X = [np.asarray(dmatrix(info, df.assign(**v), return_type="dataframe")) for v in (a, b)]
    th = np.asarray(fit.params, float)
    V = np.asarray(fit.cov_params(), float)
    if len(X[0]) != len(df):
        raise PlanError("df has missing values in the model's variables. Pass the rows used in the fit.")
    mean = lambda t, x: float(np.mean(fit.model.predict(t, x)))
    g = (
        (lambda t: math.log(mean(t, X[0]) / mean(t, X[1])))
        if measure == "ratio"
        else (lambda t: mean(t, X[0]) - mean(t, X[1]))
    )
    h = 1e-5 * np.maximum(1, abs(th))
    J = np.array(
        [
            (g(th + h[i] * np.eye(len(th))[i]) - g(th - h[i] * np.eye(len(th))[i])) / (2 * h[i])
            for i in range(len(th))
        ]
    )
    est, se = g(th), math.sqrt(J @ V @ J)
    return dict(
        estimate=est,
        se=se,
        low=est - 1.96 * se,
        high=est + 1.96 * se,
        p=2 * norm.sf(abs(est / se)),
        scale="log risk ratio" if measure == "ratio" else "difference",
        at_a=mean(th, X[0]),
        at_b=mean(th, X[1]),
    )


def bootstrap(df, fn, by=None, n=1000, seed=1, null=0):
    """Percentile bootstrap of fn(data) -> number. by: the unit that was sampled (person, clinic); its rows stay together.
    fn must redo every step that used the data: imputation, selection, weights, fitting, post-processing."""
    import numpy as np

    rng = np.random.default_rng(seed)
    est = float(fn(df))
    out = []
    bad = 0
    if by:
        codes = df[by].factorize()[0]
        order = np.argsort(codes, kind="stable")
        start = np.r_[0, np.cumsum(np.bincount(codes))]
        G = len(start) - 1
    for _ in range(n):
        if by:
            pick = rng.integers(0, G, G)
            idx = np.concatenate([order[start[g] : start[g + 1]] for g in pick])
            d = df.iloc[idx].reset_index(drop=True)
            d[by] = np.repeat(
                np.arange(G), [start[g + 1] - start[g] for g in pick]
            )  # a unit drawn twice becomes two units
        else:
            d = df.iloc[rng.integers(0, len(df), len(df))].reset_index(drop=True)
        try:
            v = float(fn(d))
        except Exception:
            v = math.nan
        if math.isfinite(v):
            out.append(v)
        else:
            bad += 1
    if bad > 0.02 * n:
        raise PlanError(
            f"{bad} of {n} bootstrap samples failed. Leaving them out would bias the interval. Simplify the model, or use another method."
        )
    out = np.array(out)
    lo, hi = np.quantile(out, [0.025, 0.975])
    tail = min((out <= null).sum(), (out >= null).sum())
    return dict(
        estimate=est,
        se=float(out.std(ddof=1)),
        low=float(lo),
        high=float(hi),
        p=min(1, 2 * (tail + 1) / (len(out) + 1)),
        failed=bad,
    )
