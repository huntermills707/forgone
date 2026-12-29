"""Every rule in the README of this folder, on a small throwaway project."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import numpy as np, pandas as pd
SK = pathlib.Path(__file__).resolve().parent.parent; PY = sys.executable
PLAN = """# Analysis plan: Coaching and blood pressure

- track: inference
- outcome: sbp6
- alpha: 0.05
- language: LANG
- mode: review
- prior_knowledge: nothing

## Questions

### Q1: Does coaching lower blood pressure?
- role: confirmatory
- family: primary
- estimand: adults in the clinic, coached against not, mean difference in pressure at six months
- why: 3 points or more would matter
- threshold: -3

## Data

### D1: Clinic file
- file: data/clinic.csv
- planned: 400 rows, one per person
- fallback: complete cases

## Missing data

### I1: Nothing expected
- applies_to: all
- assumption: none missing
- method: none needed
- why: complete records

## Models

### M1: Linear model
- question: Q1
- class: linear
- formula: sbp6 ~ coach + sbp0
- why: strong baseline predictor
- settings: statsmodels 0.15.0 ols(), model-based standard errors, coached minus not
- validation: argued: a standard linear model with four hundred independent people
- rejected: a t-test ignores the baseline
- argued: independent people; normal residuals matter little at this size; linear shape checked

## Checks

### C1: Equal spread
- model: M1
- assumption: equal spread, functional form, influence
- plot: residuals-fitted
- numbers: change in spread across fitted values
- if_fails: use B1

## Fallbacks

### B1: Robust errors
- model: M1
- change: the same line with errors that allow uneven spread
- why: uneven spread makes the usual errors wrong
- uncertainty: HC3
- validation: same as M1: identical code and estimate, only the standard error formula differs

## Sensitivity

### S1: No baseline
- question: Q1
- model: M1
- change: leave out the baseline pressure
- formula: sbp6 ~ coach
- why: shows how much the adjustment matters
- validation: same as M1: identical function with one covariate fewer
"""
class Refused(Exception): pass
class Proj:
    def __init__(s, lang="python", plan=PLAN):
        s.d = pathlib.Path(tempfile.mkdtemp())/"p"; s.lang = lang; subprocess.run([PY, SK/"scripts"/"statplan.py", "init", s.d, "--language", lang], check=True, capture_output=True); r = np.random.default_rng(1); n = 400; c = r.integers(0, 2, n); b = r.normal(150, 12, n)
        pd.DataFrame(dict(id=range(n), coach=c, sbp0=b.round(1), sbp6=(.6*b+55-6*c+r.normal(0, 8, n)).round(1))).to_csv(s.d/"data"/"clinic.csv", index=False); s.write("plan.md", plan.replace("LANG", lang)); s.write("src/a.py", "K = 1\n")
        for f in (s.d/"notebooks").glob("*.qmd"): f.unlink()
    def write(s, f, t): (s.d/f).write_text(t, encoding="utf-8")
    def edit(s, f, a, b): t = (s.d/f).read_text(encoding="utf-8"); assert a in t, a; s.write(f, t.replace(a, b, 1))
    def cli(s, *a, ok=True):
        q = subprocess.run([PY, "tools/statplan.py", *a], cwd=s.d, capture_output=True, text=True)
        if ok and q.returncode: raise Refused(q.stderr+q.stdout)
        return q.stdout+q.stderr
    def call(s, name, **k):
        if s.lang == "r":
            v = lambda x: "NULL" if x is None else str(x).upper() if isinstance(x, bool) else json.dumps(x) if isinstance(x, str) else "c("+",".join(map(v, x))+")" if isinstance(x, (list, tuple)) else repr(x)
            q = subprocess.run(["Rscript", "-e", f"source('tools/statplan.R'); x <- sp_{name}({', '.join(f'{a}={v(b)}' for a, b in k.items())}); if (!is.null(x)) cat(x, sep='\\n')"], cwd=s.d, capture_output=True, text=True)
        else: q = subprocess.run([PY, "-c", f"import sys, json; sys.path[:0]=['tools']; import statplan as sp; x = sp.{name}(**json.load(sys.stdin)); print(x if x is not None else '')"], cwd=s.d, capture_output=True, text=True, input=json.dumps(k))
        if q.returncode: raise Refused(q.stderr)
        return q.stdout.strip()
    def swap(s, item="M1"): s.call("log_swap_test", item=item, truth=-20., estimate=-20.1, se=.3)
    def call_plain(s, name, *values): return s.cli("call", name, *values).strip()
    def swap_plain(s): s.call_plain("log_swap_test", "item=M1", "truth=-20", "estimate=-20.1", "se=.3")
    def lock(s): s.swap(); return s.cli("lock", "--approved-by", "Test")
    def fit(s, item="M1", est=-6., se=.8, **k): return s.call("log_fit", item=item, estimate=est, se=se, p=.0001, n=400, spec="fit", scale="mean difference", **k)
    def check(s, v="none", **k):
        (s.d/"work"/"c1.png").write_bytes(b"x"); return s.call("log_check", item="C1", plot=v, numbers=v, saw="spread widens to the right", measured="ratio 2.1, noise 1.3", figure="work/c1.png", **({"action": "robust errors"} if v != "none" else {}), **k)
    def render(s, words="Q1. Coaching lowered pressure."):
        """Stand-in for Quarto: a report page with the generated sections."""
        s.write("notebooks/99-report.qmd", f"# Report\n\n{words}\n\n![](../work/c1.png)\n\n"+"".join(f"```{{python}}\nprint(sp.{f}())\n```\n" for f in ("results_table", "checks_table", "amendments_table", "disclosures"))); (s.d/"_site"/"notebooks").mkdir(parents=True, exist_ok=True); s.write("_site/notebooks/99-report.html", subprocess.run([PY, "-c", "import sys; sys.path[:0]=['tools']; import statplan as sp; print(sp.disclosures())"], cwd=s.d, capture_output=True, text=True).stdout)
    def final(s): return [l for l in s.cli("check", "--final", ok=False).splitlines() if l.startswith("PROBLEM")]
    def done(s): s.lock(); s.fit(); s.check(); s.fit("S1", -5.8, 1.1); s.render(); assert s.final() == [], s.final(); return s
def refused(f, words):
    try: f()
    except Refused as e: assert words in str(e), str(e)[-400:]; return
    raise AssertionError(f"not refused: {words}")
def has(L, words): assert any(words in l for l in L), (words, L)

def run_basics(lang):
    p = Proj(lang); assert "sbp6_observed" in (p.d/p.cli("data", "D1").strip().split("\n")[-1]).read_text().splitlines()[0]
    refused(lambda: p.cli("data", "D1", "--outcome", "--why", "x"), "lock"); refused(lambda: p.cli("lock", "--approved-by", "T"), "isn't validated"); refused(lambda: p.fit(), "isn't locked"); p.lock(); assert (p.d/("r-versions.txt" if lang == "r" else "requirements.lock.txt")).exists()
    p.fit(); assert p.fit() == "F1" or lang == "r"; assert len(pd.read_csv(p.d/"models.csv").query("kind=='fit'")) == 1; assert "as planned" in p.call("results_table") if lang == "python" else True
    p.check(); p.fit("S1", -5.8, 1.1); p.render(); assert p.final() == [], p.final(); assert p.call("quote", item="M1").startswith("-6 (")
def test_basics_python(): run_basics("python")
def test_basics_r():
    if shutil.which("Rscript"): run_basics("r")
def test_final_check_catches_what_went_stale():
    p = Proj().done(); p.edit("src/a.py", "K = 1", "K = 2"); has(p.final(), "the code in src/ changed after")
    p = Proj().done(); p.edit("data/clinic.csv", "\n1,", "\n1001,"); has(p.final(), "clinic.csv) changed after")
    p = Proj().done(); p.edit("plan.md", "- change: leave out the baseline pressure", "- change: leave out the baseline, first visit only"); p.cli("amend", "--type", "error", "--title", "t", "--why", "w", "--impact", "i", "--approved-by", "T"); L = p.final(); has(L, "S1's result (F2) comes from an earlier version"); has(L, "report doesn't match the current")
    p = Proj().done(); p.edit("src/a.py", "K = 1", "K = 2"); p.fit(); p.fit("S1", -5.8, 1.1); p.check(); p.swap(); p.render(); assert p.final() == [], p.final()      # rendering again clears it
def test_typed_numbers():
    q = lambda t: Proj().done().render(t)
    for t, bad in (("Q1. The difference was -9.1 (-10.2 to -8.0).", True), ("Q1. The difference was -6.0 (95% CI -7.6 to -4.4).", False), ("Q1. The effect was a 6.0 (4.4 to 7.6) point drop.", False), ("Q1. Fine. Median age was 62 (55 to 71).", False), ("Q1. The difference was `{python} sp.quote('M1')`.", False)):
        p = Proj().done(); p.render(t); L = p.final(); assert bool(L) == bad, (t, L)
def test_sensitivity_and_fallback_need_validation():
    p = Proj(plan=PLAN.replace("- validation: same as M1: identical function with one covariate fewer\n", "")); has(p.cli("check", ok=False).splitlines(), "S1 needs `validation`")
    p = Proj(plan=PLAN.replace("same as M1: identical function with one covariate fewer", "argued: a simpler standard linear model here")); p.swap(); has(p.cli("check", ok=False).splitlines(), "S1 isn't validated: argued, but no swap test"); p.swap("S1"); assert "S1 isn't" not in p.cli("check", ok=False)
    p = Proj(plan=PLAN.replace("- formula: sbp6 ~ coach\n", "- formula: sbp6 ~ coach\n- class: count\n- settings: statsmodels 0.15.0 glm, coached vs not\n")); p.swap(); has(p.cli("check", ok=False).splitlines(), "S1 is a different class")
    p = Proj(plan=PLAN.replace("- if_fails: use B1", "- if_fails: think")); has(p.cli("check", ok=False).splitlines(), "nothing says when to use it")
def test_fallback():
    p = Proj(); p.lock(); p.fit(); refused(lambda: p.fit("B1", -6., 1.0), "hasn't been logged as failing"); p.check("serious"); p.fit("B1", -6., 1.0); p.check("none", on="B1"); p.fit("S1", -5.8, 1.1); t = p.call("results_table"); assert "planned fallback after C1" in t and "superseded" in t; assert p.call("quote", item="M1") == "-6 (-7.96 to -4.04)"; p.render(); assert p.final() == [], p.final(); assert "comes from its planned fallback B1" in p.call("disclosures")
def test_repair_and_exploratory():
    am = lambda p: p.cli("amend", "--type", "assumption", "--title", "t", "--why", "w", "--impact", "i", "--approved-by", "T"); ed = lambda p: (p.edit("plan.md", "sbp6 ~ coach + sbp0", "sbp6 ~ coach + spline(sbp0)"), p.edit("plan.md", "four hundred independent people", "four hundred independent people and a spline"))
    p = Proj(); p.lock(); p.fit(); ed(p); assert "Status: exploratory" in am(p)
    p = Proj(); p.lock(); p.fit(); p.check("serious"); ed(p); assert "repaired" in am(p); refused(lambda: p.fit(est=-5.), "isn't validated"); p.swap(); p.fit(est=-5.); assert "repaired after C1" in p.call("results_table"); assert "real uncertainty is larger" in p.call("disclosures")
    p = Proj(); p.lock(); p.fit(); refused(lambda: p.fit("M1", est=-6., question="Q9") if False else p.call("log_fit", item="S9", estimate=1., se=1.), "not a model"); p.call("log_fit", item=None, question="Q1", estimate=1., se=1., p=.3, n=10, spec="x", scale="x"); assert "exploratory" in p.call("results_table")
def test_simulation_rules():
    r = np.random.default_rng(3); n = 300; sim = lambda b, se, truth, s=1., **k: (p.call("log_simulation", item="M1", truth=truth, estimates=[float(x) for x in b+r.normal(0, s, n)], ses=[se]*n, **k), pd.read_csv(p.d/"models.csv").iloc[-1])[1]
    p = Proj(); q = sim(5, 1., 5); assert q.verdict == "pass" and "usual interval width" in q.spec; q = sim(5, .5, 5); assert q.verdict == "fail"; q = sim(6, 1., 5); assert q.verdict == "fail"; q = sim(5, 2.2, 5); assert q.verdict == "pass" and "wider than they need" in q.spec
    q = sim(0, 1., 0); assert q.kind == "no effect" and q.verdict == "pass"; q = sim(0, .6, 0); assert q.verdict == "fail"; q = sim(5, 1., 5, failed=40); assert q.verdict == "fail" and "40 of 340" in q.spec
    p = Proj(plan=PLAN.replace("- class: linear", "- class: other").replace("- validation: argued: a standard linear model with four hundred independent people", "- validation: simulation")); sim(5, 1., 5); has(p.cli("check", ok=False).splitlines(), "also needs a run with no effect"); sim(0, 1., 0); assert "M1 isn't validated" not in p.cli("check", ok=False)
def test_records_cannot_drift():
    p = Proj(); p.lock(); p.fit(); p.edit("models.csv", "-6.0", "-9.0"); has(p.cli("check", ok=False).splitlines(), "edited by hand"); p = Proj(); p.lock(); p.edit("plan.md", "threshold: -3", "threshold: -1"); refused(lambda: p.fit(), "amend")
    p = Proj(); p.write("src/a.py", "import pandas as pd\npd.read_csv('data/clinic.csv')\n"); has(p.cli("check", ok=False).splitlines(), "reads planned data directly")
def test_steps_and_guides():
    for l in ("python", "r", "julia"):
        p = Proj(l)
        for f in (p.d/"tools"/"steps").glob("*.qmd"): p.cli("add", f.stem)
    text = "\n".join(f.read_text(encoding="utf-8") for f in [SK/"SKILL.md", *(SK/"references").rglob("*.md")]); have = {f.name for f in SK.rglob("*.md")}; assert not {m for m in re.findall(r"`(?:[\w-]+/)*([a-z-]+\.md)`", text) if m not in have}
    lib = json.loads((SK/"scripts"/"models.json").read_text())
    for c, d in lib.items():
        assert all((SK/"references"/"plots"/f"{g}.md").exists() for g in d["plots"]), c; assert c == "other" or (SK/"references"/"models"/f"{c}.md").exists(), c
        assert c == "other" or all((SK/"references"/"code"/l/f"{c}.{x}").exists() for l, x in (("python", "py"), ("r", "R"))), c

if __name__ == "__main__":
    bad = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            t = time.time()
            try: f(); print(f"ok    {k} ({time.time()-t:.0f}s)")
            except Exception as e: bad += 1; import traceback; print(f"FAIL  {k}: {type(e).__name__} {str(e)[:700]} (line {traceback.extract_tb(e.__traceback__)[1].lineno})")
    sys.exit(bad > 0)
