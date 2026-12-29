"""Simulated health records: patients, prescriptions, diagnoses. True effect of drug A against drug B on a first fall within a year: hazard ratio 1.35.
Frailty raises the chance of getting A and of falling, and isn't in the files. Diabetes is coded for about 80% of those who have it."""
import numpy as np, pandas as pd
r = np.random.default_rng(12); n = 15000; ex = lambda v: 1/(1+np.exp(-v)); day = lambda d: (pd.Timestamp("2014-01-01")+pd.to_timedelta(np.asarray(d).round(), "D")).strftime("%Y-%m-%d")
by = r.integers(1925, 1965, n); sex = r.choice(["F", "M"], n, p=[.55, .45]); start = r.uniform(0, 1400, n); end = np.minimum(start+r.exponential(1800, n)+30, 2190); frail = r.normal(size=n); age0 = 2016-by; a = (age0-70)/10
diab = r.random(n) < ex(-1.6+.2*a+.3*frail); osteo = r.random(n) < ex(-1.8+.5*a+.6*(sex == "F")); rxday = start+r.exponential(500, n); A = r.random(n) < ex(-.2+.35*a+.35*frail+.3*diab+.25*osteo); P = []; D = []
for i in range(n):
    if rxday[i] < end[i]:
        d = rxday[i]
        for _ in range(r.integers(1, 6)):
            if d < end[i]: P.append((i+1, d, "A" if A[i] else "B"))
            d += r.integers(28, 60)
        if r.random() < .06: P.append((i+1, min(d+30, end[i]-1), "B" if A[i] else "A"))
    h = .00022*np.exp(.45*a[i]+.45*frail[i]+.35*diab[i]+.3*osteo[i]); t = start[i]
    while True:
        on = rxday[i] <= t < rxday[i]+365; g = r.exponential(1/(h*(1.35 if on and A[i] else 1)))
        if not on and t < rxday[i] < t+g: t = rxday[i]; continue
        t += g
        if t >= end[i]: break
        D.append((i+1, t, r.choice(["W19", "W18"], p=[.7, .3])))
    for c, yes, m in (("E11", diab[i] and r.random() < .8, 2), ("M81", osteo[i] and r.random() < .9, 2), ("I10", r.random() < .45, 3)):
        if yes: D += [(i+1, x, c) for x in r.uniform(start[i], end[i], r.integers(1, m+1))]+([(i+1, start[i]+r.uniform(0, 200), c)] if start[i]+200 < end[i] else [])
    k = .00035*np.exp(.2*a[i]+.35*frail[i]); D += [(i+1, x, "H61") for x in r.uniform(start[i], end[i], r.poisson(k*(end[i]-start[i])))]
pd.DataFrame(dict(person=np.arange(1, n+1), birth_year=by, sex=sex, records_from=day(start), records_to=day(end))).to_csv("data/patients.csv", index=False)
for f, X, c in (("prescriptions", P, "drug"), ("diagnoses", D, "code")): d = pd.DataFrame(X, columns=["person", "date", c]); d["date"] = day(d.date); d.sort_values(["person", "date"]).to_csv(f"data/{f}.csv", index=False)
