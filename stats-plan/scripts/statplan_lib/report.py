"""Markdown for the report, generated from the logs."""

import math

from .methods import _slot, _threshold, _uses, _verdict, fallback_open, method_of, standing
from .provenance import record_id
from .store import PlanError, Project, LATE, TYPES, _amendments


def checks_table():
    P = Project()
    K = [r for r in P.log if r["kind"] == "check"]
    now_, order = {r["id"] for r in standing(P, ("check",))}, list(dict.fromkeys(r["item"] for r in K))

    def current(r):
        """The reading that counts, of the method as planned now."""
        on = r["spec"].partition(", on ")[2] or P.items.get(r["item"], {}).get("model")
        return r["id"] in now_ and r["method"] == (method_of(P.items, on) if on in P.items else "")

    L = [
        "| Check | Assumption | Plot | Numbers | Verdict | Decided by, and action |",
        "|------|----------------|----------------------|----------------------|--------|--------------------|",
    ]
    for r in sorted(K, key=lambda r: order.index(r["item"])):
        k = r["item"]
        L.append(
            f"| {k} ({r['spec'].split(', on ')[1] if ', on ' in r['spec'] else P.items.get(k, {}).get('model', '')}){'' if current(r) else ', earlier model or reading'} | {P.items.get(k, {}).get('assumption', '')} | {r['plot_reading'].replace('|', ';')} | {r['number_reading'].replace('|', ';')} | {r['verdict']} | {'. '.join(x.rstrip('.') for x in (r['lean'] or 'both agree', r['note']) if x).replace('|', ';')} |"
        )
    return "\n".join(L) if K else "No checks logged."


def current_fits(P):
    """The result that stands for each planned item. A fallback takes its model's place while the check that led to it still fails. If a result was replaced and
    then came back (a change was undone), the one logged most recently counts, not the one that was new most recently."""
    cur, by_id = {}, {r["id"]: r for r in P.log}
    for r in P.log:
        if r["kind"] == "fit" and r["role"] in ("confirmatory", "sensitivity") and r["verdict"] != "failed":
            if r["item"][0] == "B" and r["item"] in P.items and not fallback_open(P, r["item"]):
                continue
            cur[_slot(P, r["item"])] = r
    for k, r in cur.items():
        back = by_id.get(P.state.get("latest", {}).get(r["item"]))
        if back and back["role"] == r["role"]:
            cur[k] = back
    return cur


def _route(P, r):
    """How this result came about: as planned, through a planned fallback, or after a repair."""
    if r["item"][:1] == "B" and r["role"] == "confirmatory":
        return (
            f"planned fallback after {' or '.join(_uses(P.items, r['item']))}"
            if r["item"] in P.items
            else "planned fallback"
        )
    x = [v for v in P.state.get("repaired", {}).get(r["item"], []) if int(r["plan_version"]) >= v["version"]]
    return (
        f"repaired after {', '.join(v['check'] for v in x)}"
        if x
        else "error fixed"
        if int(r["plan_version"]) >= P.state["corrected"].get(r["item"], 10**9)
        else "as planned"
        if r["role"] == "confirmatory"
        else ""
    )


def adjusted(P):
    """Holm within each family. The count is every test planned before the outcome was opened, whether or not it was run."""
    cur = {k: r for k, r in current_fits(P).items() if r["role"] == "confirmatory"}
    fam, out = {}, {}
    for k, f in P.state["tests"].items():
        if not P.tested(k):
            continue
        fam.setdefault(f, []).append(k)
    for f, ks in fam.items():
        ps = sorted((float(cur[k]["p"]), k) for k in ks if k in cur and cur[k]["p"] != "")
        run = 0
        for i, (p, k) in enumerate(ps):
            run = max(run, min(1, p * (len(ks) - i)))
            out[k] = (run, len(ks), f)
    return out


def untested(P):
    """Confirmatory questions answered by an estimate and interval, without a test."""
    return sorted({P.question_of(k) for k in P.state["tests"] if k in P.items and not P.tested(k)})


fp = lambda p: "" if p == "" else "<0.001" if float(p) < 0.001 else f"{float(p):.3f}"

f3 = lambda v: "" if v == "" else f"{float(v):,.0f}" if abs(float(v)) >= 1000 else f"{float(v):.3g}"


def results_table():
    P = Project()
    adj = adjusted(P)
    L = [
        "| Fit | Plan item | Question | Role, and how it came about | n | Measure | Estimate (95% CI) | p | Adjusted p |",
        "|" + "|".join("-" * w for w in (6, 9, 9, 14, 6, 16, 26, 8, 10)) + "|",
    ]
    order = ["confirmatory", "sensitivity", "exploratory"]
    cur = {r["id"] for r in current_fits(P).values()}
    for r in sorted((r for r in P.log if r["kind"] == "fit"), key=lambda r: order.index(r["role"])):
        old = r["role"] != "exploratory" and r["id"] not in cur
        a = adj.get(_slot(P, r["item"])) if r["role"] == "confirmatory" and not old else None
        sc = r.get("scale") or ""
        lg = sc.startswith("log ")
        g = lambda v: f3(math.exp(float(v))) if lg and v != "" else f3(v)
        L.append(
            f"| {r['id']} | {r['item']} | {r['question']} | {r['role']}{', ' + _route(P, r) if _route(P, r) else ''}{' (gave no answer)' if r['verdict'] == 'failed' else ' (superseded)' if old else ''} | {r['n']} | {sc[4:] if lg else sc or 'not stated'} | {r['note'].replace('|', ';') if r['verdict'] == 'failed' else g(r['estimate'])} {'(' + g(r['low']) + ' to ' + g(r['high']) + ')' if r['low'] != '' else ''} | {fp(r['p'])} | {fp(a[0]) if a else ''} |"
        )
    return "\n".join(L)


def amendments_table():
    A = _amendments(Project())
    if not A:
        return "No amendments."
    return "\n".join(
        [
            "| Amendment | Items | Type | Seen at the time | Status |",
            "|----------------------|--------|-----------|------------|------------------|",
        ]
        + [
            f"| {a['title']} | {a.get('items', '')} | {a.get('type', '')} | {a.get('seen', '')} | {a.get('status', '')} |"
            for a in A
        ]
    )


def _against(P):
    out = []
    for k, r in current_fits(P).items():
        t = _threshold(P, r["question"])
        if k[0] != "M" or t is None or r["low"] == "":
            continue
        lg = (r.get("scale") or "").startswith("log ")
        g = (lambda v: math.exp(float(v))) if lg else float
        lo, hi = g(r["low"]), g(r["high"])
        out.append(
            f"- **{r['question']} against the smallest effect that matters ({t:g}):** {r['item']} gives {f3(lo)} to {f3(hi)}, which {_verdict(lo, hi, t, 1 if lg else 0)}."
        )
    return out


def _text(r):
    lg = (r.get("scale") or "").startswith("log ")
    g = lambda v: f3(math.exp(float(v))) if lg and v != "" else f3(v)
    return f"{g(r['estimate'])} ({g(r['low'])} to {g(r['high'])})" if r["low"] != "" else g(r["estimate"])


def quote(item):
    """The current result of a planned item as text, for use in report sentences: 0.62 (0.51 to 0.76)."""
    P = Project()
    r = (
        current_fits(P).get(_slot(P, item))
        if item[:1] != "B"
        else next((r for r in standing(P, ("fit",)) if r["item"] == item), None)
    )
    if not r:
        raise PlanError(f"{item} has no logged result.")
    return _text(r)


def disclosures():
    P = Project()
    F = [r for r in P.log if r["kind"] == "fit" and r["verdict"] != "failed"]
    stands = {r["item"]: r for r in standing(P, ("fit",))}
    failed = [r for r in P.log if r["kind"] == "fit" and r["verdict"] == "failed"]
    n = lambda k: sum(r["role"] == k for r in F)
    tests = {k: f for k, f in P.state["tests"].items() if P.tested(k)}
    fam = {f: sum(g == f for g in tests.values()) for f in tests.values()}
    A = _amendments(P)
    late = sum(a.get("seen") in LATE for a in A)
    ran = {k for k, r in current_fits(P).items() if r["role"] == "confirmatory"}
    miss = [k for k in P.state["tests"] if k not in ran]
    fixes = [
        a["title"].split(":")[0] + " (" + a.get("items", "") + ")"
        for a in A
        if a.get("type") == TYPES["error"]
        and a.get("seen") in LATE
        and not a.get("status", "").startswith("exploratory")
    ]
    K = [r for r in P.log if r["kind"] == "check" and r["verdict"] in ("mild", "serious")]
    X = sum(r["kind"] == "explore" for r in P.log)
    H = [k for k in P.items if k[0] == "H"]
    L = [
        f"- Plan version {P.version}, with {len(A)} amendment(s), {late} of them made after the outcome was opened.",
        f"- {len(F)} fit(s) on real data: {n('confirmatory')} confirmatory, {n('sensitivity')} sensitivity, {n('exploratory')} exploratory."
        + (
            f" {len(failed)} more gave no usable answer: "
            + "; ".join(f"{r['id']} ({r['item']}) {r['note'].rstrip('.')}" for r in failed)
            + "."
            if failed
            else ""
        ),
        "- Confirmatory p-values use Holm adjustment within each family: "
        + ("; ".join(f"{k}, {v} planned test(s)" for k, v in fam.items()) or "none")
        + ". Exploratory p-values are not adjusted and don't confirm anything.",
        f"- Assumption checks that found a problem: {'; '.join(r['item'] + ' (' + r['verdict'] + '): ' + r['note'] for r in K) or 'none'}.",
    ]
    if untested(P):
        L.append(
            f"- Planned to be answered by an estimate and its interval, without a test: {', '.join(untested(P))}. They aren't in the Holm count."
        )
    head = P.head
    sg = P.state.get("signed", {})
    L.insert(
        0,
        "- **Run without a person in the loop.** An agent made and reviewed every decision."
        if head.get("mode", "").lower() == "autonomous"
        else "- Plan versions approved: " + ("; ".join(f"version {k} {v}" for k, v in sg.items())) + ".",
    )
    L.append(f"- Known about these data beforehand: {head.get('prior_knowledge', 'not stated').rstrip('.')}.")
    L.append(
        "- How each method was validated: "
        + "; ".join(
            f"{k} {P.valid(k)[1].rstrip('.')}"
            for k in P.items
            if k[0] == "M" or k[0] in "SB" and any(r["item"] == k for r in F)
        )
        + "."
    )
    asm = [f"{k}: {d['assumed'].rstrip('.')}" for k, d in P.items.items() if d.get("assumed")]
    if asm:
        L.append("- **Decided by the agent, worth a person's check:** " + "; ".join(asm) + ".")
    for m, xs in P.state.get("repaired", {}).items():
        fs = [r for r in F if r["item"] == m]
        b0 = [r for r in fs if int(r["plan_version"]) < xs[0]["version"]]
        g = lambda r: (
            lambda e: f3(math.exp(float(r[e]))) if (r.get("scale") or "").startswith("log ") else f3(r[e])
        )
        t = lambda r: (
            f"{g(r)('estimate')} ({g(r)('low')} to {g(r)('high')})" if r["low"] != "" else g(r)("estimate")
        )
        L.append(
            f"- **{m}'s form was repaired after {'results were seen' if xs[0].get('seen', 'results') == 'results' else 'the outcome was opened'},** because check {', '.join(x['check'] for x in xs)} failed. The question is the same, so it isn't counted as an extra test. But the form was chosen from these data, which the interval doesn't include, so the real uncertainty is larger than shown, by an amount nobody has measured here. Judge it by how far the repair moved the estimate. Before: {t(b0[-1]) if b0 else 'not fitted'}. After: {t(stands[m]) if m in stands and stands[m] not in b0 else 'not refitted yet'}."
        )
    vq = [f"{d['title']} ({d['wrong_when'].rstrip('.')})" for k, d in P.items.items() if k[0] == "V"]
    if vq:
        L.append("- Variables that may be recorded wrongly: " + "; ".join(vq) + ".")
    if P.state.get("split"):
        L.append(
            f"- {P.state['split'][0]:.0%} of units (by {P.state['split'][1]}) were set aside for exploration, with {X} fit(s) logged there. They are not in any result above."
        )
    if H:
        L.append(
            f"- {len(H)} hypothesis(es) considered before the plan was locked: "
            + "; ".join(f"{k} {P.items[k]['decision']}" for k in H)
            + "."
        )
    if fixes:
        L.append(
            "- **Fixed after the outcome was opened, described as errors:** "
            + ", ".join(fixes)
            + ". Check that each would be wrong whatever the result had been. Old and new results are both in the table."
        )
    no = [
        f"{k} ({d['title'].rstrip('?.')}): {d['why'].rstrip('.')}"
        for k, d in P.items.items()
        if k[0] == "Q" and d.get("role", "").lower() == "unanswerable"
    ]
    if no:
        L.insert(0, "- **Not answerable with these data:** " + "; ".join(no) + ".")
    for k, r in current_fits(P).items():
        if r["item"][:1] == "B":
            L.append(
                f"- **{k}'s answer comes from its planned fallback {r['item']}** ({P.items[r['item']]['change'].rstrip('.')}), because {' or '.join(_uses(P.items, r['item']))} failed. The rule was fixed before the results. Before: {_text(stands[k]) if k in stands else 'not fitted'}. After: {_text(r)}."
            )
    L += _against(P)
    if miss:
        L.append("- Planned but not run: " + ", ".join(miss) + ".")
    L.append(
        f"- Record `{record_id(P)}`. It changes if the plan, the data, the code or a logged result changes, so a copy of this report can be matched to the project."
    )
    return "\n".join(L)
