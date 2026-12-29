"""Try the code on fake data: truth recovered, fallbacks work, intervals cover (execute.md step 3)."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import numpy as np, pandas as pd, sys
from multiprocessing import Pool
from functools import partial
from lifelines import CoxPHFitter
import model as M


def make(n, loghr, rng, bend=0.0, early=0.0):
    """loghr: drug effect. bend: quadratic age effect. early: extra kidney log hazard, first year only."""
    age = rng.normal(0, 1.07, n); male = rng.random(n) < .6; ef = rng.normal(0, .9, n)
    kid = rng.random(n) < 1 / (1 + np.exp(1.4 - .4 * age)); year = rng.uniform(-1.5, 1.5, n)
    b = rng.random(n) < 1 / (1 + np.exp(-(.3 - .35 * age - .3 * ef + .4 * kid - .1 * year)))
    lp = .4 * age + .1 * male - .35 * ef + .5 * kid + loghr * b + bend * (age**2 - 1.1)
    r1 = np.exp(lp + early * kid) / 1500; r2 = np.exp(lp) / 1500; E = rng.exponential(size=n)
    T = np.where(E < 365 * r1, E / r1, 365 + (E - 365 * r1) / r2)
    end = (3 - year - .0) * 365.25 - 0; end = (1.5 - year + 1.5) * 365.25
    C = np.minimum(end, rng.exponential(4500, n)); t = np.ceil(np.minimum(T, C))
    ef_obs = np.where(rng.random(n) < 1 / (1 + np.exp(1.9 - .4 * b)), np.nan, ef)
    return pd.DataFrame(dict(b=b * 1., age=age, male=male * 1., ef=ef_obs, kidney=kid * 1., year=year, t=t,
                             e=(T <= C) * 1.)), lp - loghr * b, early * kid


def truth(loghr, bend=0., early=0.):
    _, lp, ex = make(400000, loghr, np.random.default_rng(1), bend, early)
    g = np.arange(5, M.TAU, 10.); out = []
    for h in (0, loghr):
        r1, r2 = np.exp(lp + h + ex) / 1500, np.exp(lp + h) / 1500
        out.append(sum(np.exp(-(r1 * min(x, 365) + r2 * max(x - 365, 0))).mean() * 10 for x in g) / M.MONTH)
    return out[1] - out[0]


def both(d): return {**M.m1(d), **M.m2(d)}


def run(a):
    loghr, seed = a; rng = np.random.default_rng(seed); d = make(350, loghr, rng)[0]
    est = M.estimate(d, both, 20, rng); bs, bad = M.boot(d, both, 200, seed, m=2)
    q = bs.quantile([.025, .975]); return [est.rmst_diff, *q.rmst_diff, bs.rmst_diff.std(), est.log_hr, *q.log_hr, bad]


if __name__ == "__main__":
    rng = np.random.default_rng(3)
    d = M.impute(make(3000, -.7, rng)[0], rng)
    print("strong effect, n=3000: RMST diff %.2f, truth %.2f; log HR %.3f, truth -0.700" % (M.m1(d)["rmst_diff"], truth(-.7), M.m2(d)["log_hr"]))
    print("S2 on the same data: %.2f" % M.s2(d)["rmst_diff"])
    f = CoxPHFitter().fit(d[M.COV + ["b", "t", "e"]], "t", "e")
    print("lifelines log HR %.3f" % f.params_["b"])
    for name, kw, fn in [("age bends: M1", dict(bend=.35), M.m1), ("age bends: B1", dict(bend=.35), partial(M.m1, spline=("age",))),
                         ("kidney early only: M1", dict(early=1.8), M.m1), ("kidney early only: B2", dict(early=1.8), M.s2)]:
        x = [fn(M.impute(make(3000, -.4, r, **kw)[0], r))["rmst_diff"] for r in map(np.random.default_rng, range(40))]
        print("%-24s mean %.2f (se %.2f), truth %.2f" % (name, np.mean(x), np.std(x) / 40**.5, truth(-.4, **kw)))
    with Pool() as p:
        for h in (0., -.4):
            r = np.array(p.map(run, [(h, 1000 + i) for i in range(400)], chunksize=5)); T = truth(h)
            c = lambda lo, hi, t: "coverage %.3f, misses low/high %.3f/%.3f" % (((lo <= t) & (t <= hi)).mean(), (hi < t).mean(), (lo > t).mean())
            print("log HR %.1f, RMST truth %.2f: mean %.2f, SD %.2f, mean boot SE %.2f, %s, half-width %.2f" % (h, T, r[:, 0].mean(), r[:, 0].std(), r[:, 3].mean(), c(r[:, 1], r[:, 2], T), (r[:, 2] - r[:, 1]).mean() / 2))
            print("   M2: mean %.3f, %s; failed samples %d" % (r[:, 4].mean(), c(r[:, 5], r[:, 6], h), r[:, 7].sum()))
