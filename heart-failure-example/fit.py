"""Fit M1, M2 and S1-S5 on the real data. Writes results.csv."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import subprocess, sys
from functools import partial
from multiprocessing import Pool
import numpy as np, pandas as pd
import model as M

SEED = 20230630
R = []
sh = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout.strip()


def add(item, q, est, lo=np.nan, hi=np.nan, n=350, scale="", note=""):
    R.append(dict(item=item, quantity=q, commit=COMMIT, planned="yes", n=n, estimate=est, low=lo, high=hi,
                  p="", scale=scale, note=note))


def both(d, tau=M.TAU): return {**M.m1(d, tau), **M.m2(d)}


def run(item, d, f, B, pool, keep, note="", shift=0.0):
    e = M.estimate(d, f, 40, np.random.default_rng(SEED), shift)
    b, bad = M.boot(d, f, B, SEED, shift=shift, pool=pool); q = b.quantile([.025, .975])
    for k in keep:
        it = "M2" if k == "log_hr" else item
        g, name, sc = (np.exp, k[4:], "ratio") if k.startswith("log_") else (float, k, "months" if "rmst" in k else "probability")
        add(it, name, g(e[k]), g(q[k].iloc[0]), g(q[k].iloc[1]), len(d), sc, f"{note} boot SE {b[k].std():.4g}, {bad} of {B} samples failed".strip())
    return e, q


def ev(rr):
    rr = max(rr, 1 / rr); return rr + np.sqrt(rr * (rr - 1))


def links(d):
    """Recorded confounders: ratio of prevalence between drugs, and 36-month risk ratio adjusted for drug and the rest."""
    z = {"age >= 68": ("age", lambda x: x >= 0), "EF <= 41": ("ef", lambda x: x <= 0), "kidney disease": ("kidney", lambda x: x == 1), "male": ("male", lambda x: x == 1)}
    out = {}
    for name, (c, g) in z.items():
        f = d.copy(); f[c] = g(d[c]) * 1.0
        X = np.column_stack([f.b, f[M.COV]]); b = M.cox(X, f.t.values, f.e.values, np.zeros(len(f)))[0]
        et, H = M.basehaz(X @ b, f.t.values, f.e.values); h = H[np.searchsorted(et, M.TAU, side="right") - 1]
        j = 1 + M.COV.index(c); risk = []
        for v in (0, 1):
            Y = X.copy(); Y[:, j] = v; risk.append((1 - np.exp(-h * np.exp(Y @ b))).mean())
        a = f[c][f.b == 1].mean() / f[c][f.b == 0].mean(); r = risk[1] / risk[0]
        out[name + "|a"], out[name + "|y"] = np.log(max(a, 1 / a)), np.log(max(r, 1 / r))
    return out


if __name__ == "__main__":
    assert not sh("git", "status", "--porcelain", "--", "model.py", "fit.py", "plan.md", "data"), "commit first"
    COMMIT = sh("git", "rev-parse", "--short", "HEAD")
    d = M.prepare("data/heart_failure.csv")
    ALL = ["rmst_diff", "rmst_a", "rmst_b", "risk_a", "risk_b", "risk_diff", "log_rr"]
    with Pool() as p:
        for g in (0, 1):
            k = d.b == g; s = "AB"[g]
            add("D1", f"patients_{s}", int(k.sum()), n=int(k.sum())); add("D1", f"deaths_{s}", int(d.e[k].sum()), n=int(k.sum()))
            add("D1", f"deaths_36m_{s}", int((d.e[k] * (d.t[k] <= M.TAU)).sum()), n=int(k.sum()))
            add("D1", f"at_risk_36m_{s}", int((d.t[k] > M.TAU).sum()), n=int(k.sum())); add("D1", f"lost_{s}", int(d.lost[k].sum()), n=int(k.sum()))
        e, q = run("M1", d, both, 2000, p, ALL + ["log_hr"])
        cc = d.dropna(subset=["ef"]).reset_index(drop=True)
        run("S1-complete", cc, M.m1, 1000, p, ["rmst_diff"])
        run("S1-minus10", d, M.m1, 1000, p, ["rmst_diff"], shift=-1.0); run("S1-plus10", d, M.m1, 1000, p, ["rmst_diff"], shift=1.0)
        run("S2", d, M.s2, 1000, p, ["rmst_diff", "risk_diff"])
        for name, dies in [("S3-lostB-die", (0, 1)), ("S3-lostA-die", (1, 0)), ("S3-all-die", (1, 1)), ("S3-all-live", (0, 0))]:
            f = d.copy()
            for g in (0, 1):
                k = d.lost & (d.b == g)
                if dies[g]: f.loc[k, "e"] = 1.0
                else: f.loc[k, "t"] = d.to_end[k]
            run(name, f, M.m1, 1000, p, ["rmst_diff"])
        run("S5-24m", d, partial(M.m1, tau=24 * M.MONTH), 1000, p, ["rmst_diff"])
    lo, hi = np.exp(q.log_rr); rr = np.exp(e.log_rr); near = 1 if lo <= 1 <= hi else (hi if rr < 1 else lo)
    add("S4", "evalue", ev(rr), scale="risk ratio"); add("S4", "evalue_limit", ev(near), scale="risk ratio")
    L = M.estimate(d, links, 40, np.random.default_rng(SEED))
    for k in dict.fromkeys(x.split("|")[0] for x in L.index):
        a, y = np.exp(L[k + "|a"]), np.exp(L[k + "|y"])
        add("S4", k + ": link to drug", a, scale="ratio"); add("S4", k + ": link to death", y, scale="risk ratio")
        add("S4", k + ": most it could shift", a * y / (a + y - 1), scale="risk ratio")
    r = pd.DataFrame(R); r.insert(4, "validated", ""); r.to_csv("results.csv", index=False)
    print(r[["item", "quantity", "n", "estimate", "low", "high", "note"]].round(3).to_string())
