"""Problems with the plan, the records and the report."""

import datetime
import json
import math
import pathlib
import re

from .access import outcome_names
from .causes import _arrows, _at, _causes, _sequence, _sequence_notes
from .log import _full, number_problems
from .methods import standing, _slot, _threshold, _uses, base_of, method_of, resolve, validation
from .provenance import compare, record_id
from .report import adjusted, current_fits
from .software import PIN, code_extensions, environment_changes, installed
from .store import TOOLS, NEED, PlanError, _names, parse


def _library():
    f = TOOLS / "models.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def bad_fields(d):
    return not d.get("validation") or any("TODO" in v for v in d.values())


def _same_record(P, page):
    """Does this rendered page show the current record number? An upgrade changes the number without changing anything else."""
    here = record_id(P)
    return here in page or P.state.get("same_record", {}).get(here, "no such record") in page


def _result_problems(P, cur):
    """Current results that are impossible or incomplete. New ones are refused when logged, so this is for older entries."""
    out = []
    num = lambda v: None if v in ("", None) else float(v)
    for r in cur.values():
        v = {k: num(r[k]) for k in ("estimate", "se", "low", "high", "p", "n")}
        name = f"{r['item']}'s result ({r['id']})"
        if v["estimate"] is None or any(x is not None and not math.isfinite(x) for x in v.values()):
            out.append(f"{name} isn't a finite number. Rerun it.")
            continue
        out += [f"{name}: {t}. Rerun it." for t in number_problems(**v, note=r["note"])]
        if r["role"] == "confirmatory" and v["low"] is None:
            out.append(
                f"{name} is confirmatory, but has no interval. Log it again with low= and high=, or se=."
            )
        if r["role"] == "confirmatory" and P.tested(r["item"]) and v["p"] is None:
            out.append(f"{name} is a planned test, but has no p-value. Log it again with p=.")
    return out


def problems(P, final=False):
    bad, warn = [], []
    head, items, dup = parse(P.text)
    if head.get("track", "").lower() != "inference":
        bad.append("plan.md: `track` must be inference. The prediction track isn't built yet.")
    if head.get("mode", "").lower() not in ("review", "autonomous"):
        bad.append("plan.md: `mode` must be review (a person approves the plan) or autonomous.")
    if not head.get("prior_knowledge") or "TODO" in head["prior_knowledge"]:
        bad.append(
            "plan.md: `prior_knowledge` must say which results from these data are already known. 'Nothing' is fine if true, and checking the file for quality doesn't count."
        )
    if not head.get("outcome"):
        bad.append("plan.md: list the outcome column(s) in `- outcome:`, so they can be hidden.")
    elif "TODO" in head["outcome"]:
        bad.append("plan.md: `outcome` still says TODO.")
    else:
        near, nowhere = outcome_names(P.root, head, items)
        bad += ["plan.md: " + t for t in near]
        if P.version:  # the lock has already been passed, so this can't be a condition for it
            warn += nowhere
        else:
            bad += ["plan.md: " + t for t in nowhere]
    bad += [f"plan.md: {k} is defined twice." for k in dup]
    for k, d in items.items():
        for f in NEED[k[0]]:
            if not d.get(f) or "TODO" in d[f]:
                bad.append(f"plan.md: {k} needs `{f}`.")
        if "TODO" in d["title"] or not d["title"]:
            bad.append(f"plan.md: {k} needs a title.")
        for f, pre in (("question", "Q"), ("model", "M")):
            if (
                (f in NEED[k[0]] or k[0] == "S" and f == "model")
                and d.get(f)
                and "TODO" not in d[f]
                and (d[f] not in items or d[f][0] != pre)
            ):
                bad.append(f"plan.md: {k} points to {d[f]}, which isn't a {pre} item.")
        if (
            k[0] == "Q"
            and head.get("mode", "").lower() == "autonomous"
            and (not d.get("assumed") or "TODO" in d["assumed"])
        ):
            bad.append(
                f"plan.md: {k} needs `assumed`: what a person would normally have decided here, and what you chose. Or 'nothing, stated in the request'."
            )
        if (
            k[0] == "Q"
            and d.get("role")
            and d["role"].lower() not in ("confirmatory", "exploratory", "unanswerable")
        ):
            bad.append(
                f"plan.md: {k} role must be confirmatory, exploratory or unanswerable (these data can't answer it, and `why` says why)."
            )
        if (
            k[0] == "Q"
            and d.get("inference")
            and d["inference"].lower().split()[0].strip(":,.") not in ("test", "estimation")
        ):
            bad.append(f"plan.md: {k} `inference` must be test, or estimation (an interval, and no p-value).")
    lib = _library()
    lang = head.get("language", "").lower()
    if not lang or "todo" in lang:
        bad.append("plan.md: `language` must name the software, such as python, r, julia, stata or sas.")
    pins = [
        (k, *m) for k, d in items.items() if k[0] in "MSB" for m in re.findall(PIN, d.get("settings", ""))
    ]
    inst = installed(P, {n for _, n, _ in pins})
    for k, n, v in pins:
        if inst.get(n) and inst[n] != v:
            warn.append(
                f"{k} settings name {n} {v}, but {inst[n]} is installed. Defaults may differ. Check them, then update `settings`."
            )
    for k, d in items.items():
        if (
            k[0] in "SB"
            and d.get("class", "").lower().strip()
            not in (
                "",
                resolve(items, base_of(items, k)).get("class", "").lower().strip()
                if base_of(items, k)
                else "",
            )
            and not d.get("settings")
        ):
            bad.append(
                f"plan.md: {k} is a different class of model from {base_of(items, k) or 'any planned model'}, so it needs its own `settings` (and `formula`)."
            )
        if k[0] == "B" and d.get("model") in items and not _uses(items, k):
            bad.append(
                f"plan.md: no check of {d['model']} names {k} in `if_fails`, so nothing says when to use it."
            )
        if k[0] in "MSB" and d.get("settings") and "TODO" not in d["settings"]:
            t = d["settings"].lower()
            if not re.search(PIN, d["settings"]):
                bad.append(
                    f"plan.md: {k} `settings` must name the package and its version, such as `survival 3.5.8 coxph()`."
                )
            miss = [
                n
                for n, w in {
                    **lib.get(resolve(items, k).get("class", "").lower().strip(), {}).get("settings", {}),
                    "what the estimate compares": [" vs ", "versus", "against", "minus", " per "],
                }.items()
                if not any(x in t for x in w)
            ]
            if miss:
                warn.append(
                    f"{k} `settings` doesn't say: {', '.join(miss)}. Look it up in the installed documentation and set it explicitly."
                )
        if k[0] == "H" and d.get("source", "").lower().startswith("explor") and not head.get("explore_share"):
            bad.append(
                f"plan.md: {k} came from exploring the data, but there is no exploration split. Testing it on the same rows would be circular. Set explore_share, or make its question exploratory."
            )
        if (
            k[0] == "H"
            and d.get("source", "").lower().startswith("explor")
            and head.get("explore_share")
            and not any(r["kind"] == "explore" for r in P.log)
        ):
            bad.append(
                f"plan.md: {k} is said to come from the exploration part, but no exploration is logged. Explore first, with log_fit(..., part='explore')."
            )
        if k[0] == "C" and d.get("plot") and "TODO" not in d["plot"]:
            pl = d["plot"].lower()
            guides = sorted({g for v in lib.values() for g in v.get("plots", [])})
            if not pl.startswith("not used") and not any(
                re.match(rf"{re.escape(g)}\b", pl) for g in guides + ["other"]
            ):
                bad.append(
                    f"plan.md: {k} `plot` must start with a guide name ({', '.join(guides)}), 'other:' or 'not used:' with the reason."
                )
        if k[0] == "Q" and d.get("from") and d["from"] not in items:
            bad.append(f"plan.md: {k} comes from {d['from']}, which doesn't exist.")
        if k[0] in "MSB" and d.get("class") and "TODO" not in d["class"] and lib:
            c = d["class"].lower().strip()
            if c not in lib:
                bad.append(
                    f"plan.md: {k} class '{d['class']}' isn't in the library. Run `statplan.py models`, or use class: other."
                )
                continue
            if k[0] != "M":
                continue
            covered = (
                " ".join(
                    items[c2].get("assumption", "") + " " + items[c2]["title"]
                    for c2 in items
                    if c2[0] == "C" and items[c2].get("model") == k
                )
                + " "
                + d.get("argued", "")
                + " "
                + " ".join(
                    x["title"] + " " + x.get("change", "") + " " + x.get("why", "")
                    for i, x in items.items()
                    if i[0] == "S" and x.get("question") == d.get("question")
                )
            )
            for name, words in lib[c]["assumptions"].items():
                if not any(w in covered.lower() for w in words):
                    warn.append(
                        f"{k} ({c}): nothing covers '{name}'. Add a check, or argue it in M's `argued` field."
                    )
    conf = [k for k, d in items.items() if k[0] == "Q" and d.get("role", "").lower() == "confirmatory"]
    for q in conf:
        ms = [k for k, d in items.items() if k[0] == "M" and d.get("question") == q]
        if not ms:
            bad.append(f"plan.md: confirmatory question {q} has no model.")
        if len(ms) > 1 and not items[q].get("several_models"):
            warn.append(
                f"{q} has {len(ms)} planned models ({', '.join(ms)}). Each counts as a test. If only one is primary, make the others sensitivity (S) items. If all are, say why in the question's `several_models` field."
            )
        for m in ms:
            if items[m].get("class", "").lower().strip() == "bayesian" and not items[q].get("inference"):
                warn.append(
                    f"{q} is answered by a Bayesian model, which has no p-value. Add `inference: estimation` to {q}, or name the test."
                )
            ok, t = validation(P, items, m)
            if not ok and not P.tainted(m) and not bad_fields(items[m]):
                bad.append(f"{m} isn't validated: {t}.")
            if items[m].get("validation", "").lower().startswith("simulat") and ok and "no effect:" not in t:
                warn.append(
                    f"{m} wasn't tested with no effect. Runs with truth=0 show how often it finds one anyway."
                )
            if t.startswith("argued") and "bootstrap" in items[m].get("uncertainty", "").lower():
                warn.append(
                    f"{m} uses a bootstrap, but its validation is only argued. A short fake-data test would show whether the intervals work."
                )
            if not any(d.get("model") == m for k, d in items.items() if k[0] == "C") and not items[m].get(
                "argued"
            ):
                warn.append(f"{m} has no planned assumption check (C item) and no `argued` assumptions.")
        if not any(d.get("question") == q for k, d in items.items() if k[0] == "S") and not items[q].get(
            "no_sensitivity"
        ):
            warn.append(
                f"{q} has no sensitivity analysis. Add an S item, or say why in the question's `no_sensitivity` field."
            )
    for k, d in items.items():
        if (
            k[0] in "SB"
            and not P.tainted(k)
            and not bad_fields(d)
            and (k[0] == "S" or d.get("model") in items)
        ):
            ok, t = validation(P, items, k)
            if not ok:
                bad.append(f"{k} isn't validated: {t}.")
        if k[0] == "Q" and d.get("threshold"):
            try:
                float(d["threshold"].split()[0])
            except ValueError:
                bad.append(
                    f"plan.md: {k} `threshold` must start with a number, on the scale of the results table (0.85 for a ratio, -5 for points)."
                )
    for m, d in items.items():
        q = items.get(d.get("question"), {})
        if (
            m[0] == "M"
            and d.get("adjusts_for")
            and q.get("exposure")
            and q.get("outcome_variable")
            and _arrows(P.text)[0]
        ):
            X = _names(q["exposure"])
            if len(X) > 1:
                try:
                    warn += [
                        f"{m} and the arrows: {n}"
                        for n in _sequence_notes(P.text, X, q["outcome_variable"], _at(d["adjusts_for"], X))[
                            1
                        ]
                    ]
                    if _sequence(P.text, X, q["outcome_variable"])[1] and d.get(
                        "class", ""
                    ).lower().strip() not in ("time-varying", "treatment-switching", "other"):
                        warn.append(
                            f"{m} is an ordinary {d.get('class')} model, but something is affected by the exposure and influences it later. That needs class time-varying."
                        )
                except PlanError as e:
                    bad.append(f"plan.md: {e}")
                continue
            try:
                warn += [
                    f"{m} and the arrows: {n}"
                    for n in _causes(
                        P.text,
                        q["exposure"],
                        q["outcome_variable"],
                        [
                            x.strip()
                            for x in d["adjusts_for"].split(",")
                            if x.strip() and x.strip() != "nothing"
                        ],
                    )["notes"]
                    if "isn't recorded" not in n and "No set of recorded" not in n
                ]
            except PlanError as e:
                bad.append(f"plan.md: {e}")
    if not items:
        bad.append("plan.md has no items yet.")
    if not any(k[0] == "I" for k in items):
        warn.append(
            "The plan says nothing about missing data. One I item is enough, and it can say 'none expected' or 'complete cases, because...'."
        )
    if P.drifted():
        bad.append(
            f"plan.md has changed since version {P.version} without an amendment. Run `statplan.py amend`."
        )
    shas = {}
    for a in P.access:
        shas.setdefault(a["item"], []).append(a["sha"]) if a["sha"] not in shas.get(a["item"], []) else None
    for k, s in shas.items():
        if len(s) > 1 and k not in P.state["amended"]:
            bad.append(
                f"{k}: the data file changed {len(s) - 1} time(s) after it was first read, with no amendment to {k}."
            )
    have = {r["id"]: r for r in P.log}
    bad += [
        f"models.csv: {k} was {'deleted' if k not in have else 'edited by hand'}. Restore it."
        for k, v in P.state["log"].items()
        if k not in have or _full(have[k]) != v
    ]
    bad += [f"models.csv: {k} was added by hand. Use sp.log_fit()." for k in have if k not in P.state["log"]]
    fits = [r for r in P.log if r["kind"] == "fit" and r["verdict"] != "failed"]
    groups = {}
    bad += [
        f"plan.md: {k} estimates {d['question']}, which is marked unanswerable. Give the description its own exploratory question."
        for k, d in items.items()
        if k[0] in "MS" and items.get(d.get("question"), {}).get("role", "").lower() == "unanswerable"
    ]
    for r in fits:
        groups.setdefault((r["item"], r["plan_version"], ""), []).append(r)
    for (k, v, _), g in groups.items():
        if k not in ("unplanned", "exploratory") and len(g) > 1:
            un = [r["id"] for r in g[1:] if not r["explained"]]
            if un:
                bad.append(
                    f"{k} gave {len(g)} different results under plan version {v}. Explain {', '.join(un)} with `statplan.py explain`."
                )
    names = [
        pathlib.Path(d["file"]).name
        for k, d in items.items()
        if k[0] == "D" and d.get("file") and "TODO" not in d["file"]
    ]
    pat = re.compile(
        r"\bread[._]?\w*\s*\(|\bopen\s*\(|\bloadtxt\s*\(|\bgenfromtxt\s*\(|\b(fread|scan|file|readLines|vroom)\s*\(|\b(use|import|insheet|infile|datafile)\b",
        re.I,
    )
    known = code_extensions()
    for f in sorted(f for f in P.root.rglob("*") if f.is_file()):
        rel = f.relative_to(P.root)
        if rel.parts[0] in ("tools", ".statplan", "_site", "openspec") or any(
            p.startswith((".", "_")) for p in rel.parts[:-1]
        ):
            continue
        if f.suffix.lower() not in known and not (rel.parts[0] == "src" and f.stat().st_size < 1_000_000):
            continue  # any text file in src/ is taken to be code, so an unlisted language is covered too
        for i, l in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if pat.search(l) and any(re.search(r"(?<!work/)" + re.escape(n), l) for n in names):
                bad.append(
                    f"{rel}:{i} reads planned data directly. Use sp.load(), so the outcome stays hidden and access is logged."
                )
    if any(r["outcome"] == "yes" for r in P.access):
        t0 = min(r["time"] for r in P.access if r["outcome"] == "yes")
        for k in P.items:
            if P.confirmatory(k):
                T = [r for r in P.log if r["kind"] == "simulation" and r["item"] == k]
                if T and datetime.datetime.fromisoformat(T[0]["time"]) > datetime.datetime.fromisoformat(t0):
                    warn.append(f"{k} was tested on fake data only after the outcome was opened.")
    for m, xs in P.state.get("repaired", {}).items():
        sc = {(r["scale"] or "not stated") for r in fits if r["item"] == m}
        if len(sc) > 1:
            bad.append(
                f"{m} was repaired, but now measures something else ({' and '.join(sorted(sc))}). That changes the question. Convert back to the planned measure (postprocess), or make it a new exploratory question."
            )
        if (
            final
            and m in P.items
            and not any(
                r["method"] == method_of(P.items, m) and P.items.get(r["item"], {}).get("model") == m
                for r in standing(P, ("check",))
            )
        ):
            bad.append(f"{m} was repaired, but its checks weren't repeated on the new form.")
    if final and any(k[0] == "E" for k in P.items) and not (P.root / "work" / "cohort.json").exists():
        warn.append(
            "The plan has eligibility rules, but no counts. cohort() applies them and counts who is dropped at each step."
        )
    if final:
        cur = current_fits(P)
        done = {r["item"] for r in P.log if r["kind"] == "check"}
        if not P.version:
            bad.append("The plan was never locked.")
        bad += [
            f"{r['item']}'s result ({r['id']}) comes from an earlier version of the method. Rerun it."
            for k, r in cur.items()
            if r["item"] in P.items and r["method"] != method_of(P.items, r["item"])
        ]
        methods = {x["method"] for x in cur.values()}
        tests = ("simulation", "no effect", "swap", "check")
        shown = [r for r in standing(P, tests) if r["method"] in methods]
        simulated = {(r["item"], r["method"]) for r in shown if r["kind"] == "simulation"}
        shown = [
            r for r in shown if r["kind"] != "swap" or (r["item"], r["method"]) not in simulated
        ]  # not relied on
        used = [*cur.values(), *shown]
        changed, unrecorded = compare(P, used)
        in_order = lambda ids: ", ".join(sorted(set(ids), key=lambda i: (i[0], int(i[1:]))))
        bad += [
            f"{n} changed after {in_order(v)} {'was' if len(set(v)) == 1 else 'were'} logged. Run `quarto render`, and any script that logs results, so every result comes from the current version."
            for n, v in changed.items()
        ]
        if unrecorded:
            warn.append(
                f"It isn't recorded which notebooks and tools {in_order(unrecorded)} came from, because an earlier version of the tools logged them. Run everything again to record it."
            )
        bad += _result_problems(P, cur)
        for k, r in cur.items():
            if r["item"][0] == "B" and not any(
                c["kind"] == "check" and c["method"] == r["method"] for c in P.log
            ):
                warn.append(
                    f"{k}'s answer comes from {r['item']}, but no check was repeated on it. Use log_check(..., on='{r['item']}')."
                )
        ran = {k for k, r in cur.items() if r["role"] == "confirmatory"}
        failed = {_slot(P, r["item"]): r for r in P.log if r["kind"] == "fit" and r["verdict"] == "failed"}
        for k, r in failed.items():
            if k in P.items and k not in cur:
                warn.append(
                    f"{k} gave no usable answer ({r['id']}: {r['note'].rstrip('.')}). The report must say its question wasn't answered as planned."
                )
        for k in P.state["tests"]:
            if k not in ran and k not in failed:
                (bad if P.confirmatory(k) else warn).append(
                    f"{k} is a planned confirmatory test with no logged fit."
                    + ("" if P.confirmatory(k) else " The report must say it was not run.")
                )
        bad += [
            f"{k} is planned but has no logged fit."
            for k in P.items
            if k[0] == "S" and k not in cur and k not in failed and not P.tainted(k)
        ]
        nbs = " ".join(f.read_text(encoding="utf-8") for f in (P.root / "notebooks").glob("*.qmd"))
        bad += [
            f"{r['item']}'s figure {r['figure']} isn't shown in any notebook, so a reviewer can't see it."
            for r in P.log
            if r["kind"] == "check"
            and r["figure"]
            and not re.search(rf"[\"'/]{re.escape(pathlib.Path(r['figure']).stem)}(\.|[\"'])", nbs)
        ]
        bad += [f"{k} is planned but has no logged check." for k in P.items if k[0] == "C" and k not in done]
        rep = next(iter(sorted((P.root / "notebooks").glob("*report*.qmd"))), None)
        for nb in sorted((P.root / "notebooks").glob("*.qmd")):
            h = P.root / "_site" / "notebooks" / (nb.stem + ".html")
            if not h.exists():
                bad.append(
                    f"{nb.name} has no rendered page. Run `quarto render`, and read its output for errors."
                )
            elif h.stat().st_mtime < nb.stat().st_mtime - 1:
                bad.append(f"{nb.name} changed after it was last rendered. Run `quarto render`.")
            elif nb == rep and not _same_record(P, h.read_text(encoding="utf-8", errors="ignore")):
                bad.append(
                    "The rendered report doesn't match the current plan, data, code and log. Run `quarto render`."
                )
        if not rep:
            bad.append("No report notebook found (notebooks/*report*.qmd).")
        else:
            t = rep.read_text(encoding="utf-8")
            prose = re.sub(r"```.*?```", "", t, flags=re.S)
            for fn in ("results_table", "checks_table", "amendments_table", "disclosures"):
                if not re.search(
                    rf"(?m)^[^#\n]*{fn}\s*\(|\{{\{{<\s*include\s+\S*sections/{fn}\.md\s*>\}}\}}", t
                ):
                    bad.append(f"The report doesn't call sp.{fn}(), or include work/sections/{fn}.md.")
            b_, w_ = _typed_numbers(P, prose, fits)
            bad += b_
            warn += w_
            ps = [float(r["p"]) for r in fits if r["p"] != ""] + [v[0] for v in adjusted(P).values()]
            for m in re.finditer(r"\bp\s*(=|<|&lt;)\s*(0?\.\d+)", prose, re.I):
                x = float(m[2])
                d = len(m[2].split(".")[1])
                if not (any(v < x for v in ps) if m[1] != "=" else any(round(v, d) == x for v in ps)):
                    bad.append(f'The report says "{m[0]}", which matches nothing in models.csv.')
            for q in conf + [
                k for k, d in items.items() if k[0] == "Q" and d.get("role", "").lower() == "unanswerable"
            ]:
                if not re.search(rf"\b{q}\b", prose):
                    bad.append(f"The report never mentions question {q}.")
            for r in fits:
                if r["item"] == "unplanned" and not re.search(rf"\b{r['id']}\b", prose):
                    warn.append(
                        f"Unplanned fit {r['id']} is in the results table but isn't discussed in the text."
                    )
            if "TODO" in prose:
                bad.append("The report still contains TODO.")
        warn += environment_changes(P)
    return bad, warn


NUM = r"[-\u2212\u2013]?\d[\d,]*(?:\.\d+)?"


def _typed_numbers(P, prose, fits):
    """Estimates typed by hand in the report, compared with the log. Inline code is already right, so it is left out."""
    t = re.sub(r"`[^`]*`", " CODE ", re.sub(r"\*\*|__", "", prose))
    f = lambda x: float(x.replace(",", "").replace("\u2212", "-").replace("\u2013", "-"))
    dec = lambda x: len(x.split(".")[1]) if "." in x else 0
    V = []
    for r in fits:
        v = [float(r[k]) if r[k] != "" else None for k in ("estimate", "low", "high")]
        lg = (r["scale"] or "").startswith("log ")
        ways = [lambda x: x, lambda x: 100 * x] + (
            [math.exp, lambda x: 100 * (math.exp(x) - 1)] if lg or abs(v[0]) < 5 else []
        )
        V += [[None if x is None else g(x) for x in v] for g in ways]
    same = lambda typed, x: x is not None and abs(abs(x) - abs(f(typed))) <= 0.5000001 * 10 ** -dec(typed)
    bad, warn, spans = [], [], []
    for m in re.finditer(
        rf"({NUM})\s*%?\s*[(\[]\s*(?:95\s*%\s*)?(?:CI|confidence interval|interval)?[:,]?\s*({NUM})\s*%?\s*(?:to|,|;|\u2013|-)\s*({NUM})\s*%?\s*[)\]]",
        t,
        re.I,
    ):
        spans.append(m.span())
        if not any(
            same(m[1], a) and (same(m[2], b) and same(m[3], c) or same(m[2], c) and same(m[3], b))
            for a, b, c in V
        ):
            bad.append(
                f'The report says "{" ".join(m[0].split())}", which matches no logged result. Write it with sp.quote(), which can\'t be wrong or out of date.'
            ) if re.search(
                r"\b(ratio|difference|effect|estimate|odds|hazard|HR|OR|RR|risk|[MSBQ]\d+)\b",
                re.split(r"[.!?]\s", t[max(0, m.start() - 90) : m.start()])[-1],
                re.I,
            ) else warn.append(
                f'The report says "{" ".join(m[0].split())}", which isn\'t in the log. Fine if it describes the data, but make sure it is right.'
            )
    ts = [_threshold(P, k) for k in P.items if k[0] == "Q"]
    for m in re.finditer(
        rf"\b(?:hazard|odds|risk|rate|mean) (?:ratio|difference)s?\s*(?:was|is|of|=|:|were)\s*({NUM})",
        t,
        re.I,
    ):
        if (
            not any(a <= m.start(1) < b for a, b in spans)
            and not any(same(m[1], x) for v in V for x in v)
            and not any(x is not None and same(m[1], x) for x in ts)
        ):
            warn.append(f'The report says "{" ".join(m[0].split())}", which matches no logged result.')
    return bad, warn
