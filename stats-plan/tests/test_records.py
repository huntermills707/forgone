"""Regression tests: what the log must notice, what stays fixed once the outcome is open, and upgrading old projects."""

import csv
import json
import pathlib
import shutil
import subprocess
import tempfile

from test_workflow import PLAN, PY, SK, Proj, has, refused

FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "format1"
ADJ = PLAN.replace("- formula: sbp6 ~ coach + sbp0\n", "- formula: sbp6 ~ coach + sbp0\n- adjusts_for: sbp0\n")


def log(p):
    with open(p.d / "models.csv", newline="") as f:
        return list(csv.DictReader(f))


def state(p):
    return json.loads((p.d / ".statplan" / "state.json").read_text())


def locked(plan=PLAN):
    p = Proj(plan=plan)
    p.lock()
    return p


def opened(plan=PLAN):
    """Locked, and the outcome opened, but nothing logged yet."""
    p = locked(plan)
    p.cli("data", "D1", "--outcome", "--why", "fit M1")
    return p


def amend(p, kind="data"):
    said = ("--title", "t", "--why", "w", "--impact", "i", "--approved-by", "T")
    return p.cli("amend", "--type", kind, *said)


def fit(p, item="M1", /, **k):
    given = dict(item=item, estimate=-6.0, se=0.8, p=0.0001, n=400, spec="fit", scale="mean difference")
    return p.call("log_fit", **{x: v for x, v in {**given, **k}.items() if v != "leave out"})


# ---------- outcomes stay hidden ----------
def seen_both_ways(p, item):
    """The columns and rows that load() and the plain-text bridge show, before the lock."""
    code = f"import sys; sys.path[:0] = ['tools']; import statplan as sp; print(sp.load('{item}').to_csv(index=False))"
    q = subprocess.run([PY, "-c", code], cwd=p.d, capture_output=True, text=True)
    assert q.returncode == 0, q.stderr
    written = (p.d / p.cli("data", item).strip().splitlines()[-1]).read_text()
    return [list(csv.DictReader(t.strip().splitlines())) for t in (q.stdout, written)]


def with_file(name, content, extra=""):
    item = f"### D2: codes\n- file: data/{name}\n- planned: all\n- fallback: none\n{extra}\n"
    p = Proj(plan=PLAN.replace("### D1", item + "### D1", 1))
    p.write(f"data/{name}", content)
    return p


def test_hidden_rows_stay_hidden_when_codes_are_numbers():
    codes = "id,code\n1,19\n2,018\n3,7\n4,\n"  # the empty cell makes pandas read 19 as 19.0
    p = with_file("dx.csv", codes, "- hides: code = 19, 018\n")
    for rows in seen_both_ways(p, "D2"):
        assert [r["id"] for r in rows] == ["3", "4"], rows


def test_hidden_rows_stay_hidden_when_codes_are_text():
    p = with_file("dx.csv", "id,code\n1,W19\n2,W19.0\n3,I10\n", "- hides: code = W19\n")
    for rows in seen_both_ways(p, "D2"):
        assert [r["id"] for r in rows] == ["2", "3"], rows


def test_outcome_stays_hidden_in_txt_files():
    for sep in ("\t", ","):
        p = with_file("a.txt", f"id{sep}sbp6\n1{sep}140\n2{sep}150\n")
        for rows in seen_both_ways(p, "D2"):
            assert set(rows[0]) == {"id", "sbp6_observed"}, rows


def test_hiding_by_a_missing_column_is_refused():
    p = with_file("dx.csv", "id,code\n1,19\n", "- hides: nocode = 19\n")
    refused(lambda: p.cli("data", "D2"), "isn't in the file")


def outcome_plan(line):
    return Proj(plan=PLAN.replace("- outcome: sbp6", line))


def test_misspelled_outcome_is_refused():
    for name, says in (("SBP_6", "has a column 'sbp6'"), ("spb6", "isn't a column in any data file")):
        p = outcome_plan(f"- outcome: {name}")
        refused(lambda: p.cli("data", "D1"), says)
        refused(lambda: p.call("load", item="D1"), says)
        has(p.cli("check", ok=False).splitlines(), says)
        p.swap()
        refused(lambda: p.cli("lock", "--approved-by", "T"), says)


def test_outcome_must_be_named_before_loading():
    refused(lambda: outcome_plan("- outcome:").cli("data", "D1"), "List the outcome column")
    refused(lambda: outcome_plan("- outcome: TODO_column_name").cli("data", "D1"), "isn't a column")


def test_outcome_that_code_builds_can_be_declared():
    p = outcome_plan("- outcome: controlled, sbp6\n- outcome_built: controlled")
    for rows in seen_both_ways(p, "D1"):
        assert "sbp6" not in rows[0] and "sbp6_observed" in rows[0]
    p.lock()


def test_outcome_made_of_hidden_rows_needs_no_column():
    p = with_file("dx.csv", "id,code\n1,W19\n2,I10\n", "- hides: code = W19\n")
    p.edit("plan.md", "- outcome: sbp6", "- outcome: fall, sbp6")
    for rows in seen_both_ways(p, "D2"):
        assert [r["id"] for r in rows] == ["2"]


def test_outcome_in_a_file_that_has_not_arrived():
    p = with_file("later.csv", "id,died\n1,1\n")
    p.edit("plan.md", "- outcome: sbp6", "- outcome: sbp6, died")
    (p.d / "data" / "later.csv").unlink()
    p.lock()
    p.write("data/later.csv", "id,Died\n1,1\n")
    refused(lambda: p.cli("data", "D2"), "has a column 'Died'")


# ---------- the log notices every change in a result ----------
def test_changed_interval_is_a_new_result():
    p = locked()
    fit(p, low=-7.6, high=-4.4)
    p.edit("src/a.py", "K = 1", "K = 2")
    assert fit(p, low=-9.0, high=-3.0) == "F2"
    assert [(r["low"], r["high"]) for r in log(p)[1:]] == [("-7.6", "-4.4"), ("-9.0", "-3.0")]
    assert p.call("quote", item="M1") == "-6 (-9 to -3)"
    has(p.cli("check", ok=False).splitlines(), "M1 gave 2 different results")
    assert fit(p, low=-9.0, high=-3.0) == "F2" and len(log(p)) == 3


def test_changed_reading_of_a_check_is_a_new_entry():
    p = locked()
    p.fit()
    p.check("mild")
    p.check("mild")
    assert sum(r["kind"] == "check" for r in log(p)) == 1
    k = dict(item="C1", plot="mild", numbers="mild", saw="spread widens to the right", measured="ratio 2.1, noise 1.3")
    p.call("log_check", **k, figure="work/c1.png", action="kept the model, and reported both")
    assert sum(r["kind"] == "check" for r in log(p)) == 2


def test_a_replaced_reading_is_not_called_stale():
    p = Proj().done()
    k = dict(item="C1", plot="none", numbers="none", saw="even cloud, no pattern", figure="work/c1.png")
    p.edit("src/a.py", "K = 1", "K = 2")
    p.fit()
    fit(p, "S1", estimate=-5.8, se=1.1)
    p.swap()
    p.call("log_check", **k, measured="ratio 1.0, noise 1.3")
    p.render()
    assert p.final() == [], p.final()


def test_result_that_comes_back_is_current_again():
    p = locked()
    fit(p)
    fit(p, estimate=-5.0)
    assert p.call("quote", item="M1").startswith("-5 (")
    assert fit(p) == "F1"
    assert p.call("quote", item="M1").startswith("-6 (")


def test_impossible_numbers_are_refused():
    p = locked()
    for k, words in (
        (dict(estimate=float("nan")), "not a finite number"),
        (dict(estimate=float("inf")), "not a finite number"),
        (dict(estimate="abc"), "must be a number"),
        (dict(estimate=None), "estimate is missing"),
        (dict(se=-0.8), "above 0"),
        (dict(se=0), "above 0"),
        (dict(p=1.7), "between 0 and 1"),
        (dict(p=-0.1), "between 0 and 1"),
        (dict(n=0), "whole number"),
        (dict(n=10.5), "whole number"),
        (dict(low=-4.0, high=-7.0), "runs backwards"),
        (dict(low=-7.0), "Give both"),
        (dict(low=0.4, high=0.6), "outside its interval"),
    ):
        refused(lambda: fit(p, **k), words)
    assert not [r for r in log(p) if r["kind"] == "fit"]
    fit(p, low=-5.9, high=-4.0, note="percentile interval of a skewed bootstrap")


def test_confirmatory_result_must_be_complete():
    p = locked()
    refused(lambda: fit(p, se="leave out"), "needs an interval")
    refused(lambda: fit(p, p="leave out"), "planned test, so it needs p=")
    fit(p, "S1", p="leave out")  # a sensitivity analysis makes no test


def test_estimation_without_a_test():
    plan = PLAN.replace("- family: primary\n", "- family: primary\n- inference: estimation\n")
    p = locked(plan)
    refused(lambda: fit(p), "Leave out p")
    fit(p, p="leave out")
    p.check()
    fit(p, "S1", estimate=-5.8, p="leave out")
    p.render()
    assert p.final() == [], p.final()
    said = p.call("disclosures")
    assert "without a test: Q1" in said and "primary, 1 planned" not in said
    has(Proj(plan=plan.replace("inference: estimation", "inference: maybe")).cli("check", ok=False).splitlines(), "`inference` must be")


def test_failed_fit_is_recorded_and_answers_nothing():
    p = locked()
    refused(lambda: p.call("log_fit", item="M1", estimate=-6.0, error="did not converge"), "Leave them out")
    p.call("log_fit", item="M1", estimate=None, error="did not converge")
    refused(lambda: p.call("quote", item="M1"), "no logged result")
    assert "gave no answer" in p.call("results_table") and "did not converge" in p.call("disclosures")
    fit(p)
    assert p.call("quote", item="M1").startswith("-6 (")
    p.check()
    fit(p, "S1", estimate=-5.8)
    p.render()
    assert p.final() == [], p.final()


def test_final_check_reads_older_incomplete_entries():
    """Entries logged before the rules existed: written straight to the log, with matching private state."""
    p = Proj().done()
    code = """
import sys, json; sys.path[:0] = ['tools']
from statplan_lib import log, store
P = store.Project()
for r in P.log:
    if r['id'] == 'F1': r.update(low='', high='', p='')
    P.state['log'][r['id']] = log._full(r)
store.write(P.root/'models.csv', store.COLS, P.log); P.save_state()
"""
    subprocess.run([PY, "-c", code], cwd=p.d, check=True)
    has(p.final(), "F1) is confirmatory, but has no interval")
    has(p.final(), "F1) is a planned test, but has no p-value")


# ---------- what counts is what was logged most recently, also when it was seen before ----------
def valid(p):
    return "M1 is validated" in p.call("validation_status", item="M1")


def test_restored_swap_test_decides():
    p = Proj()
    swap = lambda e: p.call("log_swap_test", item="M1", truth=-20.0, estimate=e, se=0.3)
    assert (swap(20.0), swap(-20.1), valid(p)) == ("W1", "W2", True)
    assert swap(20.0) == "W1" and not valid(p)
    refused(lambda: p.cli("lock", "--approved-by", "T"), "isn't validated")
    assert swap(-20.1) == "W2" and valid(p)


def test_restored_simulation_decides():
    plan = PLAN.replace("- validation: argued: a standard linear model with four hundred independent people", "- validation: simulation")
    p = Proj(plan=plan)
    sim = lambda truth, off: p.call(
        "log_simulation", item="M1", truth=truth, ses=[1.0] * 210, estimates=[truth + off + (i % 21 - 10) / 6 for i in range(210)]
    )
    good, bad = sim(5, 0), sim(5, 4)
    assert not valid(p)
    assert sim(5, 0) == good and valid(p)
    assert sim(5, 4) == bad and not valid(p)
    sim(5, 0)
    good, bad = sim(0, 0), sim(0, 4)
    assert not valid(p)
    assert sim(0, 0) == good and valid(p)
    assert sim(0, 4) == bad and not valid(p)


def test_restored_check_decides_about_the_fallback():
    p = locked()
    p.fit()
    p.check("none"), p.check("serious")
    assert p.check("none") == "K1"
    refused(lambda: p.fit("B1", -6.5, 1.0), "read again and passed")
    assert p.check("serious") == "K2"
    p.fit("B1", -6.5, 1.0)
    assert p.call("quote", item="M1").startswith("-6.5 (")
    p.check("none")  # the reason for the fallback is gone, so the planned model answers again
    assert p.call("quote", item="M1").startswith("-6 (") and p.call("quote", item="B1").startswith("-6.5 (")
    assert "found a problem: C1 (serious)" in p.call("disclosures")  # history stays


def test_restored_check_decides_about_a_repair():
    for readings, status in (
        (("none", "serious", "none"), "Status: exploratory"),
        (("serious", "none", "serious"), "Status: repaired"),
    ):
        p = locked()
        p.fit()
        for v in readings:
            p.check(v)
        p.edit("plan.md", "sbp6 ~ coach + sbp0", "sbp6 ~ coach + spline(sbp0)")
        p.edit("plan.md", "four hundred independent people", "four hundred independent people and a spline")
        assert status in amend(p, "assumption"), readings


def test_disclosures_show_the_fit_that_counts():
    p = locked()
    p.fit()
    p.check("serious")
    p.edit("plan.md", "sbp6 ~ coach + sbp0", "sbp6 ~ coach + spline(sbp0)")
    p.edit("plan.md", "four hundred independent people", "four hundred independent people and a spline")
    amend(p, "assumption")
    p.swap()
    for e in (-5.0, -4.0, -5.0):
        fit(p, estimate=e)
    said = p.call("disclosures")
    assert "Before: -6 (" in said and "After: -5 (" in said, said
    p = locked()
    for e in (-6.0, -4.0, -6.0):
        fit(p, estimate=e)
    p.check("serious")
    p.fit("B1", -6.5, 1.0)
    assert "Before: -6 (" in p.call("disclosures")


def test_checks_table_marks_the_reading_that_counts():
    p = locked()
    p.fit()
    for v in ("serious", "none", "serious"):
        p.check(v)
    rows_ = p.call("checks_table").splitlines()[2:]
    assert [("earlier" in r, "serious: " in r) for r in rows_] == [(False, True), (True, False)], rows_


def test_going_back_to_an_earlier_method_goes_back_to_its_test():
    p = locked()
    first = p.d.joinpath("plan.md").read_text()
    p.edit("plan.md", "sbp6 ~ coach + sbp0", "sbp6 ~ coach + spline(sbp0)")
    p.edit("plan.md", "four hundred independent people", "four hundred independent people and a spline")
    amend(p)
    assert not valid(p)
    p.call("log_swap_test", item="M1", truth=-20.0, estimate=20.0, se=0.3)
    p.write("plan.md", first)
    amend(p)
    assert valid(p)


# ---------- method and provenance fingerprints ----------
def test_adjustment_set_is_part_of_the_method():
    p = locked(ADJ)
    before = p.call("method_id", item="M1")
    p.edit("plan.md", "adjusts_for: sbp0", "adjusts_for: sbp0, age")
    refused(lambda: amend(p), "still argues for the old one")
    p.edit("plan.md", "four hundred independent people", "four hundred independent people, and age")
    assert "M1's method changed" in amend(p)
    assert p.call("method_id", item="M1") != before
    refused(lambda: fit(p), "isn't validated")
    now = p.call("method_id", item="M1")
    p.edit("plan.md", "adjusts_for: sbp0, age", "adjusts_for: age,  sbp0")
    amend(p)
    assert p.call("method_id", item="M1") == now  # the order of a set means nothing


def test_notebook_code_is_part_of_a_result_but_prose_is_not():
    p = Proj()
    p.write("notebooks/02-models.qmd", "# Models\n\nSome words.\n\n```{python}\nk = 1\nsp.load('D1')\n```\n")
    (p.d / "_site/notebooks").mkdir(parents=True)
    (p.d / "_site/notebooks/02-models.html").write_text("x")
    p.done()
    p.edit("notebooks/02-models.qmd", "Some words.", "Better words.")
    (p.d / "_site/notebooks/02-models.html").write_text("x")
    assert p.final() == [], p.final()
    p.edit("notebooks/02-models.qmd", "k = 1", "k = 2")
    (p.d / "_site/notebooks/02-models.html").write_text("x")
    L = p.final()
    has(L, "the code in notebooks/ changed after")
    has(L, "report doesn't match the current")


def test_fake_data_tests_belong_to_their_notebooks():
    def edited(change):
        p = Proj()
        nb = "# Tests\n\nWords.\n\n```{python}\nk = 1\nsp.log_swap_test('M1')\n```\n"
        p.write("notebooks/02-simulation.qmd", nb)
        page = p.d / "_site/notebooks/02-simulation.html"
        page.parent.mkdir(parents=True)
        page.write_text("x")
        p.done()
        change(p)
        page.write_text("x")
        p.fit()  # what a render would log again, apart from the swap test
        p.fit("S1", -5.8, 1.1)
        p.check()
        p.render()
        return p

    f = "notebooks/02-simulation.qmd"
    assert edited(lambda p: p.edit(f, "Words.", "Better words.")).final() == []
    p = edited(lambda p: p.edit(f, "k = 1", "k = 2"))
    has(p.final(), f"{f} changed after W1 was logged")
    p.swap()
    p.render()
    assert p.final() == [], p.final()
    has(edited(lambda p: p.edit(f, "sp.log_swap", "# sp.log_swap")).final(), f"{f} changed after W1 was logged")

    def another(p):
        p.write("notebooks/03-more.qmd", "```{python}\nsp.log_simulation('S1')\n```\n")
        (p.d / "_site/notebooks/03-more.html").write_text("x")

    assert edited(another).final() == []


def test_tools_and_page_settings_are_part_of_the_record():
    p = Proj().done()
    p.edit("tools/diagnose.py", "import argparse", "import argparse  # changed")
    has(p.final(), "the files in tools/ changed after")
    p = Proj().done()
    p.edit("_quarto.yml", "toc: true", "toc: false")
    has(p.final(), "report doesn't match the current")


def test_any_language_in_src_counts():
    p = Proj()
    p.write("src/model.m", "k = 1\n")
    p.done()
    p.edit("src/model.m", "k = 1", "k = 2")
    has(p.final(), "the code in src/ changed after")


# ---------- fixed once the outcome is open ----------
def test_before_the_outcome_changes_are_free():
    p = locked()
    p.edit("plan.md", "- estimand: adults", "- estimand: older adults")
    assert "Status: still confirmatory." in amend(p)
    fit(p)
    assert log(p)[-1]["role"] == "confirmatory"


def test_changes_after_the_outcome_is_open_are_exploratory():
    for a, b in (
        ("- estimand: adults", "- estimand: older adults"),
        ("- threshold: -3", "- threshold: -1"),
        ("- family: primary", "- family: other"),
        ("- method: none needed", "- method: complete cases"),
        ("## Missing data", "## Eligibility\n\n### E1: Adults\n- rule: age 18 or more\n- why: the question\n\n## Missing data"),
        ("## Missing data", "## Definitions\n\n### V1: Pressure\n- means: pressure\n- built_from: last reading\n- wrong_when: rarely\n\n## Missing data"),
    ):
        p = opened()
        p.edit("plan.md", a, b)
        p.edit("plan.md", "four hundred independent people", "four hundred independent people still")
        assert "Status: exploratory: the outcome had already been opened" in amend(p), b
        p.swap()
        fit(p)
        assert log(p)[-1]["role"] == "exploratory", b


def test_tests_cannot_be_added_after_the_outcome_is_open():
    p = opened()
    m2 = PLAN[PLAN.index("### M1") : PLAN.index("## Checks")].replace("### M1", "### M2")
    p.edit("plan.md", "## Checks", m2 + "## Checks")
    assert "exploratory" in amend(p)
    assert state(p)["tests"] == {"M1": "primary"}
    p.swap("M2")
    fit(p, "M2")
    assert log(p)[-1]["role"] == "exploratory"
    fit(p)
    assert log(p)[-1]["role"] == "confirmatory"  # what wasn't touched keeps its status


def test_explaining_better_costs_nothing():
    p = opened()
    p.edit("plan.md", "- why: strong baseline predictor", "- why: the baseline predicts the outcome strongly")
    assert "no change in status" in amend(p)
    fit(p)
    assert log(p)[-1]["role"] == "confirmatory"


def test_data_error_after_opening_stays_confirmatory_and_is_disclosed():
    p = opened()
    p.edit("plan.md", "file: data/clinic.csv", "file: data/clinic2.csv")
    shutil.copy(p.d / "data/clinic.csv", p.d / "data/clinic2.csv")
    assert "corrected, after the outcome was opened" in amend(p, "error")
    fit(p)
    assert log(p)[-1]["role"] == "confirmatory"
    assert "described as errors" in p.call("disclosures")


def test_an_error_fix_cannot_change_the_question():
    for a, b in (("- estimand: adults", "- estimand: older adults"), ("- family: primary", "- family: other"), ("- alpha: 0.05", "- alpha: 0.10")):
        p = opened()
        p.edit("plan.md", a, b)
        assert "exploratory" in amend(p, "error"), b


def test_repair_before_any_fit_is_logged():
    """A failed check, then a repair, with the outcome open and no result yet. It can't be treated worse than after a result."""
    p = opened()
    p.check("serious")
    p.edit("plan.md", "sbp6 ~ coach + sbp0", "sbp6 ~ coach + spline(sbp0)")
    p.edit("plan.md", "four hundred independent people", "four hundred independent people and a spline")
    assert "repaired: M1 after check C1" in amend(p, "assumption")
    p.swap()
    fit(p)
    assert log(p)[-1]["role"] == "confirmatory" and "repaired after C1" in p.call("results_table")
    assert "after the outcome was opened" in p.call("disclosures")


def test_a_check_cannot_pick_its_fallback_afterwards():
    plan = PLAN.replace("## Sensitivity", "### B2: Other errors\n- model: M1\n- change: other errors\n- why: w\n- uncertainty: HC1\n- validation: same as M1: identical code and estimate again\n\n### C2: Shape\n- model: M1\n- assumption: shape\n- plot: residuals-fitted\n- numbers: size\n- if_fails: use B2\n\n## Sensitivity")
    p = opened(plan)
    p.edit("plan.md", "- if_fails: use B1", "- if_fails: use B1 or B2")
    assert "exploratory" in amend(p)
    assert state(p)["exploratory"] == ["B2"]


# ---------- upgrading ----------
def old_project():
    d = pathlib.Path(tempfile.mkdtemp()) / "old"
    shutil.copytree(FIXTURE, d)
    (d / "tools").mkdir()
    (d / "tools" / "statplan.py").write_text("# the old single file\n")
    p = Proj.__new__(Proj)
    p.d, p.lang = d, "python"
    return p


def upgrade(p):
    q = subprocess.run([PY, SK / "scripts" / "statplan.py", "upgrade", p.d], capture_output=True, text=True)
    assert q.returncode == 0, q.stderr
    return q.stdout


def test_upgrade_changes_no_verdict_and_repeats_nothing():
    p = old_project()
    before = log(p)
    said = upgrade(p)
    after = log(p)
    same = [c for c in before[0] if c not in ("method", "key")]
    assert [[r[c] for c in same] for r in before] == [[r[c] for c in same] for r in after]
    assert all(a["key"] != b["key"] for a, b in zip(before, after))
    assert "can't be confirmed" not in said, said
    assert p.final() == [], p.final()  # nothing stale, nothing to validate again, and the old page is still recognized
    assert "isn't recorded which notebooks and tools" in p.cli("check", "--final", ok=False)
    n = len(after)
    p.fit(est=-5.9)
    p.swap()
    assert len(log(p)) == n  # the same results again add nothing
    kept = next((p.d / ".statplan").glob("backup-*"))
    assert (kept / "models.csv").read_bytes() == (FIXTURE / "models.csv").read_bytes()
    assert "old single file" in (kept / "tools" / "statplan.py").read_text()


def test_upgrade_keeps_saved_simulations_and_runs_twice():
    p = old_project()
    upgrade(p)
    assert [f.name for f in (p.d / "work").glob("sim_*")] == [f"sim_M1_{p.call('method_id', item='M1')}.csv"]
    before = (p.d / "models.csv").read_bytes()
    assert "already up to date" in upgrade(p)
    assert (p.d / "models.csv").read_bytes() == before and p.final() == []


def test_upgrade_keeps_what_was_wrong_wrong():
    p = old_project()
    p.edit("src/a.py", "K = 1", "K = 2")
    upgrade(p)
    has(p.final(), "the code in src/ changed after")
    p = old_project()
    p.edit("models.csv", "-5.9", "-9.9")
    assert "edited by hand" in upgrade(p)
    has(p.cli("check", ok=False).splitlines(), "edited by hand")


def test_upgrade_trusts_no_method_it_cannot_confirm():
    p = old_project()
    f = p.d / ".statplan" / "plan-v2.md"
    f.write_text(f.read_text().replace("spline(sbp0)", "cubic(sbp0)"))
    p.write("plan.md", f.read_text())
    assert "can't be confirmed" in upgrade(p)
    has(p.cli("check", ok=False).splitlines(), "M1 isn't validated")


def test_old_projects_are_refused_until_upgraded():
    p = old_project()
    shutil.rmtree(p.d / "tools")
    shutil.copytree(SK / "scripts", p.d / "tools")
    refused(lambda: p.cli("status"), "upgrade PROJECT_FOLDER")
