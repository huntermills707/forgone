"""Any language: the plain-text bridge, reports without code, and the Julia client. Stata and SAS can't be run here, so only what they send is tested."""

import json
import re
import shutil
import subprocess

from test_records import log
from test_workflow import PLAN, PY, SK, Proj, has, refused

KNOWN = json.loads((SK / "scripts" / "languages.json").read_text())


def send(p, fn, /, **k):
    """What the Stata and SAS clients do: a file with name=value lines, and an answer in a file."""
    (p.d / "work" / "args.txt").write_text("".join(f"{a}={b}\n" for a, b in k.items()), encoding="utf-8")
    p.cli("call", fn, "--args", "work/args.txt", "--result", "work/result.txt", ok=False)
    state, _, text = (p.d / "work" / "result.txt").read_text().partition("\n")
    return state, text.strip()


def finish(p, send_):
    """A whole analysis through one way of calling."""
    assert send_(p, "log_swap_test", item="M1", truth="-20", estimate="-20.1", se=".3")[0] == "ok"
    p.cli("lock", "--approved-by", "T")
    out = p.d / "work" / "d.csv"
    assert send_(p, "data", item="D1", outcome="1", why="fit M1, with commas & $signs", out=out, blank_missing="1")[0] == "ok"
    assert "sbp6" in out.read_text().splitlines()[0]
    k = dict(estimate="-6", se=".8", low=".", high="", p=".0001", n="400", spec="sbp6 ~ coach + sbp0, \"as planned\"", scale="mean difference")
    assert send_(p, "log_fit", item="M1", **k) == ("ok", "F1")
    assert send_(p, "log_fit", item="M1", **k) == ("ok", "F1")
    send_(p, "log_fit", item="S1", **{**k, "estimate": "-5.8"})
    (p.d / "work" / "c1.png").write_bytes(b"x")
    k = dict(plot="none", numbers="none", saw="flat line, no pattern anywhere", measured="1.1", figure="work/c1.png")
    assert send_(p, "log_check", item="C1", **k)[0] == "ok"


def test_plain_text_bridge():
    p = Proj("stata")
    finish(p, send)
    r = next(r for r in log(p) if r["id"] == "F1")
    assert r["spec"] == 'sbp6 ~ coach + sbp0, "as planned"' and r["low"] == "-7.568" and r["n"] == "400"
    assert send(p, "quote", item="M1") == ("ok", "-6 (-7.57 to -4.43)")
    assert send(p, "log_fit", item="M1", estimate="-6", se="-1", p=".1") [0] == "error"
    assert "name=value" in send(p, "log_fit", itme="M1")[1]
    assert send(p, "log_fit", question="Q1", estimate="", error="did not converge")[0] == "ok"
    assert send(p, "nonsense")[0] == "error"


def test_simulation_and_cohort_from_files():
    p = Proj("sas")
    (p.d / "work" / "sim.csv").write_text("b,se,lo,hi\n" + "".join(f"{5 + (i % 21 - 10) / 6:.4f},1,{3 + (i % 21 - 10) / 6:.4f},{7 + (i % 21 - 10) / 6:.4f}\n" for i in range(210)) + ".,.,.,.\n")
    assert send(p, "log_simulation", item="M1", truth="5", estimates="@work/sim.csv:b", ses="@work/sim.csv:se")[0] == "ok"
    assert "1 of 211 runs gave no answer" in log(p)[-1]["spec"]
    assert send(p, "log_simulation", item="M1", truth="5", estimates="@work/sim.csv:b", intervals="@work/sim.csv:lo,hi")[0] == "ok"
    assert "no column x" in send(p, "log_simulation", item="M1", truth="5", estimates="@work/sim.csv:x")[1]
    (p.d / "work" / "steps.csv").write_text("step,left\nEveryone,400\n\"E1: adults, 18 or over\",380\n")
    assert send(p, "log_cohort", steps="@work/steps.csv")[0] == "ok"
    assert "| E1: adults, 18 or over | 20 | 380 |" in p.call_plain("cohort_table")
    (p.d / "work" / "steps.csv").write_text("step,left\nEveryone,400\nE1,500\n")
    assert send(p, "log_cohort", steps="@work/steps.csv")[0] == "error"


def test_missing_values_for_other_software():
    p = Proj("stata")
    t = (p.d / "data" / "clinic.csv").read_text().splitlines()
    t[1] = "0,NA," + t[1].split(",", 2)[2]
    (p.d / "data" / "clinic.csv").write_text("\n".join(t) + "\n")
    p.cli("data", "D1", "--out", "work/a.csv", "--blank-missing")
    assert (p.d / "work" / "a.csv").read_text().splitlines()[1].startswith("0,,")


def test_report_without_code():
    """A report that only includes the generated sections, for languages without notebooks."""
    for lang in ("julia", "stata", "sas", "gauss"):
        p = Proj(lang)
        finish(p, send)
        p.write("notebooks/99-report.qmd", (SK / "assets/scripts/project/notebooks/99-report.qmd").read_text().replace("TODO", "Q1.") + "\n![](../work/c1.png)\n")
        for f in p.d.glob("notebooks/01*"):
            f.unlink()
        p.cli("sections")
        assert 'M1: "-6 (-7.57 to -4.43)"' in (p.d / "_variables.yml").read_text()
        (p.d / "_site" / "notebooks").mkdir(parents=True)
        p.write("_site/notebooks/99-report.html", (p.d / "work/sections/disclosures.md").read_text())
        assert p.final() == [], (lang, p.final())
        send(p, "log_fit", question="Q1", estimate="1", se="1", spec="unplanned")
        has(p.final(), "doesn't match the current")


def test_versions_reported_by_the_analysis():
    p = Proj("stata", PLAN.replace("statsmodels 0.15.0 ols()", "stata 17.0 regress"))
    assert send(p, "log_versions", language="stata", versions="stata 18.0, reghdfe 6.12.3")[0] == "ok"
    has(p.cli("check", ok=False).splitlines(), "name stata 17.0, but 18.0 is installed")
    p.swap_plain()
    p.cli("lock", "--approved-by", "T")
    assert "reghdfe 6.12.3" in (p.d / "stata-versions.txt").read_text()
    send(p, "log_versions", language="stata", versions="stata 18.0, reghdfe 6.13.0")
    has(p.cli("check", "--final", ok=False).splitlines(), "reghdfe 6.12.3 to 6.13.0")


def test_direct_reading_is_noticed_in_every_language():
    for lang, f, line in (
        ("julia", "a.jl", 'd = CSV.read("data/clinic.csv", DataFrame)'),
        ("stata", "a.do", 'import delimited using "data/clinic.csv", clear'),
        ("sas", "a.sas", 'proc import datafile="data/clinic.csv" out=d dbms=csv; run;'),
        ("matlab", "a.m", "d = readtable('data/clinic.csv');"),
    ):
        p = Proj(lang)
        p.write(f"src/{f}", line + "\n")
        has(p.cli("check", ok=False).splitlines(), f"src/{f}:1 reads planned data directly")


def test_every_language_is_complete():
    calls = {}
    for name, d in KNOWN.items():
        assert all((SK / "scripts" / f).exists() for f in d["client"]), name
        assert "start" not in d or (SK / "assets" / "scripts" / "start" / d["start"]).exists(), name
        Proj(name)
        for f in d["client"]:
            calls[f] = (SK / "scripts" / f).read_text()
    # every argument the Stata and SAS clients send must exist
    code = "import sys, json, inspect; sys.path[:0]=[sys.argv[1]]; from statplan_lib.cli import CALLS; print(json.dumps({k: list(inspect.signature(f).parameters) for k, f in CALLS.items()}))"
    known = json.loads(subprocess.run([PY, "-c", code, SK / "scripts"], capture_output=True, text=True, check=True).stdout)
    sent = re.findall(r"%sp_write_and_send\((\w+), ([\w ]+)\)", calls["statplan.sas"])
    assert len(sent) >= 7
    for fn, names in sent:
        assert fn in known and set(names.split()) <= set(known[fn]), (fn, names)
    stata = re.search(r"foreach k in (.*?)\{", calls["statplan.do"], re.S)[1].replace("///", " ").split()
    logging = {x for k, v in known.items() if k.startswith("log_") for x in v}
    assert set(stata) <= logging and set(re.findall(r"sp_log (log_\w+)", calls["statplan.do"])) <= set(known)


def test_julia_client():
    if not shutil.which("julia"):
        return
    p = Proj("julia")
    j = lambda code: subprocess.run(["julia", "--startup-file=no", "-e", 'include("tools/statplan.jl"); using .Statplan; ' + code], cwd=p.d, capture_output=True, text=True)
    q = j('''
sp_log_versions()
hidden = sp_load(readlines, "D1")
@assert occursin("sbp6_observed", hidden[1]) && !occursin("sbp6,", hidden[1] * ",")
try; sp_load(readlines, "D1"; outcome = true, why = "x"); error("opened"); catch e; @assert occursin("isn't locked", sprint(showerror, e)) sprint(showerror, e); end
sp_log_swap_test("M1"; truth = -20, estimate = -20.1, se = 0.3)
run(`$(ENV["PY"]) tools/statplan.py lock --approved-by T`)
d = sp_load(readlines, "D1"; outcome = true, why = "fit \\"M1\\"")
@assert length(d) == 401 && isempty(filter(startswith("jl_"), readdir("work")))
@assert sp_log_fit("M1"; estimate = -6.0, se = 0.8, p = 1e-4, n = 400, spec = "y ~ α\\n+ b", scale = "mean difference") == "F1"
try; sp_log_fit("M1"; estimate = NaN, se = 0.8, p = 1e-4); error("logged"); catch e; @assert occursin("finite", sprint(showerror, e)) sprint(showerror, e); end
sp_log_fit(nothing; question = "Q1", error = "did not converge")
write("work/c1.png", "x")
sp_log_check("C1"; plot = "none", numbers = "none", saw = "flat line all along", measured = 1.1, figure = "work/c1.png")
sp_log_cohort([(step = "Everyone", left = 400), (step = "E1: adults", left = 380)])
@assert sp_quote("M1") == "-6 (-7.57 to -4.43)"
sp_validation_status("M1")
open("work/m1.csv", "w") do io; println(io, "y,x"); foreach(i -> println(io, 2i + sin(7i), ",", i), 1:60); end
r = sp_diagnose("ols", "work/m1.csv"; y = "y", x = ["x"], out = "work/c2")
@assert isfile(r.figure) && isfile(r.results)
print("done")
'''.replace("ENV[\"PY\"]", json.dumps(str(PY))))
    assert q.returncode == 0 and q.stdout.endswith("done"), q.stderr + q.stdout
    assert re.search(r"julia \d+\.\d+", (p.d / "julia-versions.txt").read_text())
    assert next(r for r in log(p) if r["id"] == "F1")["spec"] == "y ~ α + b"
