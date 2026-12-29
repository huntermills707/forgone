"""Known answers for the statistics: simulated truths, published values, and Python against R. Takes about a minute."""
import itertools, math, pathlib, shutil, subprocess, sys, tempfile, time, warnings
import numpy as np, pandas as pd
SK = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(SK/"scripts")); warnings.filterwarnings("ignore")
import statplan as sp, longitudinal as lg
from statplan_lib import causes
E = lambda x: 1/(1+np.exp(-x))
def simulate(n, K, r, force=None, kind="event", effect=True):
    """Feedback: l raises treatment and outcome, treatment lowers later l. u is hidden, and affects l and the outcome. force(t, l, a_prev) sets treatment and stops leaving."""
    age, u = r.normal(0, 1, n), r.normal(0, 1, n); ap, l, on, Y, R = np.zeros(n), np.zeros(n), np.ones(n, bool), np.zeros(n), []; e = float(effect)
    for t in range(K):
        l = .6*l+.5*u-.8*e*ap+.3*age+r.normal(0, .8, n); a = (r.random(n) < E(-.4+.5*l+ap+.2*age))*1. if force is None else np.broadcast_to(np.asarray(force(t, l, ap), float), n); c = (r.random(n) < E(-3.2+.6*l+.4*a)) & (force is None)
        y = (r.random(n) < E(-2.4+.6*u+.5*l-.7*e*a+.2*age))*1. if kind == "event" else 10+1.5*l-2.1*e*a+u+r.normal(0, 1, n); i = np.flatnonzero(on); R.append(pd.DataFrame(dict(id=i, time=t, age=age[i], l=l[i], a=a[i], cens=c[i]*1, y=np.where(c[i], np.nan, y[i])))); Y = np.where(on, y, Y) if kind == "event" else y; on = on & ~c & ((y == 0) | (kind == "end")); ap = a
    return pd.concat(R, ignore_index=True), Y
def history(d):
    for v in "la":
        for k in (1, 2): d[f"{v}{k}"] = lg.lag(d, "id", "time", v, k)
    d["started"] = lg.ever_before(d, "id", "time", "a"); return d
T, L, Q = "C(time) + l + a1 + age", "l + a + age", "a + l + l1 + l2 + a1 + a2 + age"; on, off = lambda d: 1, lambda d: 0
def three(d, kind="event", A=on, B=off, boot=20, **k):
    b = dict(d=d, id="id", time="time", a="a", y="y", A=A, B=B, cens="cens", kind=kind, **k); return lg.weighting(treat=T, left=L, boot=boot, **b), lg.gcomp(outcome=Q, boot=boot, **b), lg.tmle(treat=T, left=L, outcome=Q, **b)
def near(x, truth, se, what, k=4): assert abs(x-truth) < k*se, f"{what}: {x:.4f}, truth {truth:.4f}, allowed {k*se:.4f}"
def test_treatment_over_time():
    r = np.random.default_rng(1)
    for kind, size in (("event", .004), ("end", .07)):
        truth = simulate(1_000_000, 3, r, lambda *z: 1, kind)[1].mean()-simulate(1_000_000, 3, r, lambda *z: 0, kind)[1].mean(); d = history(simulate(100_000, 3, r, kind=kind)[0])
        for n, x in zip(("weighting", "g-computation", "tmle"), three(d, kind)): near(x["estimate"], truth, max(x["se"], size/2), f"{n}, {kind}")
        k = dict(d=d, id="id", time="time", a="a", y="y", A=on, B=off, cens="cens", kind=kind); w = lg.tmle(treat=T, left=L, outcome="a", **k); near(w["estimate"], truth, max(w["se"], size), "tmle with a wrong outcome model, "+kind); w = lg.tmle(treat="1", left="1", outcome=Q, **k); near(w["estimate"], truth, max(w["se"], size), "tmle with a wrong treatment model, "+kind); g = lg.gcomp(outcome="a", boot=5, **k); assert abs(g["estimate"]-truth) > 5*size, "the test has no confounding to fix"
def test_rules_and_grace_period():
    r = np.random.default_rng(2); rule = lambda t, l, ap: (l > .5)*1.; never = simulate(1_000_000, 3, r, lambda *z: 0)[1].mean(); truth = simulate(1_000_000, 3, r, rule)[1].mean()-never; d = history(simulate(100_000, 3, r)[0]); k = dict(d=d, id="id", time="time", a="a", y="y", cens="cens", B=off); x = lg.weighting(treat=T, left=L, A=lambda d: (d.l > .5)*1, boot=20, **k); near(x["estimate"], truth, max(x["se"], .002), "treat when needed")
    # nobody stops once started: leaving that out of the treatment model must not matter
    s = {}
    def start(t, l, ap): return np.where(ap == 1, 1, (r.random(len(l)) < E(-1+.8*l))*1.)
    def grace(t, l, ap): a = start(t, l, ap); return np.where((t == 1) & (ap == 0), 1, a)
    truth = simulate(1_000_000, 3, r, grace)[1].mean()-never; o, _ = simulate(150_000, 3, r, start); d = history(o); x = lg.weighting(d, "id", "time", "a", "y", "C(time) + l", lg.start_within(2), off, boot=20, decided=lambda d: d.a1 == 0); near(x["estimate"], truth, max(x["se"], .002), "start within 2")
def test_no_effect():
    r = np.random.default_rng(4); d = history(simulate(100_000, 3, r, effect=False)[0])
    for x in three(d): near(x["estimate"], 0, max(x["se"], .002), "no effect")
    w = lg.stabilized(d, "id", "time", "a", T, "C(time) + a1", "cens", L); m = w[d.cens == 0].groupby(d.time).mean(); assert (abs(m-1) < .03).all(), m
def test_bad_data_is_refused():
    d = history(simulate(300, 3, np.random.default_rng(5))[0]); k = dict(id="id", time="time", a="a", y="y", treat="l", A=on, B=off, cens="cens", left="l", boot=3)
    for f, words in ((lambda d: d[d.time != 1], "without gaps"), (lambda d: d.assign(cens=0), "missing on"), (lambda d: d.assign(a=d.a+1), "0 or 1"), (lambda d: d[~((d.time == 2) & (d.id < 150))], "stop before")):
        try: lg.weighting(f(d.copy()), **k)
        except ValueError as e: assert words in str(e), e; continue
        raise AssertionError("accepted: "+words)
def stays(n, r, hr=1.):
    R = []
    for i in range(n):
        g, t, s, c = i % 2, 0., "home", r.uniform(5, 40)
        while s != "dead":
            h = (.10*(hr if g else 1), .03) if s == "home" else (.12, .08); w = r.exponential(1/sum(h))
            if t+w >= c: R.append((i, g, t, c, s, None)); break
            q = ("hospital" if s == "home" else "home") if r.random() < h[0]/sum(h) else "dead"; R.append((i, g, t, t+w, s, q)); t += w; s = q
    return pd.DataFrame(R, columns="id g start stop state next".split())
S = ["home", "hospital", "dead"]
def test_moves_between_states():
    from scipy.linalg import expm
    G = np.array([[-.13, .10, .03], [.12, -.20, .08], [0, 0, 0]]); u = np.linspace(0, 20, 2001); P = np.array([expm(G*x)[0] for x in u]); d = stays(20_000, np.random.default_rng(6)); q = lg.state_probabilities(d, "id", "start", "stop", "state", "next", S)
    for j, s in enumerate(S): near(lg.time_in_state(q, s, 20), np.trapezoid(P[:, j], u) if hasattr(np, "trapezoid") else np.trapz(P[:, j], u), .06, "days "+s); near(q[s][q.time <= 20].iloc[-1], P[-1, j], .005, "chance of "+s)
def test_python_and_r_agree():
    if not shutil.which("Rscript"): return
    t = pathlib.Path(tempfile.mkdtemp()); o = []; r = np.random.default_rng(7)
    for kind in ("event", "end"): d = history(simulate(1500, 3, r, kind=kind)[0]).sample(frac=1, random_state=1); d.to_csv(t/f"{kind}.csv", index=False); o += [x["estimate"] for x in three(d, kind, boot=60)]+[three(d, kind, boot=60)[2]["se"]]; w = lg.weighting(d, "id", "time", "a", "y", T, lg.start_within(2), off, "cens", L, kind, boot=60); o.append(w["estimate"])
    d = stays(200, r, 1.6); d.to_csv(t/"stays.csv", index=False); o.append(lg.compare_states(d, "id", "start", "stop", "state", "next", S, "g", 1, 0, "hospital", 20, boot=20)["estimate"])
    (t/"t.R").write_text(f'''source("{SK}/scripts/longitudinal.R"); o <- NULL; T <- "factor(time) + l + a1 + age"; L <- "l + a + age"; Q <- "{Q}"; on <- function(d) 1; off <- function(d) 0
for (k in c("event", "end")) {{ d <- read.csv(paste0(k, ".csv")); w <- lg_weighting(d, "id", "time", "a", "y", T, on, off, "cens", L, k, boot = 60); g <- lg_gcomp(d, "id", "time", "a", "y", Q, on, off, "cens", k, boot = 60); m <- lg_tmle(d, "id", "time", "a", "y", T, Q, on, off, "cens", L, k); s <- lg_weighting(d, "id", "time", "a", "y", T, lg_start_within(2), off, "cens", L, k, boot = 60); o <- c(o, w$estimate, g$estimate, m$estimate, m$se, s$estimate) }}
d <- read.csv("stays.csv", na.strings = "", check.names = FALSE); o <- c(o, lg_compare_states(d, "id", "start", "stop", "state", "next", c("home", "hospital", "dead"), "g", 1, 0, "hospital", 20, boot = 20)$estimate); writeLines(format(o, digits = 15), "o.txt")''')
    q = subprocess.run(["Rscript", "t.R"], cwd=t, capture_output=True, text=True); assert not q.returncode, q.stderr[-500:]; R = np.loadtxt(t/"o.txt"); assert np.allclose(o, R, rtol=1e-6, atol=1e-7), np.c_[o, R]
def separated(E_, x, y, Z):
    """Reference answer by listing every path, for small graphs."""
    down = lambda n: {n}.union(*(down(b) for a, b in E_ if a == n)); N = {n for e in E_ for n in e}; nb = {n: {b for a, b in E_ if a == n} | {a for a, b in E_ if b == n} for n in N | {x, y}}
    def go(path):
        n = path[-1]
        if n == y: return all((lambda col: bool(down(v) & Z) if col else v not in Z)((p, v) in E_ and (q, v) in E_) for p, v, q in zip(path, path[1:], path[2:]))
        return any(go(path+[m]) for m in nb[n] if m not in path)
    return not go([x])
def test_what_to_adjust_for():
    r = np.random.default_rng(8); n = 0
    for _ in range(150):
        k = int(r.integers(4, 7)); N = [f"v{i}" for i in range(k)]; A = {(N[i], N[j]) for i in range(k) for j in range(i+1, k) if r.random() < .45}; x, y = (N[i] for i in sorted(r.choice(k, 2, replace=False)))
        for m in range(k-1):
            for Z in itertools.combinations([v for v in N if v not in (x, y) and v not in causes._down(A, x)], m): n += 1; assert causes._blocked(A, x, y, set(Z)) == separated({e for e in A if e[0] != x}, x, y, set(Z))
    assert n > 300
def test_several_decisions():
    t = "l0 -> a0\nl0 -> l1\na0 -> l1\nu* -> l0, l1, y\nl0, l1, a0, a1 -> y\nl1 -> a1\na0 -> a1"; X = ["a0", "a1"]; r, fb = causes._sequence(t, X, "y", {"a0": {"l0"}, "a1": {"l0", "l1"}}); assert fb == ["l1"] and all(x["closes"] for x in r); assert [set(x["enough"])-{"a0"} for x in r] == [{"l0"}, {"l0", "l1"}]
    r, _ = causes._sequence(t, X, "y", {"a0": {"l0"}, "a1": set()}); assert r[0]["closes"] and not r[1]["closes"]; r, _ = causes._sequence(t, X, "y", {"a0": {"l0", "l1"}, "a1": {"l0", "l1"}}); assert r[0]["wrong"] == ["l1"]
    r, _ = causes._sequence(t+"\nw* -> a1, y", X, "y"); assert r[1]["enough"] is None and r[1]["hidden"]; _, fb = causes._sequence("l0 -> a0, a1, y\na0, a1 -> y", X, "y"); assert not fb
def test_hidden_bias():
    e = sp.evalue(3.9, 1.8, 8.7, "risk ratio"); assert round(e["estimate"], 2) == 7.26 and round(e["interval"], 1) == 3.0       # VanderWeele and Ding, 2017
    r = np.random.default_rng(9); n = 2_000_000; x = r.random(n) < .5; u = r.random(n) < np.where(x, .4, .2); y = r.random(n) < .05*np.where(x, 1.3, 1)*np.where(u, 2.5, 1); q = y[x].mean()/y[~x].mean(); near(sp.hidden_confounder(q, q, q, .4, .2, 2.5)[0]["corrected"], 1.3, .01, "corrected for a hidden cause")

if __name__ == "__main__":
    bad = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            t = time.time()
            try: f(); print(f"ok    {k} ({time.time()-t:.0f}s)")
            except Exception as e: bad += 1; print(f"FAIL  {k}: {type(e).__name__} {str(e)[:700]}")
    sys.exit(bad > 0)
