"""Bringing a project made with an earlier version of the tools up to date, without losing or repeating anything.

Format 1 to 2:
  - A result's key now covers the interval, and for checks the figure and the reasons. Old rows still hold those values, so keys are recomputed.
  - A method's fingerprint now covers `adjusts_for`. The locked plans are kept, so each old fingerprint is recomputed the old way first.
    Only if it matches is it replaced. Otherwise it is left alone, matches nothing, and the method has to be validated again.
  - Notebooks and tools are now part of what a result was made from. That wasn't recorded before and can't be reconstructed: it stays "not recorded".
"""

import datetime
import hashlib
import json
import shutil

from .log import _full, _key
from .methods import CHAIN, method_of, resolve
from .provenance import SRC, _files, _hash_files, _sha, _stamps, record_id
from .store import COLS, FORMAT, PlanError, Project, _amendments, parse, write

OLD_KEY = (
    *("kind", "item", "question", "role", "spec", "scale", "n", "estimate", "se", "p"),
    *("verdict", "plot_reading", "number_reading", "method"),
)
OLD_CODE = (".py", ".r", ".do", ".sas", ".jl", ".stan", ".sql", ".c", ".cpp")


def _hash(parts, n):
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:n]


def old_method(items, k):
    """The fingerprint as format 1 made it, without `adjusts_for`."""
    n = lambda v: " ".join(v.lower().split())
    d = resolve(items, k)
    fields = ("question", *(c for c in CHAIN if c != "adjusts_for"), *(("change",) if k[0] in "SB" else ()))
    L = [f"{k}.{x}=" + n(d[x]) for x in fields if d.get(x)]
    parts = {"P": ("step",), "I": ("applies_to", "method"), "E": ("rule",), "V": ("built_from",)}
    for i in sorted(items):
        L += [f"{i}.{x}=" + n(items[i][x]) for x in parts.get(i[0], ()) if items[i].get(x)]
    return _hash(L, 10)


def _old_src(P):
    files = [f for f in sorted((P.root / "src").rglob("*")) if f.is_file() and f.suffix.lower() in OLD_CODE]
    h = lambda f: hashlib.sha256(f.read_bytes().replace(b"\r", b"")).hexdigest()
    return _hash([f"{f.relative_to(P.root)}:{h(f)}" for f in files], 12)


def _old_made_from(P):
    out = {}
    for k, d in P.items.items():
        if k[0] == "D" and d.get("file"):
            f = P.root / d["file"]
            out[f"{k} ({f.name})"] = _sha(P, f) if f.is_file() else "missing"
    return {**out, SRC: _old_src(P)}


def _old_record(P):
    made = json.dumps(_old_made_from(P), sort_keys=True)
    return _hash(
        [P.locked or P.text, made, *(f"{r['id']}{r['key']}" for r in P.log), str(len(_amendments(P)))], 12
    )


def _plans(P):
    """{version: items} for every locked version, and 0 for a plan that was never locked."""
    texts = {v: (P.dir / f"plan-v{v}.md").read_text(encoding="utf-8") for v in range(1, P.version + 1)}
    return {v: parse(t)[1] for v, t in (texts or {0: P.text}).items()}


def _new_method(r, plans):
    """The new fingerprint for this row, or None if no version of the plan explains the old one."""
    check = r["kind"] == "check"
    on = r["spec"].partition(", on ")[2] if check else r["item"]
    order = sorted(plans, key=lambda v: (abs(v - int(r["plan_version"] or 0)), v))  # its own version first
    for v in order:
        I = plans[v]
        who = on or I.get(r["item"], {}).get("model")
        if who in I and old_method(I, who) == r["method"]:
            return method_of(I, who)
    return None


def _backup(P):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    names = (f"backup-{stamp}{x}" for x in ("", *(f"-{i}" for i in range(2, 1000))))
    b = next(P.dir / n for n in names if not (P.dir / n).exists())
    b.mkdir()
    for f in (P.root / "models.csv", P.dir / "state.json", P.dir / "made_from.json"):
        if f.exists():
            shutil.copy2(f, b / f.name)
    if (P.root / "tools").is_dir():
        shutil.copytree(P.root / "tools", b / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    return b


def _one_to_two(P):
    """Returns lines that say what was done."""
    plans, stamps, said = _plans(P), _stamps(P), []
    src_then, src_now, record_then = _old_src(P), _hash_files(P, _files(P.root / "src")), _old_record(P)
    edited = [r["id"] for r in P.log if P.state["log"].get(r["id"]) != _full(r)]
    unmatched, new_stamps, seen = [], {}, set()
    for r in P.log:
        if r["id"] in edited:
            continue  # left exactly as it is, so the check still reports it
        if _hash(["" if r.get(k) is None else str(r[k]) for k in OLD_KEY], 12) != r["key"]:
            unmatched.append(
                r["id"]
            )  # made by a version older still. The key is replaced, the method isn't trusted
        elif r["method"]:
            new = _new_method(r, plans)
            if new:
                r["method"] = new
            else:
                unmatched.append(r["id"])
        s = stamps.get(r["key"])
        r["key"] = _key(r)
        if s:
            # the same files, hashed the new way. If src/ changed since, the old value stays and the result is still outdated
            new_stamps[r["key"]] = {k: src_now if k == SRC and v == src_then else v for k, v in s.items()}
        P.state["log"][r["id"]] = _full(r)
        seen.add(r["id"])
    names = {
        old_method(P.items, k): method_of(P.items, k)
        for k in P.items
        if k[0] in "MSB" and P.items[k].get("validation")
    }
    for f in sorted((P.root / "work").rglob("*")) if (P.root / "work").is_dir() else []:
        for a, b in names.items():
            if a != b and f.is_file() and a in f.name and not f.with_name(f.name.replace(a, b)).exists():
                f = f.rename(f.with_name(f.name.replace(a, b)))
                said.append(
                    f"Renamed a saved simulation to {f.relative_to(P.root)}, to match its method's new id."
                )
                break
    P.state["format"] = 2
    (P.dir / "made_from.json").write_text(json.dumps(new_stamps, indent=0))
    write(P.root / "models.csv", COLS, P.log)
    P.save_state()
    P.state["same_record"] = {
        record_id(Project()): record_then
    }  # so a page rendered before the upgrade is still recognized
    P.save_state()
    said.insert(0, f"Brought {len(seen)} log entries to format 2.")
    if unmatched:
        said.append(
            f"The method behind {', '.join(unmatched)} can't be confirmed from the locked plans. Validate those methods again, and rerun their fits."
        )
    if edited:
        said.append(
            f"{', '.join(edited)} had been edited by hand, so nothing was changed there. `check` still reports it."
        )
    if P.log:
        said.append(
            "Which notebooks and tools made the existing results was never recorded. Run everything again to record it."
        )
        said.append(
            "The old log could miss a corrected interval if nothing else in the result changed. Running everything again also catches that."
        )
    return said


def migrate():
    """Bring the project in the current folder to this format. The backup is made by the caller, before the tools are replaced."""
    P = Project(any_format=True)
    made = P.state.get("format", 1)
    if made > FORMAT:
        raise PlanError(f"This project is in format {made}, which is newer than these tools ({FORMAT}).")
    return _one_to_two(P) if made < 2 else ["The logs were already up to date."]
