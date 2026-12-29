"""The command line, and the bridge for every other language."""

import argparse
import contextlib
import io
import json
import os
import pathlib
import re
import shutil
import sys

from . import amend, bias, log, qa, report, study
from .access import _outcome_shape, write_data
from .causes import _at, _causes, _sequence_notes, causes_figure
from .checks import _library, bad_fields, problems
from .estimates import pool
from .methods import resolve, validation
from .software import freeze, language, languages, log_versions
from .plain import plain_arguments
from .migrate import _backup, migrate
from .store import FORMAT, TOOLS, ACOLS, COLS, PlanError, Project, TYPES, _amendments, _names, parse, write


def cmd_freeze(a):
    for f, n in freeze(Project()):
        print(f"Wrote {f}, with {n} versions.")


def _writable(d):
    for f in [d, *d.rglob("*")]:
        f.chmod(f.stat().st_mode | 0o200)


def _install(d, lang):
    """Copy the tools and step templates a project needs into it. Files of the same name are replaced, others are left alone."""
    known, assets, tools = language(lang)[1], TOOLS.parent / "assets", d / "tools"
    tools.mkdir(exist_ok=True)
    shutil.rmtree(tools / "statplan_lib", ignore_errors=True)
    shutil.copytree(
        TOOLS / "statplan_lib", tools / "statplan_lib", ignore=shutil.ignore_patterns("__pycache__")
    )
    for f in ("statplan.py", "diagnose.py", "models.json", "languages.json", *known["client"]):
        shutil.copy(TOOLS / f, tools / f)
    shutil.copytree(assets / known["templates"] / "steps", tools / "steps", dirs_exist_ok=True)
    _writable(tools)
    return known


def _need_skill():
    if not (TOOLS.parent / "assets" / "project").is_dir():
        raise PlanError(
            "Run this from the skill's own copy of statplan.py. The copy inside a project has no templates."
        )


def cmd_init(a):
    d, assets = pathlib.Path(a.dir), TOOLS.parent / "assets"
    _need_skill()
    if (d / "plan.md").exists():
        raise PlanError(f"{d}/plan.md already exists, so nothing was changed.")
    lang, known = language(a.language)
    shutil.copytree(assets / "project", d, dirs_exist_ok=True)
    shutil.copytree(assets / known["templates"] / "project", d, dirs_exist_ok=True)
    for f in ("data", "src", "work", ".statplan"):
        (d / f).mkdir(exist_ok=True)
    _writable(d)
    _install(d, lang)
    if known["templates"] == "scripts":
        _empty_sections(d)
    if known.get("start"):
        start = assets / "scripts" / "start" / known["start"]
        shutil.copy(start, d / "src" / f"analysis{start.suffix}")
        _writable(d / "src")
    plan = (d / "plan.md").read_text(encoding="utf-8")
    (d / "plan.md").write_text(plan.replace("- language: python", f"- language: {lang}"), encoding="utf-8")
    state = dict(
        format=FORMAT, version=0, exploratory=[], amended=[], tests={}, corrected={}, log={}, latest={}
    )
    (d / ".statplan" / "state.json").write_text(json.dumps({**state, "split": None, "signed": {}}, indent=1))
    write(d / "models.csv", COLS, [])
    write(d / ".statplan" / "access.csv", ACOLS, [])
    if a.openspec:
        o = d / "openspec"
        shutil.copytree(assets / "openspec", o / "schemas" / "analysis-spec", dirs_exist_ok=True)
        if not (o / "config.yaml").exists():
            (o / "config.yaml").write_text("schema: analysis-spec\n")
    print(
        f"Created {d}. Next: put data files in {d}/data, write {d}/plan.md, then run `python tools/statplan.py check`."
    )
    if "NOT run" in known["status"] or not known["client"]:
        print(f"Note on {lang}: {known['status']}. See references/languages.md.")


def cmd_upgrade(a):
    """Replace a project's tools with these, and bring its logs to the current format."""
    _need_skill()
    d = pathlib.Path(a.dir).resolve()
    if not (d / "plan.md").exists() or not (d / ".statplan").is_dir():
        raise PlanError(f"{d} isn't a project: it needs plan.md and .statplan/.")
    os.chdir(d)
    P = Project(any_format=True)
    if P.state.get("format", 1) > FORMAT:
        raise PlanError("This project was made with newer tools than these.")
    kept = _backup(P)
    for lang in P.languages() or ["python"]:
        _install(d, lang)
    for line in migrate():
        print(line)
    print(f"The tools are up to date. The old logs and tools are in {kept.relative_to(d)}.")


def cmd_add(a):
    P = Project()
    src = TOOLS / "steps"
    have = sorted(f.stem for f in src.glob("*.qmd"))
    if a.step not in have:
        raise PlanError(f"Unknown step '{a.step}'. Choose from: {', '.join(have)}.")
    nb = P.root / "notebooks"
    num = [
        int(m[1]) for f in nb.glob("*.qmd") if (m := re.match(r"(\d+)-", f.name)) and "report" not in f.name
    ]
    n = max(num, default=0) + 1
    if list(nb.glob(f"*-{a.step}.qmd")):
        raise PlanError(f"There is already a {a.step} notebook.")
    f = nb / f"{n:02d}-{a.step}.qmd"
    shutil.copy(src / f"{a.step}.qmd", f)
    f.chmod(f.stat().st_mode | 0o200)
    print(f"Added {f.relative_to(P.root)}.")


# What `call` can run. Plain values in, plain values out, so any language can use it.
CALLS = {
    "data": write_data,
    "outcome_shape": _outcome_shape,
    "log_fit": log.log_fit,
    "log_check": log.log_check,
    "log_simulation": log.log_simulation,
    "log_swap_test": log.log_swap_test,
    "log_cohort": study.log_cohort,
    "log_versions": log_versions,
    "validation_status": log.validation_status,
    "method_id": log.method_id,
    "results_table": report.results_table,
    "checks_table": report.checks_table,
    "amendments_table": report.amendments_table,
    "disclosures": report.disclosures,
    "quote": report.quote,
    "cohort_table": study.cohort_table,
    "cohort_figure": study.cohort_figure,
    "causes_figure": causes_figure,
    "evalue": bias.evalue,
    "hidden_confounder": bias.hidden_confounder,
    "misrecorded_outcome": bias.misrecorded_outcome,
    "pool": pool,
}


def cmd_call(a):
    """Bridge for other languages. Arguments: JSON on standard input, `name=value` words, or a file with one name=value per line."""
    result = pathlib.Path(a.result) if a.result else None
    try:
        out = _call(a)
    except (PlanError, TypeError, ValueError, KeyError) as e:
        text = str(e) if isinstance(e, PlanError) else f"{a.name}: {e}"
        if result:
            result.write_text("error\n" + text + "\n", encoding="utf-8")
        raise PlanError(text)
    if result:
        result.write_text("ok\n" + out + ("\n" if out else ""), encoding="utf-8")
    elif out:
        print(out)


def _call(a):
    if a.name not in CALLS:
        raise PlanError(f"Unknown function '{a.name}'. Available: {', '.join(CALLS)}.")
    if a.args or a.values:
        lines = pathlib.Path(a.args).read_text(encoding="utf-8-sig").splitlines() if a.args else []
        args = plain_arguments(CALLS[a.name], [*lines, *a.values])
    else:
        t = sys.stdin.read().strip()
        args = (json.loads(t) if t else {}) or {}
    if not isinstance(args, dict):
        raise PlanError("Arguments must be a JSON object.")
    said = io.StringIO()
    with contextlib.redirect_stdout(said):  # some functions print, some return
        out = CALLS[a.name](**args)
    text = "" if out is None else json.dumps(out) if isinstance(out, (dict, list)) else str(out)
    return (said.getvalue() + text).strip("\n")


SECTIONS = ("results_table", "checks_table", "amendments_table", "disclosures", "cohort_table")
MINE = "# Written by statplan.py sections. Use as {{< var fit.M1 >}} in the text. Don't edit"


def _empty_sections(root):
    """Quarto looks for included files before it runs anything, so they have to exist from the start."""
    folder = root / "work" / "sections"
    folder.mkdir(parents=True, exist_ok=True)
    for s in SECTIONS:
        (folder / f"{s}.md").write_text("The plan isn't locked yet.\n", encoding="utf-8")


def cmd_sections(a):
    """Write the report's generated sections to work/sections/, for reports that can't call a function."""
    P = Project()
    folder, names = P.root / "work" / "sections", P.root / "_variables.yml"
    folder.mkdir(parents=True, exist_ok=True)
    if P.version:
        for s in SECTIONS:
            (folder / f"{s}.md").write_text(CALLS[s]() + "\n", encoding="utf-8")
    else:
        _empty_sections(P.root)
    if names.exists() and not names.read_text(encoding="utf-8").startswith(MINE):
        print(
            "_variables.yml has other content, so it was left alone. Copy numbers with `statplan.py call quote item=M1`."
        )
        return
    fits = {
        r["item"] for r in P.log if r["kind"] == "fit" and r["verdict"] != "failed" and r["item"] in P.items
    }
    lines = [f"  {k}: {json.dumps(report.quote(k))}" for k in sorted(fits)]
    names.write_text("\n".join([MINE, "fit:" if lines else "fit: {}", *lines]) + "\n", encoding="utf-8")
    print(
        f"Wrote {len(SECTIONS)} sections to work/sections/, and the results of {len(lines)} item(s) to _variables.yml."
    )


def cmd_data(a):
    print(write_data(a.item, a.outcome, a.why, a.explore, a.out, a.blank_missing))


def cmd_causes(a):
    """Read the arrows in the plan: what to adjust for, and what not to."""
    P = Project()
    items = parse(P.text)[1]
    Q = [(k, d) for k, d in items.items() if k[0] == "Q" and d.get("exposure")]
    if not Q:
        raise PlanError(
            "Give the question an `exposure` and an `outcome_variable`, using the names in the arrows."
        )
    for q, d in Q:
        X = _names(d["exposure"])
        if len(X) > 1:
            print(
                f"{q}: {', '.join(X)} -> {d.get('outcome_variable')}\n  "
                + "\n  ".join(_sequence_notes(P.text, X, d.get("outcome_variable", ""))[0])
            )
            for m, md in items.items():
                if m[0] in "MSB" and resolve(items, m).get("question") == q and md.get("adjusts_for"):
                    print(
                        f"  {m}: "
                        + (
                            " ".join(
                                _sequence_notes(P.text, X, d["outcome_variable"], _at(md["adjusts_for"], X))[
                                    1
                                ]
                            )
                            or "closes every non-causal path at each decision"
                        )
                    )
            continue
        c = _causes(P.text, d["exposure"], d.get("outcome_variable", ""))
        print(
            f"{q}: {d['exposure']} -> {d.get('outcome_variable')}\n  enough to adjust for: {' | '.join(' + '.join(g) or 'nothing' for g in c['enough']) or 'no recorded set'}"
            + (
                f"\n  the best the data allow: {' | '.join(' + '.join(g) or 'nothing' for g in c['best'])}"
                if c["best"]
                else ""
            )
            + f"\n  don't adjust for (after the exposure): {', '.join(c['after_exposure']) or 'none'}"
            + (f"\n  not in the data: {', '.join(c['unrecorded'])}" if c["unrecorded"] else "")
        )
        [print("  NOTE: " + n) for n in c["notes"]]
        for m, md in items.items():
            if m[0] in "MSB" and resolve(items, m).get("question") == q and md.get("adjusts_for"):
                z = [x.strip() for x in md["adjusts_for"].split(",") if x.strip() and x.strip() != "nothing"]
                e = _causes(P.text, d["exposure"], d["outcome_variable"], z)
                print(
                    f"  {m} adjusts for {', '.join(z) or 'nothing'}: "
                    + (
                        "closes every non-causal path"
                        if e["closes"]
                        else "; ".join(n for n in e["notes"] if n not in c["notes"])
                    )
                )


def cmd_models(a):
    lib = _library()
    if a.name and a.name not in lib:
        raise PlanError(f"No class '{a.name}'. Classes: {', '.join(lib)}.")
    for k, v in lib.items():
        if a.name in (None, k):
            print(
                f"{k}: {v['use']}"
                + (
                    f"\n  deal with: {', '.join(v['assumptions']) or 'state your own'}\n  settings must say: package and version, what the estimate compares{''.join(', ' + x for x in v.get('settings', {}))}\n  plots to read: {', '.join(v.get('plots', []))}"
                    if a.name
                    else ""
                )
            )


def cmd_status(a):
    P = Project()
    s = P.seen()
    F = [r for r in P.log if r["kind"] == "fit"]
    print(
        f"Plan: {'version %d' % P.version if P.version else 'not locked'}{' (EDITED SINCE, needs an amendment)' if P.drifted() else ''}\nSeen so far: {s}\nAmendments: {len(_amendments(P))}\nFits on real data: {len(F)}"
    )
    for q in (k for k in P.items if k[0] == "Q"):
        print(
            f"  {q}: "
            + (
                ", ".join(
                    f"{sum(r['question'] == q and r['role'] == x for r in F)} {x}"
                    for x in ("confirmatory", "sensitivity", "exploratory")
                )
            )
        )
    if P.state["exploratory"]:
        print("Now exploratory because of amendments: " + ", ".join(P.state["exploratory"]))


def cmd_check(a):
    b, w = problems(Project(), a.final)
    for x in b:
        print("PROBLEM  " + x)
    for x in w:
        print("warning  " + x)
    print(f"{len(b)} problem(s), {len(w)} warning(s).")
    return 1 if b else 0


def cmd_validate(a):
    P = Project()
    items = parse(P.text)[1]
    b, w = problems(P)
    print("1. Is the plan complete?")
    b1 = [x for x in b if "isn't validated" not in x]
    print("\n".join("   PROBLEM  " + x for x in b1) or "   yes")
    print("\n".join("   warning  " + x for x in w)) if w else None
    print("2. Does each method work, as currently planned?")
    no = 0
    for k in (k for k in items if k[0] in "MSB" and not bad_fields(items[k])):
        ok, t = validation(P, items, k)
        no += not ok
        print(f"   {'yes' if ok else 'NO '}  {k}: {t}")
    print("3. Is it the right analysis? No script can tell. Go through references/validation.md, part 3.")
    return 1 if b1 or no else 0


COMMANDS = dict(
    init=cmd_init,
    upgrade=cmd_upgrade,
    sections=cmd_sections,
    qa=qa.cmd_qa,
    causes=cmd_causes,
    add=cmd_add,
    validate=cmd_validate,
    lock=amend.cmd_lock,
    data=cmd_data,
    call=cmd_call,
    models=cmd_models,
    status=cmd_status,
    check=cmd_check,
    amend=amend.cmd_amend,
    explain=amend.cmd_explain,
    freeze=cmd_freeze,
)


def main(description=None):
    p = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("init")
    x.add_argument("dir")
    x.add_argument("--openspec", action="store_true")
    x.add_argument("--language", default="python", help=f"{', '.join(languages())}, or any other")
    s.add_parser("upgrade").add_argument("dir")
    s.add_parser("sections")
    s.add_parser("add").add_argument("step")
    s.add_parser("qa").add_argument("file")
    s.add_parser("causes")
    s.add_parser("freeze")
    s.add_parser("models").add_argument("name", nargs="?")
    s.add_parser("status")
    s.add_parser("check").add_argument("--final", action="store_true")
    s.add_parser("validate")
    x = s.add_parser("lock")
    x.add_argument("--approved-by")
    x.add_argument("--self-review")
    x = s.add_parser("amend")
    x.add_argument("--type", required=True, choices=TYPES)
    [x.add_argument("--" + k, required=True) for k in ("title", "why", "impact")]
    x.add_argument("--approved-by")
    x.add_argument("--self-review")
    x = s.add_parser("call")
    x.add_argument("name")
    x.add_argument("values", nargs="*", metavar="name=value")
    x.add_argument("--args", help="a file with one name=value per line, so nothing needs quoting")
    x.add_argument("--result", help="also write `ok` or `error` and the answer to this file")
    x = s.add_parser("data")
    x.add_argument("item")
    x.add_argument("--outcome", action="store_true")
    x.add_argument("--explore", action="store_true")
    x.add_argument("--why", default="")
    x.add_argument("--out")
    x.add_argument("--blank-missing", action="store_true")
    x = s.add_parser("explain")
    x.add_argument("id")
    x.add_argument("reason")
    a = p.parse_args()
    try:
        sys.exit(COMMANDS[a.cmd](a) or 0)
    except PlanError as e:
        sys.exit("Error: " + str(e))
