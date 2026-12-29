"""Checks C1-C7. Writes figures/ and check_numbers.csv."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from statsmodels.nonparametric.smoothers_lowess import lowess
from scipy.stats import chi2
from lifelines import CoxPHFitter, KaplanMeierFitter
import model as M
os.makedirs("figures", exist_ok=True); N = []; A, B, G = "#b85c00", "#1f6fb2", "#888888"
say = lambda c, k, v: N.append(dict(check=c, number=k, value=v))
d = M.prepare("data/heart_failure.csv"); rng = np.random.default_rng(20230630)
D = [M.impute(d, rng) for _ in range(40)]


def smooth(x, y): s = lowess(y, x, 2 / 3); k = (s[:, 0] >= np.quantile(x, .05)) & (s[:, 0] <= np.quantile(x, .95)); return s, s[k]


def scho(X, t, e, a):
    """Scaled Schoenfeld residuals on the beta scale (constant coefficient added)."""
    b, V, _ = M.cox(X, t, e, a); w = np.exp(X @ b); T, r = [], []
    for i in np.flatnonzero(e == 1):
        k = (t >= t[i]) & (a == a[i]); r.append(X[i] - w[k] @ X[k] / w[k].sum()); T.append(t[i])
    return np.array(T), len(r) * np.array(r) @ V + b


def panel(ax, x, y, xl, flat):
    s, m = smooth(x, y); ax.plot(x, y, ".", c=G, ms=4, alpha=.6); ax.plot(s[:, 0], s[:, 1], c=B, lw=2)
    ax.axhline(flat, c="k", ls="--", lw=1); ax.set_xlabel(xl); return m


# C1, C6 Schoenfeld
def schoen(x, drug):
    X = np.column_stack([x.b, x[M.COV]]) if drug else x[M.COV].values
    return scho(X, x.t.values, x.e.values, np.zeros(len(x)) if drug else x.b.values)
fig, ax = plt.subplots(2, 3, figsize=(13, 7)); ax = ax.ravel(); acc = {c: [] for c in M.COV}
for j, x in enumerate(D):
    T, r = schoen(x, False)
    for i, c in enumerate(M.COV):
        sd = 1 if c in ("male", "kidney") else x[c].std(); y = r[:, i] * sd
        m = panel(ax[i], T / M.MONTH, y, "months", y.mean()) if j == 0 else smooth(T / M.MONTH, y)[1]
        acc[c].append((np.ptp(m[:, 1]), np.ptp(m[:, 1]) / y.std()))
        if j == 0: ax[i].set_title(c); ax[i].set_ylabel("beta(t)")
for c in M.COV: v = np.mean(acc[c], 0); say("C1", c + ": change in beta", v[0]); say("C1", c + ": range in SDs", v[1])
ax[5].axis("off"); fig.tight_layout(); fig.savefig("figures/c1.png", dpi=90); plt.close()
v = []
for j, x in enumerate(D):
    T, r = schoen(x, True)
    if j == 0:
        fig, ax = plt.subplots(1, 2, figsize=(13, 5)); m = panel(ax[0], T / M.MONTH, r[:, 0], "months", r[:, 0].mean()); ax[0].axhline(0, c=A, ls=":")
        ax[0].set_title("Drug: beta(t), log HR of B/A. Dotted: no effect"); ax[0].set_ylabel("beta(t)")
    else: m = smooth(T / M.MONTH, r[:, 0])[1]
    v.append((np.ptp(m[:, 1]), np.ptp(m[:, 1]) / r[:, 0].std(), m[0, 1], m[-1, 1]))
for k, z in zip(("change in beta", "range in SDs", "smoother at start", "smoother at end"), np.mean(v, 0)): say("C6", k, z)
f, H = {}, {}
for g, col, s in ((0, A, "A"), (1, B, "B")):
    k = d.b == g; km = KaplanMeierFitter().fit(d.t[k], d.e[k]).survival_function_.iloc[:, 0]; km = km[(km < 1) & (km > 0)]
    H[g] = np.log(-np.log(km)); ax[1].step(np.log(H[g].index / M.MONTH), H[g], c=col, where="post", label=s)
ax[1].legend(); ax[1].set_xlabel("log months"); ax[1].set_ylabel("log(-log S)"); fig.tight_layout(); fig.savefig("figures/c6.png", dpi=90); plt.close()
et = np.sort(d.t[d.e == 1].values); q = np.quantile(et, [.2, .4, .6, .8, .95]); gap = [H[1][:x].iloc[-1] - H[0][:x].iloc[-1] for x in q]
for x, g in zip(q, gap): say("C6", "log-log gap at %.0f months" % (x / M.MONTH), g)
say("C6", "log-log gap change", np.ptp(gap))
for name, w in (("before 12 months", 0), ("after 12 months", 1)):
    bs, vs = [], []
    for x in D:
        y = x.copy(); cut = 365.25
        if w: y = y[y.t > cut]
        else: y["e"] = y.e * (y.t <= cut); y["t"] = y.t.clip(upper=cut)
        b, V, _ = M.cox(np.column_stack([y.b, y[M.COV]]), y.t.values, y.e.values, np.zeros(len(y))); bs.append(b[0]); vs.append(V[0, 0])
    m, se = np.mean(bs), np.sqrt(np.mean(vs) + np.var(bs, ddof=1) * (1 + 1 / 40))
    for k, z in (("", 0), (" low", -1.96), (" high", 1.96)): say("C6", "HR " + name + k, np.exp(m + z * se))
# C2 martingale
def mart(x):
    X = x[M.COV].values; b = M.cox(X, x.t.values, x.e.values, x.b.values)[0]; lp = X @ b; o = np.zeros(len(x))
    for g in (0, 1):
        k = (x.b == g).values; et, H0 = M.basehaz(lp[k], x.t.values[k], x.e.values[k]); o[k] = np.r_[0, H0][np.searchsorted(et, x.t.values[k], side="right")] * np.exp(lp[k])
    return x.e.values - o
fig, ax = plt.subplots(1, 3, figsize=(13, 4.3)); obs = d.ef.notna().values; acc = {c: [] for c in ("age", "ef", "year")}
for j, x in enumerate(D):
    r = mart(x)
    ll0 = M.cox(x[M.COV].values, x.t.values, x.e.values, x.b.values)[2]
    for i, c in enumerate(acc):
        k = obs if c == "ef" else np.ones(350, bool); xx, y = x[c].values[k], r[k]
        m = panel(ax[i], xx, y, c + {"age": " (decades from 68)", "ef": " (tens of points from 41)", "year": " (from July 2020)"}[c], 0) if j == 0 else smooth(xx, y)[1]
        acc[c].append((np.ptp(m[:, 1]) / y.std(), 2 * (M.cox(M.design(x, (c,)), x.t.values, x.e.values, x.b.values)[2] - ll0)))
for c in acc: v = np.mean(acc[c], 0); say("C2", c + ": range in SDs", v[0]); say("C2", c + ": LR chi2 (2 df), mean", v[1]); say("C2", c + ": p of mean chi2", chi2.sf(v[1], 2))
ax[0].set_ylabel("martingale residual"); fig.tight_layout(); fig.savefig("figures/c2.png", dpi=90); plt.close()
# C3 overlap, C7 balance
a = d.b.values == 1; v = []; bal = []
smd = lambda x, w: (np.average(x[a], weights=w[a]) - np.average(x[~a], weights=w[~a])) / np.sqrt((x[a].var(ddof=1) + x[~a].var(ddof=1)) / 2)
for x in D:
    p = M.propensity(x); w = M.weights(x); ess = lambda k: w[k].sum()**2 / (w[k]**2).sum()
    v.append((((p[a] < p[~a].min()) | (p[a] > p[~a].max())).mean(), ((p[~a] < p[a].min()) | (p[~a] > p[a].max())).mean(), p.min(), p.max(), w.max(), ess(~a), ess(a)))
    bal.append([[smd(x[c].values, np.ones(350)), smd(x[c].values, w)] for c in M.COV])
for k, z in zip(("share of B outside A", "share of A outside B", "lowest propensity", "highest propensity", "largest weight", "effective n, A", "effective n, B"), np.mean(v, 0)): say("C3", k, z)
p = M.propensity(D[0]); bins = np.linspace(0, 1, 31); fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(p[a], bins, color=B, label="B"); h, _ = np.histogram(p[~a], bins); ax.bar(bins[:-1], -h, np.diff(bins), align="edge", color=A, label="A")
ax.legend(); ax.set_xlabel("chance of getting B"); ax.set_ylabel("patients (A shown below)"); fig.tight_layout(); fig.savefig("figures/c3.png", dpi=90); plt.close()
bal = np.mean(bal, 0); fig, ax = plt.subplots(figsize=(8, 4)); ax.plot(bal[:, 0], M.COV, "o", mfc="none", c=G, ms=9, label="unweighted"); ax.plot(bal[:, 1], M.COV, "o", c=B, label="weighted")
for z in (-.1, .1): ax.axvline(z, ls="--", c="k", lw=.8)
ax.axvline(0, c="k", lw=.8); ax.legend(); ax.set_xlabel("standardized difference, B − A"); fig.tight_layout(); fig.savefig("figures/c7.png", dpi=90); plt.close()
for c, z in zip(M.COV, bal): say("C7", c + ": SMD before", z[0]); say("C7", c + ": SMD weighted", z[1])
# C4 influence
r = pd.read_csv("results.csv"); se = float(r[(r["item"] == "M1") & (r.quantity == "rmst_diff")].note.iloc[0].split("boot SE ")[1].split(",")[0])
full = np.array([M.m1(x)["rmst_diff"] for x in D[:10]])
inf = np.mean([[f - M.m1(x.drop(i))["rmst_diff"] for i in range(350)] for f, x in zip(full, D[:10])], 0) / se
fig, ax = plt.subplots(figsize=(8, 4)); ax.vlines(np.arange(350), 0, inf, color=B, lw=1); ax.axhline(0, c="k", lw=.8); ax.set_ylim(-1.05, 1.05); ax.set_xlabel("patient (row)"); ax.set_ylabel("change in RMST difference, SEs"); fig.tight_layout(); fig.savefig("figures/c4.png", dpi=90); plt.close()
i = np.abs(inf).argmax(); say("C4", "largest change, SEs", inf[i]); say("C4", "patient id", d.id[i])
# C5 imputation
miss = ~obs; I = np.concatenate([x.ef.values[miss] for x in D]) * 10 + 41; O = d.ef.values[obs] * 10 + 41
fig, ax = plt.subplots(figsize=(8, 4)); bn = np.arange(5, 86, 4); ax.hist(O, bn, density=True, color=G, alpha=.6, label="measured"); ax.hist(I, bn, density=True, histtype="step", color=B, lw=2, label="imputed (40 datasets)")
ax.legend(); ax.set_xlabel("ejection fraction, %"); fig.tight_layout(); fig.savefig("figures/c5.png", dpi=90); plt.close()
for k, z in (("mean measured", O.mean()), ("mean imputed", I.mean()), ("SD ratio imputed/measured", I.std() / O.std()), ("share outside 10-80", ((I < 10) | (I > 80)).mean())): say("C5", k, z)
# our Cox code against lifelines
x = D[0]; l = CoxPHFitter().fit(x[M.COV + ["b", "t", "e"]], "t", "e", strata=["b"]).params_[M.COV]
say("code", "largest gap from lifelines coefficient", np.abs(l.values - M.cox(x[M.COV].values, x.t.values, x.e.values, x.b.values)[0]).max())
# result figure
fig, ax = plt.subplots(figsize=(8, 5)); g = np.linspace(0, M.TAU, 400)
for k, col, s in ((0, A, "A (usual)"), (1, B, "B (newer)")):
    y = np.mean([[M.at(*cv, z) for z in g] for cv in (M.curves(x)[k] for x in D)], 0); ax.plot(g / M.MONTH, y, c=col, lw=2, label=s); ax.annotate(s, (g[-1] / M.MONTH, y[-1]), xytext=(4, 0), textcoords="offset points", color=col, va="center")
ax.set_ylim(0, 1); ax.set_xlim(0, 42); ax.set_xticks(range(0, 37, 6)); ax.set_xlabel("months after discharge"); ax.set_ylabel("share alive, adjusted"); ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("figures/survival.png", dpi=110); plt.close()
N = pd.DataFrame(N); N.to_csv("check_numbers.csv", index=False); print(N.round(3).to_string())
