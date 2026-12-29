"""Treatment that changes over time, people who switch or leave early, and moves between states. Guide: references/models/time-varying.md

DATA: one row per person per interval, in this order within the interval:
  what was known at its start (l) -> treatment (a, 0/1) -> left (cens, 0/1) -> outcome (y)
  time     0, 1, 2, ... without gaps, starting at 0 for everyone
  y        did the event happen in this interval (rows stop at the event), or kind="end": a value read only on the last interval's row
  cens     optional. 1 on the last row of someone who left before the outcome of that interval was seen (y is then ignored)
Lagged columns (a_prev, l_prev) must exist already: make them with lag().

STRATEGY: a function of the rows that returns the treatment the strategy prescribes: 1, 0, or NaN for "either is fine".
  always   lambda d: 1            never  lambda d: 0
  dynamic  lambda d: (d.pressure >= 160) * 1
  start within 3 intervals, then anything:  start_within(3)      stay on the first treatment:  lambda d: d.a_first

THREE ESTIMATORS of the same thing: average outcome if everyone followed A, against everyone following B, with nobody leaving.
  weighting()   needs the treatment (and leaving) models to be right
  gcomp()       needs the outcome models to be right
  tmle()        right if either is. Has its own standard errors, so no bootstrap
"""
import math, warnings
import numpy as np, pandas as pd
__version__ = "1.0.0"

def lag(d, id, time, col, by=1, first=0):
    """The value `by` intervals earlier. `first` for the rows before that."""
    o = d.sort_values([id, time]); return o.groupby(id)[col].shift(by).fillna(first).reindex(d.index)
def ever_before(d, id, time, col):
    """1 if col was 1 in any earlier interval."""
    o = d.sort_values([id, time]); return (o.groupby(id)[col].cumsum()-o[col] > 0).astype(int).reindex(d.index)
def start_within(m, time="time", started="started"):
    """Start treatment during intervals 0 to m-1, then anything goes. `started`: column from ever_before()."""
    return lambda d: np.where((d[started] == 1) | (d[time] < m-1) | (d[time] >= m), np.nan, 1.)

def _expit(x): return 1/(1+np.exp(-np.clip(x, -35, 35)))
def _logit(p): return np.log(p/(1-p))
def _fit(X, y, w, offset=None, it=60):
    """Weighted logistic regression for y in 0 to 1. A trace of ridge keeps empty cells finite."""
    o = 0. if offset is None else offset; b = np.zeros(X.shape[1]); m = np.clip(np.average(y, weights=w) if w.sum() > 0 else .5, 1e-4, 1-1e-4)
    if offset is None: b = np.linalg.lstsq(X, np.full(len(y), _logit(m)), rcond=None)[0]
    R = 1e-6*np.eye(X.shape[1])
    for _ in range(it):
        p = _expit(X@b+o); v = np.maximum(p*(1-p), 1e-9)*w; H = (X*v[:, None]).T@X; step = np.linalg.solve(H+R*max(np.trace(H)/len(b), 1e-9), X.T@(w*(y-p))); step *= min(1, 5/max(np.abs(step).max(), 1e-12)); b = b+step
        if np.abs(step).max() < 1e-8: return b
    if np.abs(b).max() > 25: warnings.warn("A model has very large coefficients: some group has almost no events, or always the same treatment. Use longer intervals or a simpler formula.")
    return b
def _design(f, d):
    import patsy
    m = patsy.dmatrix(f, d, NA_action="raise", return_type="matrix"); return np.asarray(m), m.design_info
def _again(info, d):
    import patsy
    return np.asarray(patsy.build_design_matrices([info], d, NA_action="raise")[0])

class _Data:
    """Checked, sorted data with every design matrix built once, so a bootstrap only changes the weights."""
    def __init__(s, d, id, time, a, y, treat, outcome, strategies, cens, left, kind, decided=None):
        d = d.sort_values([id, time]).reset_index(drop=True); s.d = d; t = d[time].to_numpy(); s.K = int(t.max())+1; s.code, s.ids = pd.factorize(d[id]); s.n = len(s.ids); s.t = t; s.kind = kind
        if kind not in ("event", "end"): raise ValueError('kind must be "event" or "end".')
        first = np.r_[True, s.code[1:] != s.code[:-1]]
        if (t[first] != 0).any() or (np.diff(t)[~first[1:]] != 1).any(): raise ValueError("Each person's rows must run 0, 1, 2, ... without gaps.")
        if not set(d[a].unique()) <= {0, 1}: raise ValueError(f"{a} must be 0 or 1 on every row.")
        s.dec = np.ones(len(d), bool) if decided is None else np.asarray(decided(d), bool)
        s.C = d[cens].fillna(0).to_numpy(float) if cens else np.zeros(len(d)); last = np.r_[first[1:], True]
        if (s.C[~last] == 1).any(): raise ValueError("Someone has rows after leaving (cens = 1).")
        yy = pd.to_numeric(d[y], errors="coerce").to_numpy(float) if y else np.zeros(len(d)); need = (s.C == 0) & ((t == s.K-1) if kind == "end" else True)
        if np.isnan(yy[need]).any(): raise ValueError(f"{y} is missing on {int(np.isnan(yy[need]).sum())} row(s) where it should be known. Someone who left needs cens = 1 on the last row.")
        if kind == "event":
            if not set(np.unique(yy[need])) <= {0., 1.}: raise ValueError(f'{y} must be 0 or 1. For a final value, use kind="end".')
            if (yy[~last & need] == 1).any(): raise ValueError("Someone has rows after the event.")
        stop = last & (t < s.K-1) & (s.C == 0) & ((yy != 1) if kind == "event" else True)
        if stop.any() and y: raise ValueError(f"{int(stop.sum())} person(s) stop before the last interval with neither the event nor cens = 1. Say why their rows end.")
        s.lo, s.hi = (0., 1.) if kind == "event" else (np.nanmin(yy[need]), np.nanmax(yy[need])); s.y = np.where(need, (yy-s.lo)/max(s.hi-s.lo, 1e-12), 0.); s.A = d[a].to_numpy(float); s.at = [np.flatnonzero(t == k) for k in range(s.K)]; s.pos = np.full((s.n, s.K), -1); s.pos[s.code, t] = np.arange(len(d))
        s.prescribed = [np.broadcast_to(np.asarray(f(d), float), len(d)).copy() for f in strategies]
        for q in s.prescribed:
            if not set(np.unique(q[~np.isnan(q)])) <= {0., 1.}: raise ValueError("A strategy must return 1, 0 or NaN.")
        s.G = _design(treat, d)[0] if treat else None; s.L = _design(left, d)[0] if left and s.C.any() else None
        if s.C.any() and treat and not left: raise ValueError("People leave early (cens = 1), so say what predicts it: left=.")
        if outcome:
            s.X, s.XD = [], [[] for _ in strategies]
            for k in range(s.K):
                z = d.iloc[s.at[k]]; X, info = _design(outcome, z); s.X.append(X)
                for j, q in enumerate(s.prescribed): e = z.copy(); v = q[s.at[k]]; e[a] = np.where(np.isnan(v), e[a], v); s.XD[j].append(_again(info, e))
    def chances(s, w, bound):
        """For each strategy: still followed (0/1) and the chance of having followed it and stayed, both cumulative."""
        W = w[s.code]; pa = np.where(s.dec, _expit(s.G@_fit(s.G[s.dec], s.A[s.dec], W[s.dec])), s.A); pc = np.zeros(len(W)) if s.L is None else _expit(s.L@_fit(s.L, s.C, W)); out = []
        for q in s.prescribed:
            free = np.isnan(q); ok = np.where(free, True, s.A == q); g = np.where(free, 1., np.where(q == 1, pa, 1-pa)); g = np.where(s.dec, g, ok*1.); F = np.ones(len(W)); Fa = np.ones(len(W)); P_ = np.ones(len(W))
            f0, p0 = np.ones(s.n), np.ones(s.n)
            for k in range(s.K): i = s.at[k]; c = s.code[i]; Fa[i] = f0[c]*ok[i]; F[i] = Fa[i]*(s.C[i] == 0); P_[i] = p0[c]*g[i]*(1-pc[i]); f0[c] = F[i]; p0[c] = P_[i]
            out.append((F, np.maximum(P_, bound), P_))
        return out
    def value(s, v): return s.lo+v*(s.hi-s.lo)

def _curve_weighting(s, w, bound):
    out = []
    for F, P_, _ in s.chances(w, bound):
        W = w[s.code]*F/P_
        if s.kind == "end": i = s.at[-1]; out.append(np.array([np.average(s.y[i], weights=W[i])] if W[i].sum() > 0 else [np.nan])); continue
        surv, c = 1., []
        for i in s.at: tot = W[i].sum(); surv *= 1-(W[i]@s.y[i]/tot if tot > 0 else np.nan); c.append(1-surv)
        out.append(np.array(c))
    return out
def _back(s, w, j, upto, target=None):
    """Iterated outcome regressions from the last interval to the first. target: (F, P) to add the TMLE correction. Returns mean, influence values."""
    nxt = None; ic = np.zeros(s.n); W = w[s.code]
    for k in range(upto, -1, -1):
        i = s.at[k]; c = s.code[i]; stay = s.C[i] == 0
        if nxt is None: z = s.y[i].copy()
        else: z = np.where(s.y[i] == 1, 1., nxt[c]) if s.kind == "event" else nxt[c].copy()
        z = np.where(stay, z, 0.); u = stay & (W[i] > 0)
        if s.kind == "event": q = np.clip(_expit(s.XD[j][k]@_fit(s.X[k][u], z[u], W[i][u])), 1e-6, 1-1e-6)
        else:                                                    # a value: linear regression
            v = np.sqrt(W[i][u]); q = s.XD[j][k]@np.linalg.lstsq(s.X[k][u]*v[:, None], z[u]*v, rcond=None)[0]
            if target is not None: q = np.clip(q, 1e-3, 1-1e-3)
        if target is not None:
            F, P_ = target; h = F[i]/P_[i]
            if h.sum() > 0: e = _fit(np.ones((len(i), 1)), z, W[i]*h, offset=_logit(q)); q = np.clip(_expit(_logit(q)+e[0]), 1e-9, 1-1e-9)
            ic[c] += h*(z-q)
        nxt = np.zeros(s.n); nxt[c] = q
    m = np.average(nxt, weights=w); return m, ic+nxt-m
def _answer(s, est, boots, measure, null_curves=None):
    f = (lambda a, b: math.log(a/b) if a > 0 and b > 0 else math.nan) if measure == "ratio" else (lambda a, b: a-b); e = f(*est); B = np.array([f(*b) for b in boots]); ok = np.isfinite(B); bad = int((~ok).sum()); B = B[ok]
    if bad > .02*len(boots): raise ValueError(f"{bad} of {len(boots)} bootstrap samples failed. Leaving them out would bias the interval. Use longer intervals, a simpler formula or strategies that more people follow.")
    lo, hi = np.quantile(B, [.025, .975]); tail = min((B <= 0).sum(), (B >= 0).sum()); return dict(estimate=e, se=float(B.std(ddof=1)), low=float(lo), high=float(hi), p=min(1., 2*(tail+1)/(len(B)+1)), failed=bad)
def _check_measure(measure, kind):
    if measure not in ("difference", "ratio"): raise ValueError('measure must be "difference" or "ratio".')
    if measure == "ratio" and kind == "end": raise ValueError("Use measure='difference' for a final value.")
def _boot(s, one, n, seed, clusters=None):
    r = np.random.default_rng(seed); G, g = (pd.factorize(clusters)[0], len(set(clusters))) if clusters is not None else (np.arange(s.n), s.n); out = []
    for _ in range(n): c = np.bincount(r.integers(0, g, g), minlength=g).astype(float)[G]; out.append(one(c))
    return out
def _finish(s, r, est, measure, extra): return dict(r, at_a=s.value(est[0]), at_b=s.value(est[1]), scale="log risk ratio" if measure == "ratio" else "difference", **extra)

def weighting(d, id, time, a, y, treat, A, B, cens=None, left=None, kind="event", measure="difference", bound=.01, boot=500, seed=1, decided=None):
    """Inverse probability weighting. treat, left: formulas for the chance of treatment and of leaving, from what was known by then, such as
    "a_prev + l + C(time)". bound: cumulative chances below this are raised to it, which caps the weights at 1/bound. Bootstraps people.
    decided: rows where treatment was really a choice, such as lambda d: d.a_prev == 0 if nobody stops once started. Elsewhere no chance is estimated."""
    _check_measure(measure, kind); s = _Data(d, id, time, a, y, treat, None, [A, B], cens, left, kind, decided); one = lambda w: [c[-1] for c in _curve_weighting(s, w, bound)]; est = one(np.ones(s.n)); k = s.hi-s.lo
    r = _answer(s, [x*k for x in est], [[x*k for x in b] for b in _boot(s, one, boot, seed)], measure); return _finish(s, r, est, measure, dict(curves=[c for c in _curve_weighting(s, np.ones(s.n), bound)]))
def gcomp(d, id, time, a, y, outcome, A, B, cens=None, kind="event", measure="difference", boot=500, seed=1):
    """G-computation by iterated regressions, one per interval, last to first. outcome: a formula with the treatment in it, such as "a * l + a_prev + age".
    Covariates must include everything that affects treatment or leaving, and the outcome."""
    _check_measure(measure, kind); s = _Data(d, id, time, a, y, None, outcome, [A, B], cens, None, kind); one = lambda w: [_back(s, w, j, s.K-1)[0] for j in (0, 1)]; est = one(np.ones(s.n)); k = s.hi-s.lo
    r = _answer(s, [x*k for x in est], [[x*k for x in b] for b in _boot(s, one, boot, seed)], measure); return _finish(s, r, est, measure, {})
def tmle(d, id, time, a, y, treat, outcome, A, B, cens=None, left=None, kind="event", measure="difference", bound=.01, cluster=None, decided=None):
    """Longitudinal targeted maximum likelihood: g-computation, corrected at each interval with the weights. Right if either set of models is.
    cluster: a column, if people share a clinic or family. Standard errors come from the influence function."""
    _check_measure(measure, kind); s = _Data(d, id, time, a, y, treat, outcome, [A, B], cens, left, kind, decided); w = np.ones(s.n); G = s.chances(w, bound); R = [_back(s, w, j, s.K-1, (G[j][0], G[j][1])) for j in (0, 1)]; k = s.hi-s.lo
    (m1, i1), (m0, i0) = R; e, ic = (math.log(m1/m0), i1/m1-i0/m0) if measure == "ratio" else (k*(m1-m0), k*(i1-i0))
    if cluster is not None: ic = pd.Series(ic).groupby(s.d.groupby(id, sort=False)[cluster].first().to_numpy()).sum().to_numpy(); se = math.sqrt(len(ic)/(len(ic)-1)*(ic**2).sum())/s.n
    else: se = float(ic.std(ddof=1)/math.sqrt(s.n))
    return _finish(s, dict(estimate=e, se=se, low=e-1.96*se, high=e+1.96*se, p=math.erfc(abs(e/se)/math.sqrt(2))), [m1, m0], measure, {})

def support(d, id, time, a, y, treat, strategies, cens=None, left=None, kind="event", bound=.01, decided=None):
    """Can the data say anything about these strategies? strategies: {"always": function, ...}. One row per strategy and interval:
    how many still follow it, their events (leave y as None before the lock), the largest and average weight, and the effective number of people. Compares nothing."""
    s = _Data(d, id, time, a, y, treat, None, list(strategies.values()), cens, left, kind, decided); out = []
    for name, (F, P_, raw) in zip(strategies, s.chances(np.ones(s.n), bound)):
        for k, i in enumerate(s.at):
            h = F[i]/P_[i]; f = F[i] == 1; out.append({"strategy": name, "interval": k, "in the data": len(i), "still following": int(f.sum()), **({"events": int(s.y[i][f].sum())} if kind == "event" and y else {}), "largest weight": round(float(h.max()), 1), "average weight": round(float(h[f].mean()), 2) if f.any() else math.nan, "effective people": round(float(h.sum()**2/(h**2).sum()), 0) if f.any() else 0, "at the bound": f"{(f & (raw[i] < bound)).sum()/max(f.sum(), 1):.0%}"})
    return pd.DataFrame(out)
def stabilized(d, id, time, a, treat, treat_num, cens=None, left=None, left_num=None, trim=None, decided=None):
    """Stabilized weights for a marginal structural model: chance of the treatment received given little (treat_num, such as "a_prev + C(time)"),
    over the chance given everything (treat). They should average about 1 in every interval. trim: such as .99, to cap at that quantile."""
    o = d.sort_values([id, time]); w = np.ones(len(o)); A = o[a].to_numpy(float)
    def chance(f, z): X = _design(f, o)[0]; p = _expit(X@_fit(X, z, np.ones(len(z)))); return np.where(z == 1, p, 1-p)
    if decided is None: w *= chance(treat_num, A)/chance(treat, A)
    else:
        z = np.asarray(decided(o), bool); q = o[z]; f = lambda g: (lambda X: _expit(X@_fit(X, A[z], np.ones(z.sum()))))(_design(g, q)[0]); u = lambda g: np.where(A[z] == 1, f(g), 1-f(g)); w[z] *= u(treat_num)/u(treat)
    if cens is not None: C = o[cens].fillna(0).to_numpy(float); w *= np.where(C == 1, 0., chance(left_num or treat_num, C)/chance(left, C))
    w = pd.Series(w, index=o.index).groupby(o[id]).cumprod()
    if trim: w = w.clip(upper=w[w > 0].quantile(trim))
    return w.reindex(d.index)

# ---------- moves between states ----------
def _state_rows(d, id, start, stop, frm, to):
    d = d.sort_values([id, start])
    if (d[stop] <= d[start]).any(): raise ValueError("Every row must end after it starts.")
    same = d[id].eq(d[id].shift()); gap = same & (d[start] < d[stop].shift())
    if gap.any(): raise ValueError(f"{int(gap.sum())} row(s) overlap the row before.")
    wrong = same & (d[start] == d[stop].shift()) & (d[frm] != d[to].shift().where(d[to].shift().notna(), d[frm].shift()))
    if wrong.any(): raise ValueError(f"{int(wrong.sum())} row(s) start in a different state from where the row before ended.")
    return d
def state_probabilities(d, id, start, stop, frm, to, states, weights=None, begin=None):
    """Chance of being in each state over time (Aalen-Johansen). One row per person per stay: start, stop, state, and the next state (missing if follow-up ended).
    Returns a table: time, then one column per state."""
    d = _state_rows(d, id, start, stop, frm, to); S = {x: i for i, x in enumerate(states)}; f = d[frm].map(S).to_numpy(); t = d[to].map(S); moved = t.notna().to_numpy(); t = t.fillna(0).astype(int).to_numpy(); a, b = d[start].to_numpy(float), d[stop].to_numpy(float); w = d[weights].to_numpy(float) if weights else np.ones(len(d))
    if d[frm].map(S).isna().any() or (d[to].notna() & d[to].map(S).isna()).any(): raise ValueError("A state in the data isn't in `states`.")
    times = np.unique(b[moved]); k = len(states); p = np.zeros(k)
    if begin is not None: p[S[begin]] = 1
    else: z = a == a.min(); np.add.at(p, f[z], w[z]); p /= p.sum()
    out = [np.r_[a.min(), p]]
    risk = np.zeros((len(times), k))
    for h in range(k):
        g = f == h; oa, ob = np.argsort(a[g]), np.argsort(b[g]); ca, cb = np.r_[0, np.cumsum(w[g][oa])], np.r_[0, np.cumsum(w[g][ob])]; risk[:, h] = ca[np.searchsorted(a[g][oa], times, "left")]-cb[np.searchsorted(b[g][ob], times, "left")]
    N = np.zeros((len(times), k, k)); np.add.at(N, (np.searchsorted(times, b[moved]), f[moved], t[moved]), w[moved])
    for j, u in enumerate(times):
        M = np.eye(k)
        for h in range(k):
            if risk[j, h] > 1e-12: M[h] += N[j, h]/risk[j, h]; M[h, h] -= N[j, h].sum()/risk[j, h]
        p = p@M; out.append(np.r_[u, p])
    return pd.DataFrame(out, columns=["time", *states])
def time_in_state(curve, state, upto):
    """Average time spent in a state up to `upto`: the area under its curve."""
    t = np.r_[curve["time"].to_numpy()[curve["time"] < upto], upto]; return float(np.sum(np.diff(t)*curve[state].to_numpy()[:len(t)-1]))
def compare_states(d, id, start, stop, frm, to, states, group, a, b, state, upto, what="time", weights=None, begin=None, boot=500, seed=1):
    """Group a minus group b: average time in `state` up to `upto` (what="time"), or the chance of being in it then (what="chance"). Bootstraps people."""
    d = _state_rows(d, id, start, stop, frm, to).reset_index(drop=True); code, ids = pd.factorize(d[id]); g = d.groupby(id, sort=False)[group].first().to_numpy(); base = d[weights].to_numpy(float) if weights else np.ones(len(d))
    def one(c):
        v = []
        for l in (a, b): e = d.assign(w__=base*c[code])[d[group] == l]; e = e[e.w__ > 0]; q = state_probabilities(e, id, start, stop, frm, to, states, "w__", begin); v.append(time_in_state(q, state, upto) if what == "time" else float(q[state][q.time <= upto].iloc[-1]))
        return v
    est = one(np.ones(len(ids))); r = np.random.default_rng(seed); G = [np.flatnonzero(g == l) for l in (a, b)]; B = []
    for _ in range(boot):
        c = np.zeros(len(ids))
        for i in G: c[i] = np.bincount(r.integers(0, len(i), len(i)), minlength=len(i))
        v = one(c); B.append(v[0]-v[1])
    B = np.array(B); lo, hi = np.quantile(B, [.025, .975]); tail = min((B <= 0).sum(), (B >= 0).sum()); return dict(estimate=est[0]-est[1], se=float(B.std(ddof=1)), low=float(lo), high=float(hi), p=min(1., 2*(tail+1)/(boot+1)), at_a=est[0], at_b=est[1], scale="difference")
