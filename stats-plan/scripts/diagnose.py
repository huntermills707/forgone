#!/usr/bin/env python3
"""Measure a model assumption from data and draw a standard figure to check by eye.

  diagnose.py ols         data.csv --y Y --x X1 X2 ...        fits OLS: curve, spread, normality, influence
  diagnose.py residuals   data.csv --fitted F --resid R       same, from exported residuals (no influence)
  diagnose.py qq          data.csv --col C
  diagnose.py schoenfeld  data.csv --time T --resid R         exported scaled residuals, one covariate
  diagnose.py cox         data.csv --time T --event E --x X1 ...   needs lifelines; one result per covariate
  diagnose.py cox         data.csv --time STOP --entry START --event E --x X1 ... --id PERSON     delayed entry or repeated events
  diagnose.py fit         data.csv --y Y --mu M --family F [--shape S] [--x X1 ...] [--by G1 ...] [--cluster ID]
                          any fitted mean: observed against fitted along each x and in each group. F: gaussian binomial poisson nb gamma
  diagnose.py form        data.csv --resid R --x X1 ...       functional form from martingale or similar residuals
  diagnose.py overlap     data.csv --p P --group G            propensity scores by group (P out of fold for machine learning)
  diagnose.py eventstudy  coefs.csv --time PERIOD --est B --se S    periods relative to treatment, reference period included with se 0
  diagnose.py funnel      studies.csv --est B --se S
  diagnose.py acf         data.csv --col C [--season 12]      rows in time order
  diagnose.py calibration data.csv --p P --y Y
  diagnose.py mcmc        draws.csv --chains C1 C2 ...        one column per chain
  diagnose.py balance     data.csv --group G --x X1 ... [--weights W]
  diagnose.py support     support.csv                         the table from longitudinal.support(): who still follows each strategy

Options: --out PREFIX (default: diagnose)   --color COL (ols, residuals: color points by a group)   --show (print results now)
Writes PREFIX.png and PREFIX.txt. View the figure before reading the text, so the numbers don't steer what you see.
Noise limits are simulated for this exact design, and set so that clean data is flagged about 1 time in 20 overall. Needs numpy, pandas, matplotlib.
"""
import argparse, sys, warnings
from statistics import NormalDist
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
W = ["none", "cant_tell", "mild", "serious"]; worst = lambda v: max(v, key=W.index); CAP = 20000
stop = lambda m: sys.exit("Error: "+m)

def smoother(x, span=2/3, grid=30):
    lo, hi = np.quantile(x, [.05, .95])
    if hi <= lo: stop("the x variable has almost no spread, so a trend can't be measured")
    g = np.linspace(lo, hi, grid); n = len(x); k = max(4, int(span*n)); L = np.empty((grid, n))
    for i, c in enumerate(g):
        d = abs(x-c); h = np.partition(d, k-1)[k-1]*1.0001+1e-12; w = np.clip(1-(d/h)**3, 0, None)**3; u = x-c
        s0, s1, s2 = w.sum(), (w*u).sum(), (w*u*u).sum(); den = s0*s2-s1**2
        L[i] = w*(s2-s1*u)/den if den > 1e-10*s0*s2 else w/s0
    return g, L

class Report:
    def __init__(s): s.rows = []; s.notes = []; s.verdicts = []
    def add(s, name, value, limit, a, b, unit="", where=""):
        """limit None: describes the sample itself, so no noise step."""
        size = "small" if value < a else "large" if value > b else "moderate"
        inside = limit is not None and value <= limit; v = "cant_tell" if inside and value > b else "none" if value < a or inside else "serious" if value > b else "mild"
        near = limit is not None and value >= a and abs(value-limit) < .15*limit
        if near and v == "serious": v = "mild"
        s.verdicts.append(v); s.rows.append(f"{name}: {value:.3g}{unit}{where} | noise limit {'n/a' if limit is None else f'{limit:.3g}'} | size {size} (cutoffs {a:g}, {b:g}) | {v}"+(" | CLOSE TO NOISE LIMIT" if near else ""))
        if v != "mild" and v != "serious" and size != "small": s.notes.append(f"{name}: a {size} problem can't be ruled out, because noise alone could look like this at this n.")

def residual_core(x, r, Q, rep, rng, S=600, lv=.9875):
    """x: fitted values, r: residuals, Q: orthonormal basis of the design (projected out of the null residuals)."""
    n = len(r); h = (Q**2).sum(1); g, L = smoother(x); _, LS = smoother(x, .4); S = S if n <= 2000 else 200; p = Q.shape[1]
    def m(E):
        sm = E@L.T; sig = np.array([np.sqrt(np.mean((e-np.interp(x, g, s))**2)) for e, s in zip(E, sm)])
        z = abs(E)/np.sqrt((E**2).sum(1)/(n-p))[:, None]/np.sqrt(np.clip(1-h, 1e-6, None)); q = np.clip(np.sqrt(z)@LS.T, .05, None)
        return np.ptp(sm, axis=1)/sig, (q.max(1)/q.min(1))**2, sm, q
    c, s, sm, q = m(r[None]); N = rng.normal(size=(S, n)); C, D, _, _ = m(N-(N@Q)@Q.T)
    rep.add("Curve (smoother range, residual SDs)", c[0], np.quantile(C, lv), .5, 1.5)
    rep.add("Spread (highest/lowest residual SD)", s[0], np.quantile(D, lv), 1.5, 3)
    if c[0] > np.quantile(C, lv) and c[0] > .5: rep.notes.append("A curve inflates the spread reading. Fix the curve first, then recheck spread.")
    return g, sm[0], q[0], h

def qq_core(v, rep, rng, S=600, lv=.975):
    n = len(v); q = np.array([NormalDist().inv_cdf((i-.375)/(n+.25)) for i in range(1, n+1)]); mid = abs(q) <= 1.645; k = min(3, max(1, n//8)); S = S if n <= 2000 else 200
    def m(E):
        E = np.sort(E, 1); Z = (E-E.mean(1)[:, None])/E.std(1, ddof=1)[:, None]; d = abs(Z-q); return Z, d[:, mid].max(1), np.maximum(d[:, k-1], d[:, -k]), abs(Z).max(1)
    Z, a, t, e = m(v[None]); NZ, A, T, E = m(rng.normal(size=(S, n)))
    rep.add("Q-Q middle gap (SDs)", a[0], np.quantile(A, lv), .15, .4); rep.add(f"Q-Q tail gap, point {k} from the end (SDs)", t[0], np.quantile(T, lv), .5, 2)
    if e[0] < min(np.quantile(E, .005), .8*np.median(E)): rep.rows.append(f"Tails are shorter than normal: most extreme |z| {e[0]:.2f}, typical for normal data {np.median(E):.2f} | mild"); rep.verdicts.append("mild")
    if n < 15: rep.notes.append("Under 15 points, nearly any shape fits a normal. Treat 'none' as can't tell.")
    return q, Z[0], *np.quantile(NZ, [.025, .975], axis=0)

def ess_rhat(X):
    """Rank-normalized split R-hat and bulk effective sample size. X: draws x chains."""
    n = len(X)//2; Y = np.concatenate([X[:n], X[-n:]], axis=1); m = Y.shape[1]
    rk = pd.Series(Y.ravel()).rank().to_numpy(); Z = np.array([NormalDist().inv_cdf((i-.375)/(Y.size+.25)) for i in rk]).reshape(Y.shape)
    w = Z.var(0, ddof=1).mean(); vp = (n-1)/n*w+Z.mean(0).var(ddof=1); C = Z-Z.mean(0); f = np.fft.rfft(C, 2*n, axis=0); ac = np.fft.irfft(abs(f)**2, axis=0)[:n]/n
    rho = 1-(w-ac.mean(1)*n/(n-1))/vp; rho[0] = 1; t = 0; prev = np.inf
    for i in range(0, n-1, 2):
        pr = rho[i]+rho[i+1]
        if pr < 0: break
        prev = min(prev, pr); t += 2*prev
    return np.sqrt(vp/w), min(m*n/max(t-1, 1/np.log10(m*n)), m*n*np.log10(m*n))

def entry_schoenfeld(Cox, E, D, a):
    """Scaled Schoenfeld residuals when people enter late or have repeated events. Estimates only: no robust errors are used."""
    E[a.entry] = D[a.entry].to_numpy(float); f = Cox().fit(E, a.time, a.event, entry_col=a.entry); X = E[a.x].to_numpy(float); b = f.params_[a.x].to_numpy(); w = np.exp(np.clip(X@b, -30, 30)); t0, t1, d = E[a.entry].to_numpy(), E[a.time].to_numpy(), E[a.event].to_numpy() == 1
    I = np.flatnonzero(d); I = I[np.argsort(t1[I], kind="stable")]; R = np.empty((len(I), len(b))); INF = np.zeros((len(b),)*2)
    for j, i in enumerate(I):
        k = (t0 < t1[i]) & (t1 >= t1[i]); W = w[k]/w[k].sum(); m = W@X[k]; R[j] = X[i]-m; C = X[k]-m; INF += (C*W[:, None]).T@C
    S = len(I)*R@np.linalg.inv(INF)+b; T = t1[I]; return E, f, T, [(c, T, S[:, j]) for j, c in enumerate(a.x)]

def fit_check(D, a, rep, rng, plt):
    """Observed against fitted means, along each x and within each group. Noise: residual signs flipped by row or cluster, then refitted approximately."""
    from scipy import stats
    fam = (a.family or "gaussian").lower(); y, mu = D[a.y].to_numpy(float), D[a.mu].to_numpy(float); n = len(y); th = a.shape
    if fam not in ("gaussian", "binomial", "poisson", "nb", "gamma"): stop("--family must be gaussian, binomial, poisson, nb or gamma")
    if fam != "gaussian" and mu.min() <= 0 or fam == "binomial" and mu.max() >= 1: stop("--mu must be fitted means on the response scale")
    if fam == "binomial" and not set(np.unique(y)) <= {0., 1.}: stop("--y must be 0/1 for binomial")
    if fam == "nb" and not th: stop("nb needs --shape: theta in R's glm.nb, or 1/alpha in statsmodels")
    if fam == "gamma" and not th: th = 1/np.mean((y/mu-1)**2); rep.notes.append(f"Gamma shape estimated from the residuals: {th:.2f}.")
    V = {"gaussian": np.full(n, np.var(y-mu)), "binomial": mu*(1-mu), "poisson": mu, "nb": mu+mu**2/(th or 1), "gamma": mu**2/(th or 1)}[fam]; sV = np.sqrt(V); e = (y-mu)/sV
    num = [c for c in (a.x or []) if D[c].nunique() >= 8]; low = [c for c in (a.x or []) if c not in num]; by = [*(a.by or []), *low]
    W = 1/sV if fam == "gaussian" else sV if fam == "binomial" else mu/sV
    cols = [np.ones(n)]+[D[c].to_numpy(float) for c in num+low]+([mu if fam == "gaussian" else np.log(mu/(1-mu)) if fam == "binomial" else np.log(mu)] if not num else []); M = np.column_stack(cols); M = (M-M.mean(0))/np.where(M.std(0) > 0, M.std(0), 1); M[:, 0] = 1; U, sv, _ = np.linalg.svd(M*W[:, None], full_matrices=False); Q = U[:, sv > 1e-8*sv[0]]
    cl = pd.factorize(D[a.cluster])[0] if a.cluster else np.arange(n); B = 400 if n <= 5000 else 200; F = rng.choice([-1., 1.], (B, cl.max()+1))[:, cl]
    def null(add):
        """Residual noise on the outcome scale, after taking out the pattern `add` seen here, so a real pattern can't widen its own limit."""
        m2 = mu+add
        if fam != "gaussian": m2 = np.clip(m2, mu*.05, mu*20 if fam != "binomial" else 1-(1-mu)*.05)
        v2 = {"gaussian": V, "binomial": m2*(1-m2), "poisson": m2, "nb": m2+m2**2/(th or 1), "gamma": m2**2/(th or 1)}[fam]; N = (y-m2)/np.sqrt(v2)*F; return (N-(N@Q)@Q.T)*sV
    kind = "points" if fam == "binomial" else "SDs" if fam == "gaussian" else "ratio"; cut = {"points": (.04, .12), "SDs": (.25, .75), "ratio": (.1, .3)}[kind]; sd = np.std(y-mu)
    size = lambda L, R: abs(R@L.T) if kind == "points" else abs(R@L.T)/sd if kind == "SDs" else abs(np.log(np.clip(1+(R@L.T)/(L@mu), .02, None)))
    lab = {"points": "probability", "SDs": "residual SDs", "ratio": "log ratio, observed over fitted"}[kind]; panels = [("fitted", mu)]+[(c, D[c].to_numpy(float)) for c in num]; k = len(panels)+len(by); K = k+(fam in ("poisson", "nb", "gamma")); nc = min(3, K); nr = -(-K//nc); fig, ax = plt.subplots(nr, nc, figsize=(5*nc, 3.9*nr), squeeze=False); ax = list(ax.flat)
    lv = 1-.05/k
    for b, (c, x) in zip(ax, panels):
        g, L = smoother(np.log(x) if c == "fitted" and kind == "ratio" else x); sz = size(L, y-mu); j = int(sz.argmax()); xx = np.log(x) if c == "fitted" and kind == "ratio" else x; gap = L@(y-mu); NE = null(np.interp(xx, g, gap) if kind != "ratio" else mu*np.interp(xx, g, gap/(L@mu))); xs = np.exp(g) if c == "fitted" and kind == "ratio" else g
        rep.add(f"Along {c}: largest gap ({lab})", sz[j], np.quantile(size(L, NE).max(1), lv), *cut, where=f" near {xs[j]:.3g}, observed {'above' if (L@(y-mu))[j] > 0 else 'below'} fitted")
        o = np.array_split(np.argsort(x, kind="stable"), min(20, max(5, n//40))); b.scatter([x[i].mean() for i in o], [y[i].mean() for i in o], c="k", s=20, label="Observed, in bins"); b.plot(xs, L@mu, c="grey", lw=1.5, ls="--", label="Fitted"); b.plot(xs, L@y, c="crimson", lw=2, label="Observed, smoothed"); b.set(title=f"Along {c}", xlabel=c, ylabel=a.y)
        if c == "fitted" and kind == "ratio": b.set_xscale("log"); b.set_yscale("log")
    ax[0].legend(fontsize=7)
    for b, c in zip(ax[len(panels):], by):
        code, lev = pd.factorize(D[c], sort=True); L = np.array([(code == j)/(code == j).sum() for j in range(len(lev))]); sz = size(L, y-mu); j = int(sz.argmax()); gap = L@(y-mu); NE = null(gap[code] if kind != "ratio" else mu*(gap/(L@mu))[code]); nz = size(L, NE); lim = np.quantile(nz.max(1), lv)
        rep.add(f"By {c}: largest gap ({lab})", sz[j], lim, *cut, where=f" at {lev[j]}, n = {(code == j).sum()}"); q = np.arange(len(lev)); h = 1.96*(NE@L.T).std(0); b.errorbar(q, L@y, h, fmt="o", c="k", capsize=3); b.plot(q, L@mu, c="crimson", marker="_", ms=14, lw=1); b.set_xticks(q, [str(v)[:10] for v in lev], fontsize=8); b.set(title=f"By {c} (red: fitted)", ylabel=a.y)
    if fam in ("poisson", "nb", "gamma"):
        draw = lambda: rng.poisson(mu) if fam == "poisson" else rng.negative_binomial(th, th/(th+mu)) if fam == "nb" else rng.gamma(th, mu/th)
        if fam != "gamma":
            d = lambda z: ((z-mu)**2/V).sum()/(n-Q.shape[1]); S = [draw() for _ in range(200)]; rep.add("Dispersion (1 = as the model expects)", d(y), np.quantile([d(z) for z in S], .95), 1.2, 2, where="" if d(y) >= .8 else " LOW: less variable than the model expects")
            ex = (np.exp(-mu) if fam == "poisson" else (th/(th+mu))**th).mean(); z0 = (y == 0).mean(); rep.add("Share of zeros, observed against expected (difference)", abs(z0-ex), np.quantile([abs((z == 0).mean()-ex) for z in S], .95), .03, .1, where=f" ({z0:.1%} against {ex:.1%})")
        u = {"poisson": lambda: stats.poisson.cdf(y-1, mu)+rng.random(n)*stats.poisson.pmf(y, mu), "nb": lambda: stats.nbinom.cdf(y-1, th, th/(th+mu))+rng.random(n)*stats.nbinom.pmf(y, th, th/(th+mu)), "gamma": lambda: stats.gamma.cdf(y, th, scale=mu/th)}[fam](); q = np.arange(1, n+1)/n; u = np.sort(u)
        if fam == "gamma":
            g, L = smoother(np.log(mu)); f2 = lambda E: (lambda m: np.sqrt(m.max(-1)/m.min(-1)))(np.clip((E**2)@L.T, 1e-9, None)); rep.add("Relative spread across fitted values (highest/lowest)", f2(e), np.quantile([f2(rng.permutation(e)) for _ in range(300)], .95), 1.5, 3)
        rep.add("Shape: largest gap from the model's distribution (quantile residuals)", abs(u-q).max(), 1.36/np.sqrt(n), .04, .1); b = ax[k]; b.plot([0, 1], [0, 1], c="crimson", lw=1); b.plot(q, u, c="k", lw=1.5); b.fill_between(q, q-1.36/np.sqrt(n), q+1.36/np.sqrt(n), color="grey", alpha=.25, lw=0); b.set(title="Quantile residuals (band: model is right)", xlabel="Expected", ylabel="Observed", xlim=(0, 1), ylim=(0, 1))
    for b in ax[K:]: b.axis("off")
    if a.cluster: rep.notes.append(f"Noise limits keep the rows of {cl.max()+1} clusters together.")
    if kind == "ratio": rep.notes.append("A log ratio of 0.1 is about 10%, and 0.3 about 35%.")
    fig.tight_layout(); return fig

def support(D, a):
    """Who still follows each strategy over time, and how much rests on a few people. Limits are rules of thumb."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    D.columns = [c.replace("_", " ") for c in D.columns]; need = ["strategy", "interval", "still following", "largest weight", "effective people", "at the bound"]
    if set(need)-set(D.columns): stop("not a table from support(). Missing: "+", ".join(sorted(set(need)-set(D.columns))))
    b = D["at the bound"].astype(str).str.rstrip("%").astype(float); e, w = D["effective people"], D["largest weight"]; at = lambda i: f"{D.strategy[i]}, interval {D.interval[i]}"; V = []; L = []
    for name, v, i, bad, mild, text in (("Fewest effective people", e, e.idxmin(), lambda x: x < 50, lambda x: x < 200, "200, 50"), ("Largest weight", w, w.idxmax(), lambda x: False, lambda x: x > 20, "20"), ("Share at the bound, %", b, b.idxmax(), lambda x: x > 5, lambda x: x > 0, "0, 5")):
        q = "serious" if bad(v[i]) else "mild" if mild(v[i]) else "none"; V.append(q); L.append(f"{name}: {v[i]:g} ({at(i)}; cutoffs {text}) | {q}")
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for j, (c, t) in enumerate((("still following", "Still following the strategy (people)"), ("effective people", "Effective people, after weighting"), ("largest weight", "Largest weight"))):
        for k, (n, g) in enumerate(D.groupby("strategy", sort=False)): ax[j].plot(g.interval, g[c], marker="o", color=f"C{k}", ls=["-", "--", ":"][k % 3], label=n)
        ax[j].set(title=t, xlabel="Interval", ylim=(0, None)); ax[j].set_xticks(sorted(D.interval.unique()))
    ax[0].legend(); fig.tight_layout(); fig.savefig(a.out+".png", dpi=90); plt.close(fig)
    txt = "\n".join(["support", *L, f"MEASURED VERDICT: {worst(V)}", "Note: rules of thumb, not tests. Events under each strategy matter more than people."]); open(a.out+".txt", "w").write(txt+"\n"); print(txt if a.show else f"Figure: {a.out}.png\nResults: {a.out}.txt\nView the figure first and note anything unusual. Then read the results.")
def main():
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument("kind", choices="ols residuals qq schoenfeld cox fit form overlap eventstudy funnel acf calibration mcmc balance support".split()); P.add_argument("csv")
    for o in "y fitted resid col time event p group weights color mu family entry id cluster est se".split(): P.add_argument("--"+o)
    P.add_argument("--x", nargs="+"); P.add_argument("--by", nargs="+"); P.add_argument("--shape", type=float); P.add_argument("--chains", nargs="+"); P.add_argument("--season", type=int); P.add_argument("--out", default="diagnose"); P.add_argument("--show", action="store_true"); P.add_argument("--seed", type=int, default=1); a = P.parse_args()
    need = dict(ols="y x", residuals="fitted resid", qq="col", schoenfeld="time resid", cox="time event x", acf="col", calibration="p y", mcmc="chains", balance="group x", fit="y mu", form="resid x", overlap="p group", eventstudy="time est se", funnel="est se", support="")[a.kind].split()
    miss = [o for o in need if not getattr(a, o)]
    if miss: stop(f"{a.kind} needs --"+" --".join(miss))
    D = pd.read_csv(a.csv); cols = []
    if a.kind == "support": return support(D, a)
    for o in need+["weights", "color"]+({"fit": ["x", "by", "cluster"], "cox": ["entry", "id"]}.get(a.kind, [])):
        v = getattr(a, o); cols += v if isinstance(v, list) else [v] if v else []
    bad = [c for c in cols if c not in D]
    if bad: stop(f"no column named {', '.join(bad)}. Columns: {', '.join(map(str, D.columns))}")
    keys = {a.group, a.color, a.id, a.cluster, *(a.by or [])}-{None}; D = D[list(dict.fromkeys(cols))]
    for c in D: 
        if c not in keys: D[c] = pd.to_numeric(D[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
    n0 = len(D); gone = int(D.isna().any(axis=1).sum()); rep = Report(); rng = np.random.default_rng(a.seed)
    if gone and a.kind == "acf": stop(f"{gone} missing or non-numeric values. Dropping them would shift the lags, so fill or remove them first")
    D = D.dropna().reset_index()
    if gone: rep.notes.append(f"{gone} of {n0} rows dropped: missing or non-numeric values.")
    if len(D) > CAP and a.kind not in ("acf", "mcmc", "balance", "cox", "overlap", "eventstudy", "funnel"): rep.notes.append(f"Used a random {CAP:,} of {len(D):,} rows."); D = D.sample(CAP, random_state=a.seed).sort_index()
    n = len(D)
    if n < (4 if a.kind in ("funnel", "eventstudy") else 8): stop(f"only {n} usable rows")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    al = float(np.clip(12/np.sqrt(n), .08, .7)); kw = dict(s=float(np.clip(300/np.sqrt(n), 4, 24)), alpha=al, lw=0); fig = None; forced = None

    if a.kind in ("ols", "residuals"):
        if a.kind == "ols":
            X = np.c_[np.ones(n), D[a.x].to_numpy(float)]; y = D[a.y].to_numpy(float)
            if np.linalg.matrix_rank(X) < X.shape[1] or n <= X.shape[1]+2: stop("predictors are redundant, constant, or too many for this n")
            Q = np.linalg.qr(X)[0]; fit = Q@(Q.T@y); r = y-fit
        else:
            fit, r = D[a.fitted].to_numpy(float), D[a.resid].to_numpy(float); Q = np.linalg.qr(np.c_[np.ones(n), fit])[0]
        if r.std() < 1e-10*max(1, abs(fit).max()): stop("residuals are essentially zero")
        g, sm, sq, h = residual_core(fit, r, Q, rep, rng); z = r/np.sqrt((r**2).sum()/(n-Q.shape[1]))/np.sqrt(np.clip(1-h, 1e-6, None)); q, Z, lo, hi = qq_core(z, rep, rng, lv=.9875)
        if a.kind == "ols":
            cd = z**2*h/(1-h)/Q.shape[1]; i = int(cd.argmax()); rep.add("Influence (largest Cook's distance)", cd[i], None, .5, 1, where=f" at data row {D['index'].iloc[i]+1}")
        i = int(abs(r).argmax()); keep = np.arange(n) != i; t = Report(); Q2 = np.linalg.qr((X if a.kind == "ols" else np.c_[np.ones(n), fit])[keep])[0]
        y2 = (y if a.kind == "ols" else r)[keep]; r2 = y2-Q2@(Q2.T@y2); residual_core(y2-r2 if a.kind == "ols" else fit[keep], r2, Q2, t, rng); qq_core(r2, t, rng, lv=.9875)
        ch = [f"{A.split(' (')[0]} {u}->{v}" for A, u, v in zip(t.rows, rep.verdicts, t.verdicts) if u != v and not A.startswith("Tails")]
        rep.notes.append(f"Without the largest residual (data row {D['index'].iloc[i]+1}): "+("; ".join(ch) if ch else "same verdicts")+".")
        if len(np.unique(r+fit)) <= 2: forced = "cant_tell"; rep.notes.append("The outcome has two values. Linear-model checks don't apply: use calibration or quantile residuals.")
        fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), width_ratios=[1.35, 1.35, 1])
        grp = [(None, np.ones(n, bool))] if not a.color else [(k, (D[a.color] == k).to_numpy()) for k in D[a.color].unique()[:8]]
        for k, (lab, mk) in enumerate(grp): 
            for b, v in ((ax[0], r), (ax[1], np.sqrt(abs(z)))): b.scatter(fit[mk], v[mk], color="k" if lab is None else f"C{k}", label=lab, **kw)
        ax[0].plot(g, sm, c="crimson", lw=2); ax[0].axhline(0, c="grey", ls="--", lw=1); ax[1].plot(g, sq, c="crimson", lw=2); ax[1].set_ylim(0)
        ax[0].set(title="Residuals vs fitted", xlabel="Fitted", ylabel="Residual"); ax[1].set(title="Scale-location", xlabel="Fitted", ylabel="sqrt |standardized residual|")
        if a.color: ax[0].legend(fontsize=8)
        qa = ax[2]
    elif a.kind == "qq":
        v = D[a.col].to_numpy(float)
        if v.std() == 0: stop("the column is constant")
        q, Z, lo, hi = qq_core(v, rep, rng); fig, qa = plt.subplots(figsize=(5.5, 5.5))
    if a.kind in ("ols", "residuals", "qq"):
        qa.fill_between(q, lo, hi, color="grey", alpha=.25, lw=0); qa.plot(q, q, c="crimson", lw=1); qa.scatter(q, Z, c="k", **{**kw, "alpha": max(al, .35)}); qa.set(title="Normal Q-Q (band: normal data)", xlabel="Theoretical", ylabel="Sample (SDs)")
    if a.kind in ("schoenfeld", "cox"):
        if a.kind == "cox":
            try: from lifelines import CoxPHFitter
            except ImportError: stop("lifelines isn't installed. Export scaled Schoenfeld residuals and use the schoenfeld command")
            E = D[[a.time, a.event]+a.x].copy()
            for c in a.x:
                if E[c].nunique() > 2: E[c] = (E[c]-E[c].mean())/E[c].std()
            if a.entry: E, f, T, sets = entry_schoenfeld(CoxPHFitter, E, D, a)
            else: f = CoxPHFitter().fit(E, a.time, a.event); R = f.compute_residuals(E, "scaled_schoenfeld"); T = E[a.time].loc[R.index].to_numpy(); sets = [(c, T, R[c].to_numpy()+f.params_[c]) for c in a.x]; rep.notes.append("Beta is per SD for covariates with more than two values.")
        else: sets = [(a.resid, D[a.time].to_numpy(float), D[a.resid].to_numpy(float))]; rep.notes.append("Size assumes residuals on the beta scale, for a 0/1 covariate or per SD.")
        if len(sets[0][1]) < 15: forced = "cant_tell"; rep.notes.append("Under 15 events: too few to judge.")
        nc = min(3, len(sets)); fig, ax = plt.subplots(-(-len(sets)//nc), nc, figsize=(6.5*nc if nc < 3 else 15, 4*(-(-len(sets)//nc))), squeeze=False)
        for b, (c, T, s) in zip(ax.flat, sets):
            o = np.argsort(T, kind="stable"); s, T = s[o], T[o]; u = np.arange(len(s))/len(s); g, L = smoother(u); rg = lambda M: np.ptp(M@L.T, axis=1); sm = L@s
            if a.kind == "cox" and a.id: ids = pd.factorize(D[a.id])[0][np.flatnonzero(D[a.event].to_numpy(float) == 1)]; ids = ids[np.argsort(D[a.time].to_numpy(float)[np.flatnonzero(D[a.event].to_numpy(float) == 1)], kind="stable")]; M0 = (s-np.interp(u, g, sm))*rng.choice([-1., 1.], (400, ids.max()+1))[:, ids]; M0 -= M0.mean(1)[:, None]
            else: M0 = np.array([rng.permutation(s) for _ in range(400)])
            lim = np.quantile(rg(M0), 1-.05/len(sets)); rep.add(f"{c}: change in beta over follow-up", np.ptp(sm), lim, .3, 1, where=f" (HR shifts {np.exp(min(np.ptp(sm), 9)):.1f}x, from beta {sm[0]:.2f} to {sm[-1]:.2f})")
            b.scatter(T, s, c="k", s=14, alpha=float(np.clip(12/np.sqrt(len(s)), .15, .7)), lw=0); b.plot(np.interp(g, u, T), sm, c="crimson", lw=2); b.axhline(s.mean(), c="grey", ls="--", lw=1); l, h = np.quantile(s, [.01, .99]); b.set(title=c, xlabel="Time", ylabel="Beta(t)", ylim=(l-.2*(h-l), h+.2*(h-l)))
        for b in list(ax.flat)[len(sets):]: b.axis("off")
        rep.notes.append("The y-axis is cut at the 1st and 99th percentiles, plus a margin.")
    if a.kind == "fit": fig = fit_check(D, a, rep, rng, plt)
    if a.kind == "form":
        e = D[a.resid].to_numpy(float); e = e-e.mean(); k = len(a.x); nc = min(3, k); fig, ax = plt.subplots(-(-k//nc), nc, figsize=(6*nc if nc < 3 else 15, 4*(-(-k//nc))), squeeze=False)
        for b, c in zip(ax.flat, a.x):
            x = D[c].to_numpy(float)
            if len(np.unique(x)) < 5: stop(f"{c} has too few values for a curve. Use fit --by")
            Q = np.linalg.qr(np.c_[np.ones(n), x])[0]; g, L = smoother(x); res = e-Q@(Q.T@e); sm = L@res; N = np.array([rng.permutation(res) for _ in range(400)]); N -= (N@Q)@Q.T
            rep.add(f"{c}: departure from a straight line (residual SDs)", np.ptp(sm)/res.std(), np.quantile(np.ptp(N@L.T, axis=1), 1-.05/k)/res.std(), .3, .8); line = Q@(Q.T@e); o = np.argsort(x)
            b.scatter(x, e, c="k", **kw); b.plot(g, L@e, c="crimson", lw=2); b.plot(x[o], line[o], c="grey", ls="--", lw=1); b.set(title=c, xlabel=c, ylabel="Residual")
        for b in list(ax.flat)[k:]: b.axis("off")
        rep.notes.append("Red: smoothed residuals. Dashed: best straight line. A slope alone isn't a violation if the residuals come from a model without this covariate.")
    if a.kind == "overlap":
        G = D[a.group]; lv = sorted(G.unique()); p = D[a.p].to_numpy(float)
        if len(lv) != 2: stop("--group must have two values")
        if p.min() < 0 or p.max() > 1: stop("--p must be between 0 and 1")
        A, B = (G == lv[0]).to_numpy(), (G == lv[1]).to_numpy(); out = lambda s, o: ((p[s] < np.quantile(p[o], .001)) | (p[s] > np.quantile(p[o], .999))).mean(); sh = [out(A, B), out(B, A)]; ext = ((p < .05) | (p > .95)).mean()
        rep.add("Largest share of a group outside the other group's range", max(sh), None, .05, .25, where=f" ({lv[int(np.argmax(sh))]})"); rep.add("Share with a chance under 0.05 or over 0.95", ext, None, .05, .25); rep.notes.append(f"Group sizes {A.sum()} and {B.sum()}."+(" Under 50 in a group: gaps may be chance." if min(A.sum(), B.sum()) < 50 else ""))
        fig, ax = plt.subplots(figsize=(8, 4)); bins = np.linspace(0, 1, 41); ax.hist(p[B], bins, color="#4477aa", label=str(lv[1])); hh, _ = np.histogram(p[A], bins); ax.bar(bins[:-1], -hh, np.diff(bins), align="edge", color="#999999", label=str(lv[0])); ax.axhline(0, c="k", lw=.8); ax.legend(); ax.set(title="Overlap: one group up, the other down", xlabel="Predicted chance of exposure", ylabel="Count"); ax.set_yticks(ax.get_yticks(), [f"{abs(t):.0f}" for t in ax.get_yticks()])
    if a.kind == "eventstudy":
        D = D.sort_values(a.time); t, b, s = (D[c].to_numpy(float) for c in (a.time, a.est, a.se)); pre, post = t < 0, t >= 0
        if pre.sum() < 3 or not post.any(): stop("needs at least 3 periods before treatment and one after")
        w = 1/np.where(s[pre] > 0, s[pre], s[pre][s[pre] > 0].min())**2; T = t[pre]; tb = np.average(T, weights=w); sl = (w*(T-tb)*b[pre]).sum()/(w*(T-tb)**2).sum(); se_sl = 1/np.sqrt((w*(T-tb)**2).sum()); mid = t[post].mean()-t[pre].max(); eff = b[post].mean(); bias = sl*mid; hw = 1.96*se_sl*mid
        sh = abs(bias)/max(abs(eff), 1e-12); rep.add("Trend before treatment, carried forward, as a share of the effect", sh, 1.96*se_sl*mid/max(abs(eff), 1e-12), .2, .5, where=f" (slope {sl:.3g} per period, effect {eff:.3g})")
        if hw > .5*abs(eff) and abs(bias) <= hw: forced = "cant_tell"; rep.notes.append(f"A trend that explains {hw/max(abs(eff), 1e-12):.0%} of the effect would not be detected here. A flat-looking pre-period is weak evidence.")
        if bias*eff < 0: rep.notes.append("The earlier trend runs against the effect, so the effect may be understated.")
        rep.notes.append("Treats the coefficients as independent. They share a reference period, so the noise limit is approximate.")
        fig, ax = plt.subplots(figsize=(8, 4.2)); ax.errorbar(t, b, 1.96*s, fmt="o", c="k", capsize=3); ax.axhline(0, c="grey", lw=1); ax.axvline(-.5, c="grey", ls=":", lw=1); c0 = np.average(b[pre], weights=w); ax.plot(t, c0+sl*(t-tb), c="crimson", ls="--", lw=1.5, label="Pre-treatment trend, carried forward"); ax.legend(); ax.set(title="Event study", xlabel="Periods from treatment", ylabel="Coefficient")
    if a.kind == "funnel":
        b, s = D[a.est].to_numpy(float), D[a.se].to_numpy(float); w = 1/s**2; mu = (w*b).sum()/w.sum(); tau = max(0., ((w*(b-mu)**2).sum()-(n-1))/(w.sum()-(w**2).sum()/w.sum())); v = 1/(s**2+tau); xb = (v*s).sum()/v.sum(); k = (v*(s-xb)*b).sum()/(v*(s-xb)**2).sum(); i0 = (v*b).sum()/v.sum()-k*xb; re = b-i0-k*s; se_k = np.sqrt(max((v*re**2).sum()/(n-2), 1)/(v*(s-xb)**2).sum()); from scipy.stats import t as tt
        big = np.quantile(s, .9)-np.quantile(s, .1); rep.add("Shift from precise to imprecise studies, in typical standard errors", abs(k*big)/np.median(s), tt.ppf(.975, n-2)*se_k*big/np.median(s), .5, 1, where=f" (slope {k:.2f}, Egger-type p = {2*tt.sf(abs(k/se_k), n-2):.3f})"); m2 = (v*b).sum()/v.sum(); rep.notes.append(f"Pooled {m2:.3g}; expected in a very large study, if the pattern is bias: {i0:.3g}.")
        if n < 10: forced = "cant_tell"; rep.notes.append("Under 10 studies: too few to judge.")
        fig, ax = plt.subplots(figsize=(6, 5)); ax.scatter(b, s, c="k", s=22); m = s.max()*1.05; ax.plot([m2-1.96*m, m2, m2+1.96*m], [m, 0, m], c="grey", ls="--", lw=1); ax.axvline(m2, c="grey", lw=1); ax.plot([i0, i0+k*m], [0, m], c="crimson", lw=1.5); ax.set_ylim(m, 0); ax.set(title="Funnel (red: shift with precision)", xlabel="Effect", ylabel="Standard error")
    if a.kind == "acf":
        v = D[a.col].to_numpy(float); v = v-v.mean(); K = min(max(30, 2*(a.season or 0)), n//3)
        if (v**2).sum() == 0: stop("the column is constant")
        if a.season and a.season > K: stop("too few rows for that season")
        c = np.array([(v[k:]*v[:n-k]).sum() for k in range(K+1)])/(v**2).sum(); lim = 1.96/np.sqrt(n); rep.add("Lag 1 autocorrelation (absolute)", abs(c[1]), lim, .1, .3)
        if a.season: rep.add(f"Lag {a.season} autocorrelation (absolute)", abs(c[a.season]), lim, .1, .3)
        o = [k for k in range(2, K+1) if k != a.season]; k = max(o, key=lambda k: abs(c[k])); rep.add(f"Largest other lag ({k})", abs(c[k]), NormalDist().inv_cdf(1-.025/len(o))/np.sqrt(n), .1, .3)
        fig, ax = plt.subplots(1, 2, figsize=(13, 4)); ax[0].plot(v, c="k", lw=.7); ax[0].set(title="Series in row order", xlabel="Row"); ax[1].vlines(range(1, K+1), 0, c[1:], lw=2); ax[1].axhline(0, c="k", lw=.8); [ax[1].axhline(s*lim, c="crimson", ls="--", lw=1) for s in (-1, 1)]; ax[1].set(title="Autocorrelation (lag 0 omitted)", xlabel="Lag")
    if a.kind == "calibration":
        p, y = D[a.p].to_numpy(float), D[a.y].to_numpy(float)
        if not set(np.unique(y)) <= {0., 1.} or p.min() < 0 or p.max() > 1: stop("--y must be 0/1 and --p between 0 and 1")
        o = np.argsort(p, kind="stable"); p, y = p[o], y[o]; I = np.array_split(np.arange(n), min(10, max(3, n//20))); f = lambda M: np.array([M[:, i].mean(1)-p[i].mean() for i in I]).T; gp = f(y[None])[0]; k = int(abs(gp).argmax())
        rep.add("Largest gap across bins", abs(gp[k]), np.quantile(abs(f((rng.random((400, n)) < p).astype(float))).max(1), .95), .04, .12, where=f" (observed minus predicted {gp[k]:+.2f} near p={p[I[k]].mean():.2f})"); ev = int(min(y.sum(), n-y.sum()))
        rep.notes.append(f"Mean predicted {p.mean():.3f}, observed {y.mean():.3f}; {ev} events in the rarer class"+(", so any curve is unreliable." if ev < 100 else "."))
        fig, ax = plt.subplots(figsize=(5.8, 5.8)); se = [1.96*np.sqrt(max(y[i].mean()*(1-y[i].mean()), .25/len(i))/len(i)) for i in I]; ax.plot([0, 1], [0, 1], ls="--", c="grey"); ax.errorbar([p[i].mean() for i in I], [y[i].mean() for i in I], se, fmt="o", c="k", capsize=3); ax.hist(p, 40, weights=np.full(n, .5/n), color="C0", alpha=.4); ax.set(title="Calibration (bars: where predictions lie)", xlabel="Predicted", ylabel="Observed", xlim=(0, 1), ylim=(0, 1))
    if a.kind == "mcmc":
        X = D[a.chains].to_numpy(float); m = X.shape[1]
        if m < 2: forced = "cant_tell"; rep.notes.append("One chain can't show convergence. Run at least four.")
        if (X.std(0) == 0).any(): forced = "serious"; rep.notes.append("At least one chain never moves.")
        else:
            rh, es = ess_rhat(X); v = "serious" if rh > 1.05 or es < 100 else "mild" if rh > 1.01 or es < 400 else "none"; rep.verdicts.append(v); rep.rows.append(f"R-hat {rh:.3f} (cutoffs 1.01, 1.05), effective sample size {es:.0f} (cutoffs 400, 100) | {v}")
        fig, ax = plt.subplots(2, m, figsize=(min(3.4*m, 14), 5), squeeze=False, sharey="row"); rk = pd.Series(X.ravel()).rank().to_numpy().reshape(X.shape); yl = (X.min(), X.max())
        for i in range(m): ax[0, i].plot(X[:, i], lw=.5, c=f"C{i}"); ax[0, i].set(title=f"Chain {i+1}", ylim=yl); ax[1, i].hist(rk[:, i], 20, range=(0, X.size), color=f"C{i}"); ax[1, i].axhline(n/20, c="k", ls="--", lw=1)
        ax[0, 0].set_ylabel("Draws"); ax[1, 0].set_ylabel("Rank histogram")
    if a.kind == "balance":
        G = D[a.group]; lv = sorted(G.unique())
        if len(lv) != 2: stop("--group must have two values")
        w = D[a.weights].to_numpy(float) if a.weights else np.ones(n); X = D[a.x].to_numpy(float); A, B = (G == lv[0]).to_numpy(), (G == lv[1]).to_numpy()
        if (w < 0).any() or w[A].sum() <= 0 or w[B].sum() <= 0: stop("weights must be non-negative and not all zero in a group")
        sd = np.sqrt((X[A].var(0, ddof=1)+X[B].var(0, ddof=1))/2); sd[sd == 0] = np.nan; smd = lambda w: (np.average(X[B], 0, w[B])-np.average(X[A], 0, w[A]))/sd; u, s = smd(np.ones(n)), smd(w)
        if np.isnan(s).all(): stop("all covariates are constant")
        i = int(np.nanargmax(abs(s))); rep.add("Largest absolute standardized difference"+(" after weighting" if a.weights else ""), abs(s[i]), None, .1, .25, where=f" ({a.x[i]})"); bad = [f"{c} {v:+.2f}" for c, v in zip(a.x, s) if abs(v) > .1]; rep.notes.append("Over 0.1: "+(", ".join(bad) or "none")+".")
        if a.weights: rep.notes.append("Effective sample sizes: "+", ".join(f"{l}: {w[k].sum()**2/(w[k]**2).sum():.0f} of {k.sum()}" for l, k in zip(lv, (A, B)))+".")
        else: rep.notes.append("No weights given, so this describes the rows as supplied: matched data, or unadjusted groups.")
        o = np.argsort(abs(np.nan_to_num(s))); fig, ax = plt.subplots(figsize=(7, 1.5+.35*len(a.x))); nm = [a.x[k] for k in o]
        if a.weights: ax.scatter(u[o], nm, c="C3", marker="x", label="Before weighting")
        ax.scatter(s[o], nm, c="C0", label="After weighting" if a.weights else "As supplied"); ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.0), ncol=2, frameon=False); ax.axvline(0, c="k", lw=.8); [ax.axvline(t, ls="--", c="grey") for t in (-.1, .1)]; ax.set(xlabel="Standardized mean difference")
    fig.tight_layout(); fig.savefig(a.out+".png", dpi=90); plt.close(fig)
    txt = "\n".join([f"{a.kind}, n={n}", *rep.rows, f"MEASURED VERDICT: {forced or worst(rep.verdicts)}", *("Note: "+t for t in rep.notes)]); open(a.out+".txt", "w").write(txt+"\n")
    print(txt if a.show else f"Figure: {a.out}.png\nResults: {a.out}.txt\nView the figure first and note anything unusual. Then read the results.")
main()
