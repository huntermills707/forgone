"""Locking the plan, and changing it afterwards."""

import difflib
import re

from .checks import problems
from .methods import failing, method_of
from .software import freeze
from .store import COLS, LATE, PlanError, Project, TYPES, _amendments, now, parse, write


def signoff(P, a, mode):
    """Who stands behind this version of the plan."""
    if mode == "autonomous":
        t = (a.self_review or "").strip()
        if len(t.split()) < 8:
            raise PlanError(
                "In autonomous mode, give --self-review: what you tried to break in this plan, and what you changed because of it. See references/autonomous.md."
            )
        return "agent, no human approval. Self-review: " + " ".join(t.split())
    if not (a.approved_by or "").strip():
        raise PlanError(
            'This plan needs a person\'s approval. Show them the plan, and once they agree use --approved-by "their name".'
        )
    return "approved by " + a.approved_by.strip()


def cmd_lock(a):
    P = Project()
    if P.version:
        raise PlanError(
            f"The plan is already at version {P.version}. Edit plan.md and run `statplan.py amend`."
        )
    b, w = problems(P)
    if b:
        raise PlanError("Fix these before locking:\n  " + "\n  ".join(b))
    who = signoff(P, a, P.head["mode"].lower())
    (P.dir / "plan-v1.md").write_text(P.text, encoding="utf-8")
    s = P.seen()
    P.set_tests(P.items)
    P.state.update(version=1, locked=now(), seen_at_lock=s, signed={"1": who})
    P.save_state()
    for x in w:
        print("warning  " + x)
    print(f"Wrote {', '.join(f for f, _ in freeze(Project()))}, the software versions in use.")
    print(f"Plan locked as version 1. Seen before locking: {s}.")


REPAIR_FIELDS = {
    "title",
    "class",
    "formula",
    "prepare",
    "postprocess",
    "uncertainty",
    "settings",
    "validation",
    "why",
    "rejected",
    "argued",
}


# Fields that explain. Changing them can't change a result, so they never cost a question its status.
PROSE = {
    *("title", "why", "rejected", "argued", "validation", "assumed", "no_sensitivity", "several_models"),
    *("planned", "fallback", "wrong_when", "assumption", "from"),
}
QUESTION = {"title"}  # a question's title is the question
HEADER = {"outcome", "alpha", "track", "explore_share", "split_by"}


def substance(old, new):
    """What differs between two versions of the plan and could change a result: {item: fields}, and header fields."""
    items = {}
    for k in sorted({*old[1], *new[1]}):
        a, b = old[1].get(k, {}), new[1].get(k, {})
        if a == b or k[0] == "H":
            continue
        diff = {f for f in {*a, *b} if a.get(f) != b.get(f)}
        diff -= PROSE - (QUESTION if k[0] == "Q" else set())
        if diff:
            items[k] = diff
    head = {f for f in HEADER if old[0].get(f) != new[0].get(f)}
    columns = lambda h: {c.strip() for c in h.get("outcome", "").split(",") if c.strip()}
    if columns(old[0]) <= columns(new[0]):
        head.discard("outcome")  # hiding one more column changes no result
    return items, head


def _affected(old, new, items, head):
    """The questions, models, fallbacks and sensitivity analyses that these changes reach."""
    out = {k for k in items if k[0] in "QMSB"}
    if head or any(
        k[0] in "DEPIV" for k in items
    ):  # data, exclusions, definitions and preparation reach every model
        out |= {k for k in new if k[0] in "MSB"}
    for k in items:
        if k[0] == "C":  # a check that now points to another fallback has chosen it afterwards
            named = lambda I: set(re.findall(r"\bB\d+\b", I.get(k, {}).get("if_fails", "")))
            out |= {b for b in named(new) - named(old) if b in new}
    return out


def _not_an_error(old, new, items, head):
    """Why an amendment called an error fix is more than that. An error is wrong whatever the result would have been."""
    if head:
        return f"the plan's {', '.join(sorted(head))} changed"
    for k, f in items.items():
        if k[0] == "Q":
            return f"{k} itself changed ({', '.join(sorted(f))})"
        if k[0] in "MSB" and (k not in old or k not in new):
            return f"{k} was {'added' if k not in old else 'removed'}"
        if k[0] == "M" and f & {"question", "class"}:
            return f"{k} now has a different {' and '.join(sorted(f & {'question', 'class'}))}"
        if k[0] == "C" and "if_fails" in f:
            return f"{k} now leads to something else when it fails"
    return ""


def _repair(P, old, new, ch, hd):
    """Which models this amendment repairs after a failed check, or why it doesn't count as a repair."""
    if hd:
        return {}, "the plan's header changed too"
    bad = [k for k in ch if k[0] not in "MCSB" or k[0] == "M" and (k not in old or k not in new)]
    if bad:
        return (
            {},
            f"{', '.join(bad)} changed too. A repair may only change how an existing model is fitted, not the question, the data or the exclusions",
        )
    ms = [k for k in ch if k[0] == "M"]
    out = {}
    if not ms:
        return {}, "no model changed"
    for m in ms:
        diff = {f for f in {*old[m], *new[m]} if old[m].get(f) != new[m].get(f)}
        if diff - REPAIR_FIELDS:
            return {}, f"{m} now has a different {', '.join(sorted(diff - REPAIR_FIELDS))}"
        moved_on = {r["item"] for r in P.log if r["kind"] == "check" and ", on " in r["spec"]}
        hit = [
            k for k in failing(P, old, m) if k not in moved_on
        ]  # its fallback was used, and is the answer now
        if not hit:
            return {}, f"no logged check of {m}, as currently planned, found a problem"
        if len(P.state.get("repaired", {}).get(m, [])) >= 2:
            return (
                {},
                f"{m} has been repaired twice already. Changing it until it fits is searching, not repairing",
            )
        out[m] = hit[0]
    return out, ""


def cmd_amend(a):
    P = Project()
    if not P.version:
        raise PlanError("The plan isn't locked, so just edit it.")
    if not P.drifted():
        raise PlanError("plan.md hasn't changed. Edit it first, then run amend.")
    for f in ("title", "why", "impact"):
        if not getattr(a, f).strip():
            raise PlanError(f"--{f} can't be empty.")
    b = [x for x in problems(P)[0] if x.startswith("plan.md:")]
    if b:
        raise PlanError("Fix the edited plan first:\n  " + "\n  ".join(b))
    who = signoff(P, a, P.head["mode"].lower())
    h0, old, _ = parse(P.locked)
    h1, new, _ = parse(P.text)
    ch = sorted(k for k in {*old, *new} if old.get(k) != new.get(k))
    hd = [k for k in {*h0, *h1} if h0.get(k) != h1.get(k)]
    seen = P.seen()
    late = seen in LATE
    items, head = substance((h0, old), (h1, new))
    hit = _affected(old, new, items, head)
    fix, why_not = {}, ""
    if a.type == "assumption" and late:
        fix, why_not = _repair(P, old, new, sorted(items), sorted(head))
    if a.type == "results" and not late:
        raise PlanError(
            "Neither the outcome nor any result has been seen, so this can't be prompted by results. Choose data, assumption or error."
        )
    if {"explore_share", "split_by"} & set(hd) and late:
        raise PlanError(
            "The outcome has already been opened, so an exploration part can't be set aside or changed now."
        )
    before = "results had already been seen" if seen == "results" else "the outcome had already been opened"
    corrected = False
    if not late:
        status = "still confirmatory"
    elif not hit:
        status = "no change in status: no question, model or data changed"
    elif a.type == "error" and not (why_not := _not_an_error(old, new, items, head)):
        corrected = True
        status = (
            "corrected: rerun, and report the old and new results"
            if seen == "results"
            else "corrected, after the outcome was opened and before any result was logged"
        )
    elif fix:
        status = (
            f"repaired: {', '.join(f'{m} after check {k}' for m, k in fix.items())}. Same question, not an extra test. "
            + ("Both results are reported" if seen == "results" else "No result had been logged yet")
        )
    else:
        kind = "an error fix" if a.type == "error" else "a repair"
        status = f"exploratory: {before}" + (f", and this isn't {kind} because {why_not}" if why_not else "")
        P.state["exploratory"] = sorted({*P.state["exploratory"], *hit})
    if "outcome" in hd:
        status += "; the list of outcome columns changed"
    moved = [k for k in new if k[0] in "MSB" and k in old and method_of(old, k) != method_of(new, k)]
    same = [
        k
        for k in moved
        if (k[0] == "M" or k in ch)
        and new[k].get("validation", "").lower().startswith("argued")
        and new[k]["validation"] == old[k].get("validation")
    ]
    if same:
        raise PlanError(
            f"The method for {', '.join(same)} changed, but `validation` still argues for the old one. Update the argument, or change it to a simulation."
        )
    if not late:
        P.set_tests(new)
    elif corrected:
        P.state["corrected"].update({k: P.version + 1 for k in (hit) if k[0] in "MSB"})
    for m, k in fix.items():
        P.state.setdefault("repaired", {}).setdefault(m, []).append(
            dict(version=P.version + 1, check=k, seen=seen)
        )
    v = P.version + 1
    num = len(_amendments(P)) + 1
    diff = [
        l
        for l in difflib.unified_diff(P.locked.splitlines(), P.text.splitlines(), lineterm="", n=0)
        if not l.startswith(("---", "+++", "@@"))
    ]
    e = [
        f"\n## A{num}: {a.title.strip()}",
        "",
        f"- **Date:** {now()}",
        f"- **Plan version:** {P.version} to {v}",
        f"- **Items:** {', '.join(ch + ['header: ' + k for k in hd]) or 'wording only'}",
        f"- **Type:** {TYPES[a.type]}",
        f"- **Seen:** {seen}",
        f"- **Why:** {' '.join(a.why.split())}",
        f"- **Expected effect:** {' '.join(a.impact.split())}",
        f"- **Status:** {status}",
        f"- **Signed off:** {who}",
        *([f"- **Method changed, validate again:** {', '.join(moved)}"] if moved else []),
        "",
        "```diff",
        *diff,
        "```",
        "",
    ]
    with open(P.root / "amendments.md", "a", encoding="utf-8") as f:
        f.write("\n".join(e))
    (P.dir / f"plan-v{v}.md").write_text(P.text, encoding="utf-8")
    P.state["version"] = v
    P.state["signed"][str(v)] = who
    P.state["amended"] = sorted({*P.state["amended"], *ch})
    P.save_state()
    print(f"A{num} recorded. Plan is now version {v}.\nSeen at the time: {seen}. Status: {status}.")
    Q = Project()
    for k in moved:
        print(f"{k}'s method changed. Validation now: {Q.valid(k)[1]}.")


def cmd_explain(a):
    P = Project()
    r = next((r for r in P.log if r["id"] == a.id), None)
    if not r:
        raise PlanError(f"No entry {a.id} in models.csv.")
    if not a.reason.strip():
        raise PlanError("Give a reason.")
    r["explained"] = a.reason
    write(P.root / "models.csv", COLS, P.log)
    print(f"{a.id} explained.")
