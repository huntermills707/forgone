"""Who is in the study: eligibility counts and the baseline table."""

import json
import math

from .store import PlanError, Project


def cohort(d, steps, id=None, by=None):
    """Apply eligibility rules in order and count who is left. steps: [("E1: adults", lambda d: d.age >= 18), ...], True = keep.
    id: the person column, when people have several rows. by: exposure column, to count each group. Returns the rows kept."""
    n = lambda x: x[id].nunique() if id else len(x)
    g = lambda x: (
        {str(k): int(v) for k, v in (x.groupby(by)[id].nunique() if id else x.groupby(by).size()).items()}
        if by
        else {}
    )
    out = [dict(step="Start", left=int(n(d)), dropped=0, rows=len(d), groups=g(d))]
    for name, rule in steps:
        k = rule(d) if callable(rule) else rule.reindex(d.index)
        k = k.fillna(False).astype(bool)
        e = d[k]
        out.append(dict(step=name, left=int(n(e)), dropped=int(n(d) - n(e)), rows=len(e), groups=g(e)))
        d = e
    P = Project()
    (P.root / "work").mkdir(exist_ok=True)
    (P.root / "work" / "cohort.json").write_text(json.dumps(out, indent=1))
    return d


def log_cohort(steps):
    """Record eligibility counts made in another language: a list of {step, left, dropped}, the first being everyone."""
    if not steps or any(not {"step", "left"} <= set(s) for s in steps):
        raise PlanError(
            "steps must be a list with step and left for each, such as {step: 'E1: adults', left: 812}."
        )
    out, before = [], None
    for s in steps:
        left = int(float(s["left"]))
        if before is not None and left > before:
            raise PlanError(f"'{s['step']}' leaves {left}, more than the {before} before it.")
        dropped = 0 if before is None else before - left
        if s.get("dropped") not in (None, "") and before is not None and int(float(s["dropped"])) != dropped:
            raise PlanError(
                f"'{s['step']}' says {s['dropped']} were dropped, but the counts differ by {dropped}."
            )
        out.append(dict(step=str(s["step"]), left=left, dropped=dropped, groups=s.get("groups") or {}))
        before = left
    P = Project()
    (P.root / "work").mkdir(exist_ok=True)
    (P.root / "work" / "cohort.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def _cohort():
    f = Project().root / "work" / "cohort.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def cohort_table():
    C = _cohort()
    if not C:
        return "No eligibility rules were applied."
    G = list(C[-1].get("groups") or {})
    L = [
        "| Step | Dropped | Left |" + "".join(f" {k} |" for k in G),
        "|------------------------------|---------|---------|" + "---------|" * len(G),
    ]
    return "\n".join(
        L
        + [
            f"| {c['step']} | {c['dropped']:,} | {c['left']:,} |"
            + "".join(f" {(c.get('groups') or {}).get(k, 0):,} |" for k in G)
            for c in C
        ]
    )


def cohort_figure(out="work/cohort.png"):
    """Flow diagram of the cohort, for a paper."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt, textwrap

    C = _cohort()
    if not C:
        raise PlanError("No cohort yet. Run cohort() first.")
    P = Project()
    G = C[-1].get("groups") or {}
    n = len(C) + bool(G)
    fig, ax = plt.subplots(figsize=(8, 1.15 * n + 0.4))
    ax.set(xlim=(0, 10), ylim=(-n + 0.45, 0.6))
    ax.axis("off")
    box = dict(boxstyle="round,pad=.45", fc="white", ec="#4477aa")
    red = dict(box, ec="#999999")
    for i, c in enumerate(C):
        ax.text(
            2.6,
            -i,
            f"{'All records' if i == 0 else 'Left'}: {c['left']:,}",
            ha="center",
            va="center",
            bbox=box,
            fontsize=10,
        )
        if i:
            ax.annotate(
                "", (2.6, -i + 0.27), (2.6, -i + 0.73), arrowprops=dict(arrowstyle="->", color="#666666")
            )
            ax.annotate(
                "", (4.9, -i + 0.5), (2.6, -i + 0.5), arrowprops=dict(arrowstyle="->", color="#999999")
            )
            ax.text(
                5,
                -i + 0.5,
                textwrap.fill(f"Dropped {c['dropped']:,}. Kept only: {c['step']}", 52),
                va="center",
                bbox=red,
                fontsize=8.5,
            )
    for j, (k, v) in enumerate(G.items()):
        x = 2.6 + (j - (len(G) - 1) / 2) * 2.9
        ax.text(x, -n + 1, f"{k}: {v:,}", ha="center", va="center", bbox=box, fontsize=10)
        ax.annotate("", (x, -n + 1.27), (2.6, -n + 1.73), arrowprops=dict(arrowstyle="->", color="#666666"))
    fig.savefig(P.root / out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return str(P.root / out)


def baseline(d, by, cols, weights=None):
    """Baseline table: each group's values and the standardized difference (0.1 or more is worth a look). No p-values: they answer another question.
    Numbers: mean (SD), or median [quartiles] if clearly skewed. Categories: count (%). Two groups give a difference column."""
    import numpy as np, pandas as pd

    lev = sorted(d[by].dropna().unique())
    W = d[weights].astype(float) if weights else pd.Series(1.0, index=d.index)
    G = [d[by] == l for l in lev]
    rows = []
    num = lambda c: pd.api.types.is_numeric_dtype(d[c]) and d[c].nunique() > 2
    f = lambda v: f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.1f}" if abs(v) >= 10 else f"{v:.2f}"
    rows.append(["People" + (" (weighted)" if weights else ""), *[f"{W[g].sum():,.0f}" for g in G], "", ""])
    for c in cols:
        ok = d[c].notna()
        miss = f"{(~ok).mean():.1%}" if (~ok).any() else ""
        if num(c):
            x = d[c].astype(float)
            m = [np.average(x[g & ok], weights=W[g & ok]) for g in G]
            v = [np.average((x[g & ok] - a) ** 2, weights=W[g & ok]) for g, a in zip(G, m)]
            z = x[ok]
            sk = abs(((z - z.mean()) ** 3).mean() / z.std(ddof=0) ** 3) > 1.5 and not weights
            cell = [
                f"{f(x[g].median())} [{f(x[g].quantile(0.25))} to {f(x[g].quantile(0.75))}]"
                if sk
                else f"{f(a)} ({f(math.sqrt(b))})"
                for g, a, b in zip(G, m, v)
            ]
            k = [((g & ok).sum() - 1) / max((g & ok).sum(), 1) for g in G]
            s = (
                abs(m[1] - m[0]) / math.sqrt((v[0] / k[0] + v[1] / k[1]) / 2)
                if len(lev) == 2 and v[0] + v[1] > 0
                else None
            )
            rows.append(
                [
                    c + (", median [quartiles]" if sk else ", mean (SD)"),
                    *cell,
                    "" if s is None else f"{s:.2f}",
                    miss,
                ]
            )
        else:
            L = sorted(d[c].dropna().unique())
            yes = len(L) == 2 and set(map(str, L)) <= {"0", "1", "0.0", "1.0", "True", "False"}
            q = np.array([[np.average(d.loc[g & ok, c] == l, weights=W[g & ok]) for l in L] for g in G])
            s = None
            if len(lev) == 2 and len(L) > 1:
                a, b = q[0][1:], q[1][1:]
                S = (np.diag(a) - np.outer(a, a) + np.diag(b) - np.outer(b, b)) / 2
                s = math.sqrt(max((b - a) @ np.linalg.pinv(S) @ (b - a), 0))
            for j, l in enumerate(L):
                if yes and j == 0:
                    continue
                rows.append(
                    [
                        c + ", n (%)" if yes else f"{c}: {l}, n (%)",
                        *[
                            f"{(W[g & ok] * (d.loc[g & ok, c] == l)).sum():,.0f} ({q[i][j]:.1%})"
                            for i, g in enumerate(G)
                        ],
                        "" if s is None or j != int(yes) else f"{s:.2f}",
                        miss if j == int(yes) else "",
                    ]
                )
    return pd.DataFrame(rows, columns=["", *[str(l) for l in lev], "Std. difference", "Missing"]).set_index(
        ""
    )
