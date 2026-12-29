"""What causes what: the arrows in the plan, and what to adjust for."""

import re

from .store import PlanError, Project, _names, parse


def _arrows(text):
    """Lines such as `age, frailty -> treated` in the plan. A name followed by * isn't in the data."""
    E, hid = set(), set()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for l in text.splitlines():
        m = re.match(r"^\s*[-*]?\s*([\w*, ]+?)\s*->\s*([\w*, ]+?)\s*$", l)
        if not m:
            continue
        a, b = ([x.strip() for x in t.split(",") if x.strip()] for t in m.groups())
        for x in a + b:
            hid |= {x.rstrip("*")} if x.endswith("*") else set()
        E |= {(x.rstrip("*"), y.rstrip("*")) for x in a for y in b}
    return E, hid


def _down(E, x):
    out, todo = set(), [x]
    while todo:
        k = todo.pop()
        new = {b for a, b in E if a == k} - out
        out |= new
        todo += new
    return out


def _blocked(E, x, y, Z):
    """Is every non-causal path from x to y closed by Z? (Back-door check: moral graph of the ancestors, without x's own arrows.)"""
    F = {(a, b) for a, b in E if a != x}
    up = lambda S: S | {a for s in S for a in {n for e in F for n in e} if s in _down(F, a)}
    A = up({x, y, *Z})
    F = {(a, b) for a, b in F if a in A and b in A}
    N = {frozenset(e) for e in F}
    for c in A:
        pa = [a for a, b in F if b == c]
        N |= {frozenset((p, q)) for i, p in enumerate(pa) for q in pa[i + 1 :]}
    seen, todo = {x}, [x]
    while todo:
        k = todo.pop()
        for e in N:
            if k in e:
                o = next(iter(e - {k}), k)
                if o == y:
                    return False
                if o not in seen and o not in Z:
                    seen.add(o)
                    todo.append(o)
    return True


def _causes(text, x, y, Z=None):
    import itertools

    E, hid = _arrows(text)
    nodes = {n for e in E for n in e}
    if any(n in _down(E, n) for n in nodes):
        raise PlanError(
            "The arrows run in a circle. Split a variable by time, such as pain_before and pain_after."
        )
    for n in (x, y):
        if n not in nodes:
            raise PlanError(f"No arrow mentions '{n}'.")
    late = _down(E, x)
    can = sorted(nodes - late - {x, y} - hid)
    H = hid - late - {x, y}

    def smallest(extra):
        good = []
        for k in range(len(can) + 1):
            for S in itertools.combinations(can, k):
                if not any(set(g) <= set(S) for g in good) and _blocked(E, x, y, set(S) | extra):
                    good.append(S)
            if len(good) >= 6 or k >= 8:
                break
        return good

    good = smallest(set())
    part = smallest(H) if not good and H else []
    out = dict(
        enough=[list(g) for g in good],
        best=[list(g) for g in part],
        after_exposure=sorted(late - {y}),
        unrecorded=sorted(hid),
        notes=[],
    )
    if not good:
        out["notes"].append(
            "No set of recorded variables closes every non-causal path"
            + (f", because of {', '.join(sorted(H))}. Say so, and see bias.md." if H else ".")
        )
    if Z is not None:
        Z = {z for z in Z}
        unk = Z - nodes
        Z &= nodes
        if unk:
            out["notes"].append(f"Not in the arrows: {', '.join(sorted(unk))}. Why adjust for them?")
        if Z & late:
            out["notes"].append(
                f"Comes after the exposure, so adjusting for it removes or distorts part of the effect: {', '.join(sorted(Z & late))}."
            )
        out["closes"] = not (Z & late) and _blocked(E, x, y, Z)
        if not out["closes"] and not Z & late and part and _blocked(E, x, y, Z | H):
            out["closes"] = None
            out["notes"].append(
                f"Closes every path except those through {', '.join(sorted(H))}, which isn't recorded."
            )
        elif not out["closes"] and not Z & late:
            if part:
                good = part
            add = [sorted(set(g) - Z) for g in good if _blocked(E, x, y, Z | set(g) | (H if part else set()))]
            out["notes"].append(
                "A non-causal path stays open."
                + (
                    f" Adding {' + '.join(min(add, key=len))} would close it."
                    if add and min(add, key=len)
                    else ""
                )
            )
            opened = [z for z in sorted(Z) if _blocked(E, x, y, Z - {z})]
            if opened:
                out["notes"].append(
                    f"Adjusting for {', '.join(opened)} opens a path that was closed (a common effect of two causes). Leave it out."
                )
    return out


def _sequence(text, X, y, Z=None):
    """Exposure that changes over time: `exposure: drug0, drug1`. At each decision, does what is known by then close every non-causal path?
    Sequential back-door rule: drop the arrows out of this decision and into the later ones, then look for open paths. Z: {decision: set}."""
    import itertools

    E, hid = _arrows(text)
    nodes = {n for e in E for n in e}
    if any(n in _down(E, n) for n in nodes):
        raise PlanError("The arrows run in a circle. Give each moment its own name, such as pain0 and pain1.")
    for n in (*X, y):
        if n not in nodes:
            raise PlanError(f"No arrow mentions '{n}'.")
    for i, a in enumerate(X):
        if any(b in _down(E, a) for b in X[:i]):
            raise PlanError(f"List the exposures in the order they happen: an earlier one follows from {a}.")
    out, kept = [], set()
    for i, a in enumerate(X):
        F = {(p, q) for p, q in E if q not in X[i + 1 :]}
        past = set(X[:i])
        late = set().union(*(_down(E, b) for b in X[i:]))
        can = sorted(nodes - late - set(X) - {y} - hid)
        H = hid - late
        ok = lambda S: _blocked(F, a, y, past | S)
        r_ = dict(at=a, late=sorted(late - set(X) - {y}))
        extra = [v for v in can if v not in kept]
        best = next(
            (
                set(c) | kept
                for k in range(min(len(extra), 7) + 1)
                for c in itertools.combinations(extra, k)
                if ok(set(c) | kept)
            ),
            None,
        )
        hidden = best is None and any(
            ok(set(can) | set(h)) for k in range(1, len(H) + 1) for h in itertools.combinations(sorted(H), k)
        )
        r_.update(enough=None if best is None else sorted(best | past), hidden=hidden)
        if Z is not None:
            z = set(Z.get(a, set())) | past
            r_.update(
                uses=sorted(z), wrong=sorted((z & late) - past), closes=not (z & late) - past and ok(z - past)
            )
        kept = kept | (best or set())
        out.append(r_)
    feedback = sorted(
        v
        for v in nodes - set(X) - {y}
        if any(
            v in _down(E, a)
            and any(
                v in {p for p, q in E if q == b} | {p for p in nodes if b in _down(E, p)} for b in X[i + 1 :]
            )
            for i, a in enumerate(X)
        )
        and y in _down(E, v)
    )
    return out, feedback


def _at(t, X):
    """`adjusts_for: drug0: pain0; drug1: pain0, pain1`"""
    out = {}
    for part in t.split(";"):
        a, _, z = part.partition(":")
        if a.strip() not in X:
            raise PlanError(
                f"With several exposures, write `adjusts_for` for each: {'; '.join(f'{x}: ...' for x in X)}."
            )
        out[a.strip()] = set(_names(z))
    return out


def _sequence_notes(text, X, y, Z=None):
    """The same, in words. Returns (lines, problems)."""
    S, fb = _sequence(text, X, y, Z)
    L, bad = [], []
    if fb:
        L.append(
            f"Affected by an earlier exposure and guiding a later one: {', '.join(fb)}. Ordinary regression is wrong here, with or without adjusting for it. Use class time-varying."
        )
    for r in S:
        L.append(
            f"at {r['at']}: "
            + (
                "enough: " + (" + ".join(r["enough"]) or "nothing")
                if r["enough"] is not None
                else "no recorded set is enough"
                + (", because of a cause that isn't recorded. See bias.md" if r["hidden"] else "")
            )
        )
        if Z is not None and r["wrong"]:
            bad.append(
                f"at {r['at']}, {', '.join(r['wrong'])} comes after the decision. Use only what was known by then."
            )
        elif Z is not None and not r["closes"]:
            bad.append(
                f"at {r['at']}, a non-causal path stays open"
                + (
                    f". Add {' + '.join(sorted(set(r['enough']) - set(r['uses'])))}."
                    if r["enough"] and set(r["enough"]) - set(r["uses"])
                    else ", because of a cause that isn't recorded."
                    if r["hidden"]
                    else "."
                )
            )
    return L, bad


def causes_figure(out="work/causes.png"):
    """Draw the arrows in the plan."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    P = Project()
    E, hid = _arrows(P.text)
    N = sorted({n for e in E for n in e})
    if not E:
        raise PlanError("The plan has no arrows, such as `age -> treated`.")
    Q = [d for k, d in P.items.items() if k[0] == "Q" and d.get("exposure")] or [
        d for d in parse(P.text)[1].values() if d.get("exposure")
    ]
    XX = _names(Q[0].get("exposure")) if Q else []
    x0, y0 = (XX[0] if XX else None, Q[0].get("outcome_variable")) if Q else (None, None)
    hot = {*XX, y0} - {None}
    lay = {}

    def depth(n):
        if n not in lay:
            lay[n] = 1 + max([depth(a) for a, b in E if b == n and a != n], default=-1)
        return lay[n]

    if len(XX) > 1:
        return _timeline(P, E, hid, N, XX, y0, out)
    late = _down(E, x0) - {y0} if x0 in N else set()
    top = [n for n in N if n not in hot | late]
    [depth(n) for n in top]
    levels = sorted({lay[n] for n in top})
    wide = max([len([n for n in top if lay[n] == l]) for l in levels] + [2])
    span = max(5.0, 2.3 * (wide - 1) + 1.5)
    pos = {}
    import random

    g = random.Random(1)
    fixed = {
        **({x0: (0.0, 0.0)} if x0 in N else {}),
        **({y0: (span, 0.0)} if y0 in N else {}),
        **{n: ((j + 1) / (len(late) + 1) * span, -1.1) for j, n in enumerate(sorted(late))},
    }
    half = {n: 0.075 * len(n) + 0.22 for n in N}

    def through(pos):
        """Arrows that run through a box they don't belong to, and boxes that touch."""
        k = 0
        for a, b in E:
            (ax_, ay), (bx, by) = pos[a], pos[b]
            for n in N:
                if n in (a, b):
                    continue
                x, y = pos[n]
                for t in (i / 24 for i in range(25)):
                    if abs(ax_ + t * (bx - ax_) - x) < half[n] + 0.08 and abs(ay + t * (by - ay) - y) < 0.3:
                        k += 1
                        break
        return k + sum(
            5
            for n in N
            for m in N
            if n < m
            and abs(pos[n][1] - pos[m][1]) < 0.5
            and abs(pos[n][0] - pos[m][0]) < half[n] + half[m] + 0.15
        )

    best = (10**9, None)
    wide_ = span + 1.6
    for start in range(12):  # several starts, each improved by moving one box at a time
        q = dict(fixed)
        for i, l in enumerate(reversed(levels)):  # causes above, the earliest at the top
            row = [n for n in top if lay[n] == l]
            g.shuffle(row)
            for j, n in enumerate(row):
                q[n] = ((j + 0.5) / len(row) * wide_ - 0.8, 1.45 * (i + 1) + g.uniform(-0.3, 0.3))
        k = through(q)
        for _ in range(500):
            if not k or not top:
                break
            n = g.choice(top)
            i = list(reversed(levels)).index(lay[n])
            t = {**q, n: (g.uniform(-1.6, wide_), 1.45 * (i + 1) + g.uniform(-0.6, 0.6))}
            kt = through(t)
            if kt <= k:
                q, k = t, kt
        if k < best[0]:
            best = (k, q)
        if k == 0:
            break
    pos = best[1]
    fig, ax = plt.subplots(figsize=(max(6, 1.25 * span + 2), 1.25 * len(levels) + 1.6 + (1 if late else 0)))
    tx = {
        n: ax.text(
            x,
            y,
            n.replace("_", " "),
            ha="center",
            va="center",
            fontsize=10,
            zorder=5,
            bbox=dict(
                boxstyle="round,pad=.4",
                fc="#dfe9f5" if n in hot else "white",
                ec="#4477aa" if n in hot else "#888888",
                ls="--" if n in hid else "-",
            ),
        )
        for n, (x, y) in pos.items()
    }
    X, Y = zip(*pos.values())
    ax.set(xlim=(min(X) - 1.1, max(X) + 1.1), ylim=(min(Y) - 0.6, max(Y) + 0.6))
    ax.axis("off")
    fig.canvas.draw()
    for a, b in E:
        ax.annotate(
            "",
            pos[b],
            pos[a],
            arrowprops=dict(
                arrowstyle="-|>",
                color="#4477aa" if {a, b} == hot else "#888888",
                lw=2.2 if {a, b} == hot else 1.1,
                mutation_scale=13,
                patchA=tx[a].get_bbox_patch(),
                patchB=tx[b].get_bbox_patch(),
                shrinkA=1,
                shrinkB=3,
            ),
            zorder=6,
        )
    fig.savefig(P.root / out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return str(P.root / out)


def _timeline(P, E, hid, N, X, y, out):
    """Exposure over time: one column per moment (from the number at the end of a name), exposures at the bottom."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    end = lambda n: int(m[1]) if (m := re.search(r"(\d+)$", n)) else None
    T = max([end(n) or 0 for n in N if n != y]) + 1
    col = {n: T if n == y else end(n) if end(n) is not None else -1 for n in N}
    stem = lambda n: re.sub(r"\d+$", "", n)
    rowz = sorted(
        {stem(n) for n in N if n not in X and n != y},
        key=lambda s_: (min(col[n] for n in N if stem(n) == s_), s_),
    )
    once = [s_ for s_ in rowz if all(col[n] < 0 for n in N if stem(n) == s_)]
    many = [s_ for s_ in rowz if s_ not in once]
    lone = [n for n in N if stem(n) in once]
    low = [
        n
        for n in lone
        if sum(b in X for a, b in E if a == n) > sum(b not in X and b != y for a, b in E if a == n)
    ]
    high = [n for n in lone if n not in low]
    mid = 1.55 * (T - 1)
    spread = lambda L, n: (
        mid + 3.0 * (L.index(n) - (len(L) - 1) / 2)
    )  # causes with no date: above what they mostly affect, or below
    pos = {
        n: (3.1 * col[n], 0.0)
        if n in X
        else (3.1 * T, 1.5)
        if n == y
        else (3.1 * col[n] + 0.35 * (i := many.index(stem(n))), 1.5 * (i + 1))
        if stem(n) in many
        else (spread(low, n), -1.7 - 0.35 * (T - 1))
        if n in low
        else (spread(high, n), 1.5 * (len(many) + 1) + 0.1)
        for n in N
    }
    fig, ax = plt.subplots(figsize=(2.4 * (T + 1), 1.15 * (len(many) + 1 + bool(high) + bool(low)) + 0.8))
    hot = {*X, y}
    box = lambda z: {
        n: ax.text(
            a,
            b,
            n.replace("_", " "),
            ha="center",
            va="center",
            fontsize=10,
            zorder=z,
            bbox=dict(
                boxstyle="round,pad=.4",
                fc="#dfe9f5" if n in hot else "white",
                ec="#4477aa" if n in hot else "#888888",
                ls="--" if n in hid else "-",
            ),
        )
        for n, (a, b) in pos.items()
    }
    tx = box(5)
    box(8)  # arrows are cut at the lower copy, and pass behind the upper one
    A, B = zip(*pos.values())
    ax.set(
        xlim=(min(A) - 1.2, max(A) + 1.2),
        ylim=(min(B) - (0.6 if low else 1.9), max(B) + (0.6 if high else 1.1)),
    )
    ax.axis("off")
    fig.canvas.draw()
    for a, b in E:
        far = pos[a][1] == pos[b][1] and pos[b][0] - pos[a][0] > 3.5
        main = a in X and b == y
        ax.annotate(
            "",
            pos[b],
            pos[a],
            arrowprops=dict(
                arrowstyle="-|>",
                color="#4477aa" if main else "#888888",
                lw=2 if main else 1.1,
                mutation_scale=13,
                connectionstyle=f"arc3,rad={0.3 if pos[a][1] == 0 else -0.25}"
                if far
                else "arc3,rad=.42"
                if main and pos[b][0] - pos[a][0] > 3.5
                else "arc3",
                patchA=tx[a].get_bbox_patch(),
                patchB=tx[b].get_bbox_patch(),
                shrinkA=1,
                shrinkB=3,
            ),
            zorder=6,
        )
    fig.savefig(P.root / out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return str(P.root / out)
