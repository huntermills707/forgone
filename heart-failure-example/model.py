"""Methods named in plan.md. No file input or output here."""
import numpy as np, pandas as pd
MONTH = 365.25 / 12
TAU = 36 * MONTH
COV = ["age", "male", "ef", "kidney", "year"]


def prepare(path):
    r = pd.read_csv(path, parse_dates=["discharge_date", "last_date"])
    assert r.id.is_unique and set(r.drug) == {"A", "B"} and set(r.status) == {"alive", "dead"}
    end = pd.Timestamp("2023-06-30")
    d = pd.DataFrame({
        "id": r.id, "b": (r.drug == "B").astype(float),
        "age": (r.age - 68) / 10, "male": (r.sex == "M").astype(float),
        "ef": (r.ejection_fraction - 41) / 10, "kidney": (r.kidney_disease == "yes").astype(float),
        "year": (r.discharge_date - pd.Timestamp("2020-07-01")).dt.days / 365.25,
        "t": (r.last_date - r.discharge_date).dt.days.astype(float),
        "e": (r.status == "dead").astype(float)})
    d["to_end"] = (end - r.discharge_date).dt.days.astype(float)
    d["lost"] = (d.e == 0) & (r.last_date < end)
    assert (d.t > 0).all() and (d.t <= d.to_end).all()
    return d


def nelson_aalen(t, e):
    o = np.argsort(t, kind="stable"); ts = t[o]
    risk = len(t) - np.searchsorted(ts, ts, side="left")
    H = np.cumsum(e[o] / risk)
    return H[np.searchsorted(ts, t, side="right") - 1]


def impute(d, rng, shift=0.0):
    """One proper draw of missing ef (normal linear regression)."""
    d = d.copy(); m = d.ef.isna().values
    if not m.any(): return d
    X = np.column_stack([np.ones(len(d)), d[["age", "male", "kidney", "year", "b", "e"]].values,
                         nelson_aalen(d.t.values, d.e.values)])
    Xo, y = X[~m], d.ef.values[~m]
    V = np.linalg.pinv(Xo.T @ Xo); bh = V @ Xo.T @ y
    df = len(y) - X.shape[1]
    s = np.sqrt(((y - Xo @ bh) ** 2).sum() / rng.chisquare(df))
    b = rng.multivariate_normal(bh, s**2 * V)
    d.loc[m, "ef"] = X[m] @ b + s * rng.standard_normal(m.sum()) + shift
    return d


def cox(X, t, e, strata):
    """Breslow partial likelihood by Newton steps. Returns beta, covariance, loglik."""
    p = X.shape[1]; b = np.zeros(p); parts = []
    for s in np.unique(strata):
        k = np.flatnonzero(strata == s); k = k[np.argsort(-t[k], kind="stable")]
        tk = t[k]; last = np.searchsorted(-tk, -tk, side="right") - 1
        ev = e[k] == 1
        parts.append((X[k], last[ev], ev))
    for it in range(50):
        g = np.zeros(p); I = np.zeros((p, p)); ll = 0
        for Xk, last, ev in parts:
            w = np.exp(Xk @ b); wx = w[:, None] * Xk
            s0 = np.cumsum(w)[last]; s1 = np.cumsum(wx, 0)[last]
            s2 = np.cumsum(wx[:, :, None] * Xk[:, None, :], 0)[last]
            m = s1 / s0[:, None]
            ll += (Xk[ev] @ b - np.log(s0)).sum(); g += (Xk[ev] - m).sum(0)
            I += (s2 / s0[:, None, None]).sum(0) - m.T @ m
        step = np.linalg.solve(I, g); b = b + step
        if np.abs(step).max() < 1e-7: return b, np.linalg.inv(I), ll
    raise RuntimeError("Cox did not converge")


def basehaz(lp, t, e):
    """Breslow cumulative hazard: event times and H0."""
    et = np.unique(t[e == 1]); w = np.exp(lp)
    o = np.argsort(t); c = np.append(np.cumsum(w[o][::-1])[::-1], 0)
    s0 = c[np.searchsorted(t[o], et)]
    dn = np.bincount(np.searchsorted(et, t[e == 1]), minlength=len(et))
    return et, np.cumsum(dn / s0)


def area(et, S, tau):
    k = et < tau
    return np.sum(np.diff(np.r_[0, et[k], tau]) * np.r_[1, S[k]])


def at(et, S, tau):
    return np.r_[1, S][np.searchsorted(et, tau, side="right")]


def ns(x):
    """Natural cubic spline, 3 df, knots at 5, 35, 65, 95%."""
    k = np.quantile(x, [.05, .35, .65, .95]); c = lambda a: np.clip(x - a, 0, None) ** 3
    dd = lambda j: (c(k[j]) - c(k[3])) / (k[3] - k[j])
    return np.column_stack([x, dd(0) - dd(2), dd(1) - dd(2)])


def design(d, spline=()):
    return np.column_stack([ns(d[c].values) if c in spline else d[c].values for c in COV])


def curves(d, spline=()):
    X = design(d, spline); t, e, a = d.t.values, d.e.values, d.b.values
    beta = cox(X, t, e, a)[0]; lp = X @ beta; out = {}
    for g in (0, 1):
        k = a == g; et, H = basehaz(lp[k], t[k], e[k])
        out[g] = et, np.exp(-np.outer(np.exp(lp), H)).mean(0)
    return out


def summary(cv, tau):
    r = [area(*cv[g], tau) / MONTH for g in (0, 1)]; q = [1 - at(*cv[g], tau) for g in (0, 1)]
    return dict(rmst_a=r[0], rmst_b=r[1], rmst_diff=r[1] - r[0], risk_a=q[0], risk_b=q[1],
                risk_diff=q[1] - q[0], log_rr=np.log(q[1] / q[0]))


def m1(d, tau=TAU, spline=()):
    return summary(curves(d, spline), tau)


def m2(d, spline=()):
    X = np.column_stack([d.b.values, design(d, spline)])
    return dict(log_hr=cox(X, d.t.values, d.e.values, np.zeros(len(d)))[0][0])


def propensity(d):
    X = np.column_stack([np.ones(len(d)), d[COV].values]); y = d.b.values; b = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b)); s = np.linalg.solve((X.T * (p * (1 - p))) @ X, X.T @ (y - p)); b += s
        if np.abs(s).max() < 1e-8: return p
    raise RuntimeError("logistic did not converge")


def weights(d):
    p = propensity(d); return np.where(d.b == 1, 1 / p, 1 / (1 - p))


def wkm(t, e, w):
    et = np.unique(t[e == 1]); o = np.argsort(t); c = np.append(np.cumsum(w[o][::-1])[::-1], 0)
    dn = np.bincount(np.searchsorted(et, t[e == 1]), w[e == 1], minlength=len(et))
    return et, np.cumprod(1 - dn / c[np.searchsorted(t[o], et)])


def s2(d, tau=TAU):
    w = weights(d); a = d.b.values
    return summary({g: wkm(d.t.values[a == g], d.e.values[a == g], w[a == g]) for g in (0, 1)}, tau)


def estimate(d, f, m, rng, shift=0.0):
    m = m if d.ef.isna().any() else 1
    return pd.DataFrame([f(impute(d, rng, shift)) for _ in range(m)]).mean()


def _one(a):
    d, f, m, seed, shift = a
    rng = np.random.default_rng(seed)
    b = d.iloc[rng.integers(0, len(d), len(d))].reset_index(drop=True)
    try: return estimate(b, f, m, rng, shift)
    except (RuntimeError, np.linalg.LinAlgError): return None


def boot(d, f, B, seed, m=5, shift=0.0, pool=None):
    s = np.random.SeedSequence(seed).spawn(B); jobs = [(d, f, m, x, shift) for x in s]
    res = pool.map(_one, jobs, chunksize=25) if pool else map(_one, jobs)
    res = [r for r in res if r is not None]
    return pd.DataFrame(res), B - len(res)
