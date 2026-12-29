"""The log of fits, fake-data tests, swap tests and assumption checks."""

import hashlib
import json
import math

from .methods import fallback_open, _threshold, result_slot, _uses, _verdict, method_of, resolve, validation
from .provenance import _made_from, _stamps
from .store import COLS, PlanError, Project, now, parse, write


RESULT = (
    *("kind", "item", "question", "role", "spec", "scale", "n", "estimate", "se", "low", "high", "p"),
    *("verdict", "plot_reading", "number_reading", "method"),
)
READING = (
    "figure",
    "lean",
    "note",
)  # what a reviewer reads about a check. For other rows a note is only a remark


def _key(r):
    """Two rows with the same key are the same result. Everything that carries a result must be in here:
    a field left out could change without the log noticing."""
    fields = RESULT + (READING if r["kind"] == "check" or r.get("verdict") == "failed" else ())
    return hashlib.sha256(
        "|".join("" if r.get(k) is None else str(r[k]) for k in fields).encode()
    ).hexdigest()[:12]


def _full(r):
    return hashlib.sha256(
        "|".join("" if r.get(k) is None else str(r[k]) for k in COLS if k != "explained").encode()
    ).hexdigest()[:16]  # the whole row, so any edit shows


class LogId(str):
    def _ipython_display_(s):
        pass  # don't echo ids in notebooks


def _add(P, **r):
    r["key"] = _key(r)
    made_from = _stamps(P)
    made_from[r["key"]] = _made_from(P)  # updated each time the same result comes out again
    (P.dir / "made_from.json").write_text(json.dumps(made_from, indent=0))

    counts, slot = r.get("verdict") != "failed", result_slot(r)
    latest = P.state.setdefault("latest", {})  # a replaced result can come back, after undoing a change
    for old in P.log:
        if old["key"] == r["key"]:  # same result again, e.g. a notebook was re-rendered
            if counts and latest.get(slot) != old["id"]:
                latest[slot] = old["id"]
                P.save_state()
            return LogId(old["id"])

    letter = {"explore": "X", "fit": "F", "simulation": "T", "no effect": "N", "check": "K", "swap": "W"}
    r["id"] = letter[r["kind"]] + str(1 + sum(o["kind"] == r["kind"] for o in P.log))
    r.update(time=now(), plan_version=P.version)
    write(P.root / "models.csv", COLS, P.log + [r])
    P.state["log"][r["id"]] = _full(r)
    if counts:
        latest[slot] = r["id"]
    P.save_state()
    return LogId(r["id"])


def _num(x, d=6):
    return "" if x is None else float(f"{float(x):.{d}g}")


def _number(name, x):
    """A finite number, or None if it wasn't given."""
    if x is None or x == "":
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise PlanError(f"{name} must be a number, not {x!r}.")
    if not math.isfinite(v):
        raise PlanError(
            f"{name} is {v}, not a finite number. If the model gave no usable answer, log that: log_fit(..., estimate=None, error='what went wrong')."
        )
    return v


def number_problems(estimate, se=None, low=None, high=None, p=None, n=None, note=""):
    """What is impossible about these numbers. Used when logging, and again by the final check for older entries."""
    out = []
    if se is not None and se <= 0:
        out.append(f"the standard error is {se:g}, and it must be above 0")
    if (low is None) != (high is None):
        out.append("only one end of the interval is given. Give both")
    elif low is not None and low > high:
        out.append(f"the interval runs backwards, from {low:g} to {high:g}")
    elif low is not None and not low <= estimate <= high and not note.strip():
        out.append(
            f"the estimate {estimate:g} lies outside its interval, {low:g} to {high:g}. Are they on the same scale? If it is right, say why in note="
        )
    if p is not None and not 0 <= p <= 1:
        out.append(f"p is {p:g}, and it must lie between 0 and 1")
    if n is not None and (n < 1 or n != int(n)):
        out.append(f"n is {n:g}, and it must be a whole number above 0")
    return out


def _numbers(estimate, se, low, high, p, n, note):
    """The numbers of one fit, checked. Without low and high, the interval is estimate +- 1.96 standard errors."""
    v = {k: _number(k, x) for k, x in dict(estimate=estimate, se=se, low=low, high=high, p=p, n=n).items()}
    if v["estimate"] is None:
        raise PlanError("estimate is missing. If the model gave none, log that with error='what went wrong'.")
    bad = number_problems(**v, note=note)
    if bad:
        raise PlanError("Not logged: " + "; ".join(bad) + ".")
    if v["low"] is None and v["se"] is not None:
        v["low"], v["high"] = v["estimate"] - 1.96 * v["se"], v["estimate"] + 1.96 * v["se"]
    return {k: _num(x) if k != "n" else x if x is None else int(x) for k, x in v.items()}


def log_fit(
    item,
    estimate,
    se=None,
    p=None,
    n=None,
    spec="",
    low=None,
    high=None,
    question=None,
    note="",
    part=None,
    scale="",
    error="",
):
    """Log a fit on real data. item: a planned M or S item, a fallback (B) whose check failed, or None with question= for anything unplanned.
    scale: what the estimate is, such as "mean difference" or "log hazard ratio". Anything starting with "log " is shown as a ratio in the results table.
    A confirmatory fit needs an interval (low and high, or se), and p unless the question says `inference: estimation`.
    error: what went wrong, if the model gave no usable answer. Use estimate=None. The attempt is recorded, and answers nothing.
    part="explore": a fit on the exploration part. item may be an H item. It never counts as a result."""
    P = Project()
    spec, error = " ".join(str(spec).split()), " ".join(str(error or "").split())
    if error:
        if any(x not in (None, "") for x in (estimate, se, low, high, p)):
            raise PlanError(
                "A failed fit (error=) has no estimate, standard error, interval or p-value. Leave them out."
            )
        v = dict(n=int(_number("n", n)) if n else None, verdict="failed", note=error)
    else:
        v = dict(_numbers(estimate, se, low, high, p, n, note), note=note)
    if part == "explore":
        if not P.split():
            raise PlanError("The plan has no exploration split.")
        return _add(
            P,
            kind="explore",
            item=item or "",
            question=question or "",
            role="exploration part",
            spec=spec,
            scale=scale,
            **v,
        )
    P.need_current()
    if item and (item not in P.items or item[0] not in "MSB"):
        raise PlanError(
            f"{item} is not a model (M), fallback (B) or sensitivity (S) item in the plan. For unplanned work use log_fit(None, question='Q1', ...)."
        )
    if item and not P.valid(item)[0]:
        raise PlanError(f"{item} isn't validated as currently planned: {P.valid(item)[1]}.")
    q = P.question_of(item) if item else question
    if not q or q not in P.items:
        raise PlanError("Give question='Q1' (a question in the plan) for an unplanned fit.")
    role = "exploratory"
    if item and item[0] == "S" and not P.tainted(item):
        role = "sensitivity"
    if item and P.confirmatory(item):
        role = "confirmatory"
    if item and item[0] == "B":
        C = _uses(P.items, item)
        if not fallback_open(P, item):
            raise PlanError(
                f"{item} is the fallback for {' or '.join(C) or 'no check'}, which hasn't been logged as failing for {P.items[item]['model']}, or was read again and passed, so it can't be used."
            )
    if role == "confirmatory" and not error:
        if v["low"] == "":
            raise PlanError(f"{item} is confirmatory, so it needs an interval: give low= and high=, or se=.")
        if P.tested(item) and v["p"] == "":
            raise PlanError(
                f"{item} is a planned test, so it needs p=. If {q} was planned to be answered by an estimate and interval alone, its plan says `inference: estimation`."
            )
        if not P.tested(item) and v["p"] != "":
            raise PlanError(
                f"{q} is planned as `inference: estimation`, so {item} makes no test. Leave out p, and report the interval."
            )
    return _add(
        P,
        kind="fit",
        item=item or ("exploratory" if P.items[q].get("role", "").lower() == "exploratory" else "unplanned"),
        question=q,
        role=role,
        spec=spec,
        scale=scale,
        **v,
        method=method_of(P.items, item) if item else "",
    )


def validation_status(item):
    """One line for a notebook: how this model's method was validated, as currently planned."""
    P = Project()
    items = P.items if P.version else parse(P.text)[1]
    ok, t = validation(P, items, item)
    print(f"{item} {'is' if ok else 'is NOT'} validated. {t}")


def method_id(item):
    """Changes whenever the planned method changes. Put it in the file name of saved simulation results, so old ones are never reused."""
    P = Project()
    return method_of(P.items, item)


def log_simulation(item, truth, estimates, ses=None, intervals=None, failed=0, note=""):
    """Log a fake-data test: does the whole planned method (prepare, fit, postprocess, uncertainty) recover a known answer?
    truth: a known effect, on the scale of the estimates. Call it again with truth=0 for runs with no effect: how often is one found anyway?
    Give ses, or intervals as (low, high) pairs for a bootstrap. Needs 100 runs or more. failed: runs with no answer (missing estimates are counted too)."""
    P = Project()
    num = lambda x: float("nan") if x is None else float(x)
    e = [num(x) for x in estimates]
    if item not in P.items or item[0] not in "MSB":
        raise PlanError(f"{item} is not a model (M), fallback (B) or sensitivity (S) item in the plan.")
    if P.drifted():
        raise PlanError(
            "plan.md has unrecorded edits. Run `statplan.py amend` first, so the test belongs to the current method."
        )
    truth = _number("truth", truth)
    if truth is None:
        raise PlanError("Give truth=, the effect that was built into the fake data.")
    if any(num(b) < 0 for b in ses or []):
        raise PlanError("Some standard errors are negative.")
    if any(num(lo) > num(hi) for lo, hi in intervals or []):
        raise PlanError("Some intervals run backwards. Give each as (low, high).")
    if int(failed) < 0:
        raise PlanError("failed must be 0 or more.")
    if len(e) < 100:
        raise PlanError("Use 100 runs or more. Fewer can't show whether intervals cover the truth.")
    if ses is None and intervals is None:
        raise PlanError("Give ses= or intervals=. An estimate can be right while its interval is wrong.")
    iv = (
        [[num(v) for v in x] for x in intervals]
        if intervals is not None
        else [(x - 1.96 * num(b), x + 1.96 * num(b)) for x, b in zip(e, ses)]
    )
    if len(iv) != len(e):
        raise PlanError("estimates and ses/intervals have different lengths.")
    k = [i for i, x in enumerate(e) if math.isfinite(x) and all(math.isfinite(v) for v in iv[i])]
    failed = int(failed) + len(e) - len(k)
    total = len(k) + failed
    if len(k) < 100:
        raise PlanError(f"Only {len(k)} runs gave an answer. Fix that first.")
    sd_ = [num(ses[i]) for i in k] if ses is not None else None
    e = [e[i] for i in k]
    iv = [iv[i] for i in k]
    n = len(e)
    mce = lambda q: math.sqrt(q * (1 - q) / n)
    m = sum(e) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in e) / (n - 1))
    mc = sd / math.sqrt(n)
    bias = m - truth
    cov = sum(lo <= truth <= hi for lo, hi in iv) / n
    over, under = sum(lo > truth for lo, hi in iv) / n, sum(hi < truth for lo, hi in iv) / n
    many = failed > 0.05 * total
    lost = (
        f", {failed} of {total} runs gave no answer"
        + (" (too many: what is special about them?)" if many else "")
        if failed
        else ""
    )
    wide = cov > min(0.95 + max(0.03, 3 * mce(0.95)), 0.9999)
    look = (", intervals wider than they need to be, which hides real effects" if wide else "") + (
        f", misses are one-sided ({over:.1%} too high, {under:.1%} too low)"
        if max(over, under) > 0.025 + max(0.02, 3 * mce(0.025))
        else ""
    )
    if not truth:
        ok = cov >= 0.95 - max(0.03, 3 * mce(0.95)) and abs(bias) <= max(3 * mc, 0.1 * sd) and not many
        return _add(
            P,
            kind="no effect",
            item=item,
            question=P.question_of(item),
            role="simulation",
            spec=f"no effect: one was found in {1 - cov:.1%} of {n} runs (about 5% expected, Monte Carlo error {mce(max(1 - cov, 0.01)):.1%}), mean estimate {m:+.2g}{lost}{look}",
            n=n,
            verdict="pass" if ok else "fail",
            note=note,
            method=method_of(P.items, item),
        )
    power = sum(lo > 0 or hi < 0 for lo, hi in iv) / n
    w = sorted(hi - lo for lo, hi in iv)[n // 2]
    ok = abs(bias) <= max(3 * mc, 0.05 * abs(truth)) and cov >= 0.95 - max(0.03, 3 * mce(0.95)) and not many
    txt = (
        f"truth {truth:g}, mean {m:.4g}, bias {bias:+.3g} (Monte Carlo error {mc:.2g}), 95% interval coverage {cov:.0%} (Monte Carlo error {mce(cov):.1%}), usual interval width {w:.3g}, interval excludes zero {power:.0%}"
        + (f", stated against real standard error {sum(sd_) / n / sd:.2f}" if sd_ and sd > 0 else "")
        + lost
        + look
    )
    t = (
        _threshold(P, P.question_of(item))
        if P.version
        else _threshold(type("X", (), {"items": P.items}), P.question_of(item))
    )
    if t is not None:
        lg = "log " in resolve(P.items, item).get("settings", "").lower() and t > 0
        u = math.log(t) if lg else t
        txt += f", interval clears the smallest effect that matters {sum(_verdict(lo, hi, u, 0).startswith('clears') for lo, hi in iv) / n:.0%}"
    return _add(
        P,
        kind="simulation",
        item=item,
        question=P.question_of(item),
        role="simulation",
        spec=txt,
        n=n,
        verdict="pass" if ok else "fail",
        note=note,
        method=method_of(P.items, item),
    )


def log_swap_test(item, truth, estimate, se, note=""):
    """One large fake dataset with a known, strong effect, run through the planned code. Catches flipped signs, swapped groups or event levels,
    wrong scales and forgotten offsets. The effect must be at least 8 standard errors from zero, so a swap can't look like a pass."""
    P = Project()
    truth, estimate, se = _number("truth", truth), _number("estimate", estimate), _number("se", se)
    if None in (truth, estimate, se):
        raise PlanError("Give truth, estimate and se.")
    if P.drifted():
        raise PlanError(
            "plan.md has unrecorded edits. Run `statplan.py amend` first, so the test belongs to the current method."
        )
    if item not in P.items or item[0] not in "MSB":
        raise PlanError(f"{item} is not a model (M), fallback (B) or sensitivity (S) item in the plan.")
    if not se > 0:
        raise PlanError("se must be above 0.")
    if abs(truth) < 8 * se:
        raise PlanError(
            f"The known effect ({truth:g}) is too small next to its standard error ({se:.3g}) to tell a swap from noise. Simulate more rows or a stronger effect."
        )
    ok = abs(estimate - truth) <= 4 * se
    why = (
        ""
        if ok
        else " WRONG SIGN: check event level, reference group and the order of the contrast."
        if estimate * truth < 0
        else " Wrong size: check the scale, offset and units."
    )
    return _add(
        P,
        kind="swap",
        item=item,
        question=P.question_of(item),
        role="swap test",
        spec=f"truth {truth:.4g}, estimate {estimate:.4g} (standard error {se:.2g})." + why,
        n="",
        verdict="pass" if ok else "fail",
        note=note,
        method=method_of(P.items, item),
    )


LEVELS = ("none", "mild", "serious", "cant_tell")


def log_check(item, plot, numbers, saw="", measured="", figure="", lean="", verdict=None, action="", on=None):
    """Log an assumption check, read two ways.
    plot, numbers: none, mild, serious, cant_tell or "not used". saw: what the figure shows, and where. measured: size, against noise.
    figure: the image, inside work/. lean: which reading decided and why, needed when they differ or only one was used.
    verdict: needed when they differ. action: what you did about a problem. on: the fallback (B) this reading is about, when repeating a check on it."""
    P = Project()
    if on and (
        on not in P.items or on[0] != "B" or P.items.get(item, {}).get("model") != P.items[on].get("model")
    ):
        raise PlanError(f"on={on!r} must be a fallback (B) for the model that {item} checks.")
    if item not in P.items or item[0] != "C":
        raise PlanError(f"{item} is not a planned check (C) item.")
    for n, v in (("plot", plot), ("numbers", numbers)):
        if v not in (*LEVELS, "not used"):
            raise PlanError(f"{n} must be none, mild, serious, cant_tell or 'not used'.")
    used = [v for v in (plot, numbers) if v != "not used"]
    if not used:
        raise PlanError("Use the plot, the numbers or both.")
    if plot != "not used":
        if len(saw.split()) < 3:
            raise PlanError(
                "saw= must say what the figure shows and where, such as 'smoother bends up above age 70'."
            )
        if not figure or not (P.root / figure).exists():
            raise PlanError(
                "figure= must point to the saved image, such as work/c1.png, so a reviewer can look at it."
            )
    if numbers != "not used" and not measured.strip():
        raise PlanError("measured= must give the size, and what noise alone would give.")
    if (len(set(used)) > 1 or len(used) == 1) and len(lean.split()) < 4:
        raise PlanError(
            "The two readings differ. Say which one you lean on and why (lean=)."
            if len(used) > 1
            else "Only one reading was used. Say why the other wouldn't help (lean=)."
        )
    if len(set(used)) > 1 and verdict is None:
        raise PlanError("The two readings differ, so give the verdict= you settled on.")
    verdict = verdict or used[0]
    if verdict not in LEVELS:
        raise PlanError("verdict must be none, mild, serious or cant_tell.")
    if verdict in ("mild", "serious") and not action.strip():
        raise PlanError(
            f"Say what you did about it (action=). The plan says: {P.items[item].get('if_fails')}"
        )
    f = lambda v, t: v if v == "not used" else f"{v}: {' '.join(t.split())}"
    return _add(
        P,
        kind="check",
        item=item,
        question=P.question_of(item),
        role="check",
        spec=f"plot {plot}, numbers {numbers}" + (f", on {on}" if on else ""),
        verdict=verdict,
        plot_reading=f(plot, saw),
        number_reading=f(numbers, str(measured)),
        figure=figure,
        lean=" ".join(lean.split()),
        note=action,
        method=method_of(P.items, on or P.items[item].get("model"))
        if P.items[item].get("model") in P.items
        else "",
    )
