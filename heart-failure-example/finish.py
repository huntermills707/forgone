"""Checks for the sensitivity models, C6 follow-up ratios, one unplanned refit, and the validated column."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
import subprocess, numpy as np, pandas as pd
from functools import partial
from multiprocessing import Pool
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import model as M
import check as K   # reruns the checks and reuses their functions

d = M.prepare("data/heart_failure.csv"); C = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
sets = {"S1-complete": (d.dropna(subset=["ef"]).reset_index(drop=True), 0), "S1-minus10": (d, -1.0), "S1-plus10": (d, 1.0)}
for name, dies in [("S3-lostB-die", (0, 1)), ("S3-lostA-die", (1, 0)), ("S3-all-die", (1, 1)), ("S3-all-live", (0, 0))]:
    f = d.copy()
    for g in (0, 1):
        k = d.lost & (d.b == g)
        if dies[g]: f.loc[k, "e"] = 1.0
        else: f.loc[k, "t"] = d.to_end[k]
    sets[name] = f, 0
out = []; fig, ax = plt.subplots(len(sets), 8, figsize=(22, 20))
for row, (name, (f, sh)) in enumerate(sets.items()):
    x = M.impute(f, np.random.default_rng(1), sh); T, r = K.schoen(x, False); rs = K.mart(x) if len(x) == 350 else None
    if rs is None:
        n = len(x); K_obs = K.obs; X = x[M.COV].values; b = M.cox(X, x.t.values, x.e.values, x.b.values)[0]; lp = X @ b; rs = np.zeros(n)
        for g in (0, 1):
            k = (x.b == g).values; et, H = M.basehaz(lp[k], x.t.values[k], x.e.values[k]); rs[k] = np.r_[0, H][np.searchsorted(et, x.t.values[k], side="right")] * np.exp(lp[k])
        rs = x.e.values - rs
    for i, c in enumerate(M.COV):
        y = r[:, i] * (1 if c in ("male", "kidney") else x[c].std()); m = K.panel(ax[row, i], T, y, "", y.mean())
        ax[row, i].set_title(f"{name}: {c}", fontsize=9); out.append((name, "PH " + c, np.ptp(m[:, 1]), np.ptp(m[:, 1]) / y.std()))
    for i, c in enumerate(("age", "ef", "year")):
        k = f.ef.notna().values if c == "ef" else np.ones(len(x), bool); m = K.panel(ax[row, 5 + i], x[c].values[k], rs[k], "", 0)
        ax[row, 5 + i].set_title(f"{name}: form, {c}", fontsize=9); out.append((name, "form " + c, np.nan, np.ptp(m[:, 1]) / rs[k].std()))
fig.tight_layout(); fig.savefig("figures/s_checks.png", dpi=55)
o = pd.DataFrame(out, columns=["item", "check", "change_in_beta", "range_sd"]); o.to_csv("check_numbers_s.csv", index=False)
print(o.pivot(index="check", columns="item", values="range_sd").round(2)); print(o.pivot(index="check", columns="item", values="change_in_beta").dropna().round(2))

r = pd.read_csv("results.csv"); n = pd.read_csv("check_numbers.csv").set_index("number").value; new = []
base = dict(commit=C, validated="", p=np.nan, n=350)
for w in ("before", "after"):
    s = f"HR {w} 12 months"; new.append({**base, "item": "M2", "quantity": f"hr_{w}_12m", "planned": "yes", "estimate": n[s], "low": n[s + " low"], "high": n[s + " high"], "scale": "ratio", "note": "C6 follow-up, Rubin interval"})
f = partial(M.m1, spline=("age",)); e = M.estimate(d, f, 40, np.random.default_rng(20230630))
with Pool() as p:
    b, bad = M.boot(d, f, 1000, 20230630, pool=p)
    for name in ("S3-lostA-die", "S3-all-live"):   # C1 failed there: planned fallback B2
        z = sets[name][0]; e2 = M.estimate(z, M.s2, 40, np.random.default_rng(20230630)); b2, bad2 = M.boot(z, M.s2, 1000, 20230630, pool=p); q2 = b2.rmst_diff.quantile([.025, .975])
        new.append({**base, "item": name + "-B2", "quantity": "rmst_diff", "planned": "yes", "estimate": e2.rmst_diff, "low": q2.iloc[0], "high": q2.iloc[1], "scale": "months", "note": f"fallback B2, {bad2} of 1000 samples failed"})
q = b.rmst_diff.quantile([.025, .975])
new.append({**base, "item": "X1-age-spline", "quantity": "rmst_diff", "planned": "no", "estimate": e.rmst_diff, "low": q.iloc[0], "high": q.iloc[1], "scale": "months", "note": f"exploratory, {bad} of 1000 samples failed"})
r = r[~r["item"].eq("X1-age-spline") & ~r["item"].str.endswith("-B2") & ~r.quantity.str.contains("_12m")]; r = pd.concat([r, pd.DataFrame(new)])
r["validated"] = "yes"; r.loc[r["item"].isin(["S3-lostA-die", "S3-all-live"]), "validated"] = "no: C1 serious for kidney disease, see -B2"
r.loc[r["item"] == "M2", "validated"] = "no: C6 serious, an average only"; r.loc[r.quantity.str.contains("_12m"), "validated"] = "not checked within periods"
r.loc[r["item"] == "X1-age-spline", "validated"] = "not checked"; r.loc[r["item"].isin(["D1", "S4"]), "validated"] = "n/a"
r.to_csv("results.csv", index=False); print(r.tail(3).to_string())
