"""What a planned method is: its fingerprint, and whether it has been shown to work."""

import hashlib
import re


MUST_SIMULATE = ("double-ml", "time-varying", "treatment-switching", "other")

CHAIN = ("class", "formula", "adjusts_for", "prepare", "postprocess", "uncertainty", "settings")


def base_of(items, k):
    """The primary model that a sensitivity analysis (S) or fallback (B) varies."""
    m = items[k].get("model", "")
    return (
        m
        if m in items
        else next(
            (i for i in items if i[0] == "M" and items[i].get("question") == items[k].get("question")), None
        )
        if k[0] == "S" and not m
        else None
    )


def resolve(items, k):
    """An item's whole method. S and B items start from their model, and any field they state replaces the model's."""
    if k[0] not in "SB":
        return items[k]
    m = base_of(items, k)
    d = {f: v for f, v in items[m].items() if f in CHAIN + ("question",)} if m else {}
    return {**d, **{f: v for f, v in items[k].items() if v and f != "model"}}


def _same_set(v):
    """`age, sex` and `sex, age` are the same adjustment. Also for `drug0: pain0; drug1: pain0, pain1`."""
    part = lambda t: ", ".join(sorted(x.strip() for x in t.split(",") if x.strip()))
    split = [p.partition(":") for p in v.split(";") if p.strip()]
    return "; ".join(sorted(f"{a.strip()}: {part(z)}" if c else part(a) for a, c, z in split))


def method_of(items, k):
    """Fingerprint of everything that decides how a number is produced. Reasons and titles don't count."""
    n = lambda v: " ".join(v.lower().split())
    d = resolve(items, k)
    f = lambda i, *ks: [f"{i}.{x}=" + n(items[i].get(x, "")) for x in ks if items[i].get(x)]
    L = [
        f"{k}.{x}=" + (_same_set(n(d[x])) if x == "adjusts_for" else n(d[x]))
        for x in (
            "question",
            *CHAIN,
            *(("change",) if k[0] in "SB" else ()),
        )
        if d.get(x)
    ]
    L += [
        x
        for i in sorted(items)
        for x in (
            f(i, "step")
            if i[0] == "P"
            else f(i, "applies_to", "method")
            if i[0] == "I"
            else f(i, "rule")
            if i[0] == "E"
            else f(i, "built_from")
            if i[0] == "V"
            else []
        )
    ]
    return hashlib.sha256("|".join(L).encode()).hexdigest()[:10]


def validation(P, items, k):
    """(ok, text): has this item's method been shown to work, as currently planned?"""
    v = items[k].get("validation", "")
    d = resolve(items, k)
    c = d.get("class", "").lower().strip()
    me = method_of(items, k)
    must = c in MUST_SIMULATE
    T = [r for r in P.log if r["kind"] == "simulation" and r["item"] == k]
    stands = lambda kind: next(
        (r for r in standing(P, (kind,)) if r["item"] == k and r["method"] == me), None
    )
    sim, none = stands("simulation"), stands("no effect")
    if none and none["verdict"] != "pass":
        return False, f"{none['id']} fail: {none['spec']}"
    if sim:
        t = f"{sim['id']} {sim['verdict']}: {sim['spec']}, {sim['n']} runs" + (
            f". {none['id']} pass: {none['spec']}" if none else ""
        )
        if sim["verdict"] == "pass" and must and not none:
            return (
                False,
                f"class {c} also needs a run with no effect, to show how often it finds one anyway: log_simulation(..., truth=0)",
            )
        return sim["verdict"] == "pass", t
    m = re.match(r"(?i)same as (M\d+)\s*:?\s*(.*)", v)
    if m and k[0] in "SB":
        b = m[1].upper()
        if b not in items:
            return False, f"`validation` points to {b}, which doesn't exist"
        if len(m[2].split()) < 4:
            return False, f"`validation: same as {b}:` needs a reason why {b}'s test covers this change too"
        if (
            "class" in items[k]
            and items[k]["class"].lower().strip() != items[b].get("class", "").lower().strip()
        ):
            return (
                False,
                f"{k} is a different class of model from {b}, so {b}'s test doesn't cover it. Use argued with a swap test, or simulation",
            )
        ok, t = validation(P, items, b)
        return (
            ok,
            f"covered by {b}'s test: {m[2].rstrip('.')}" if ok else f"relies on {b}, which isn't validated",
        )
    if v.lower().startswith("argued") and not must:
        why = v.split(":", 1)[1].strip() if ":" in v else ""
        if len(why.split()) < 4:
            return False, "`validation: argued:` needs a reason"
        W = [r for r in P.log if r["kind"] == "swap" and r["item"] == k]
        swap = stands("swap")
        if not swap:
            return False, (
                f"{W[-1]['id']} tested an earlier version of the method. Run the swap test again"
                if W
                else "argued, but no swap test logged yet (log_swap_test)"
            )
        return (
            swap["verdict"] == "pass",
            f"argued: {why.rstrip('.')}. Swap test {swap['id']} {swap['verdict']}: {swap['spec']}",
        )
    if v.lower().startswith("argued"):
        return False, f"class {c} needs a fake-data test. An argument isn't enough"
    if not v.lower().startswith("simulat"):
        return False, "`validation` must start with `simulation` or `argued: reason`" + (
            ", or `same as M1: reason`" if k[0] in "SB" else ""
        )
    return (
        False,
        f"{T[-1]['id']} tested an earlier version of the method. Run the fake-data test again"
        if T
        else "no fake-data test logged yet (sp.log_simulation)",
    )


def _uses(items, b):
    """The checks whose `if_fails` names this fallback."""
    return [
        k
        for k, d in items.items()
        if k[0] == "C"
        and d.get("model") == items[b].get("model")
        and re.search(rf"\b{b}\b", d.get("if_fails", ""))
    ]


def _slot(P, item):
    """A fallback's result takes its model's place."""
    return P.items[item].get("model", item) if item[:1] == "B" and item in P.items else item


def _threshold(P, q):
    try:
        return float(P.items.get(q, {}).get("threshold", "").split()[0])
    except (ValueError, IndexError):
        return None


def _verdict(lo, hi, t, null):
    """Interval against the smallest effect that matters, on the scale shown in the table."""
    if t < null:
        lo, hi, t, null = -hi, -lo, -t, -null
    return (
        "clears it: the whole interval is at or beyond it"
        if lo >= t
        else "falls short: the whole interval is on the near side"
        if hi < t
        else "leaves it unresolved: the interval includes values on both sides"
    )


def result_slot(r):
    """What this row is the result of. A later row with the same name replaces it. Tests and checks belong to one version
    of a method, so going back to an earlier method also goes back to what was shown about it."""
    if r["kind"] == "fit":
        return r["item"]
    on = r["spec"].partition(", on ")[2] if r["kind"] == "check" else ""
    return " ".join(x for x in (r["kind"], r["item"], on, r.get("method")) if x)


def standing(P, kinds):
    """The rows that count now, one for each thing measured: the one logged most recently, even if it was first logged long ago.
    Ask this for what is true now. Only a history, such as the disclosures, should read P.log directly."""
    last, by_id = {}, {r["id"]: r for r in P.log}
    for r in P.log:
        if r["kind"] in kinds and r["verdict"] != "failed":
            last[result_slot(r)] = r
    return [by_id.get(P.state.get("latest", {}).get(k), r) for k, r in last.items()]


def failing(P, items, m, only=None):
    """The checks of model m, as planned in items, whose current reading is a problem. only: look at these checks."""
    me = method_of(items, m)
    return [
        r["item"]
        for r in standing(P, ("check",))
        if r["method"] == me
        and items.get(r["item"], {}).get("model") == m
        and (only is None or r["item"] in only)
        and r["verdict"] in ("mild", "serious")
    ]


def fallback_open(P, b):
    """The checks that, as they read now, send model to fallback b."""
    m = P.items[b].get("model")
    return failing(P, P.items, m, _uses(P.items, b)) if m in P.items else []
