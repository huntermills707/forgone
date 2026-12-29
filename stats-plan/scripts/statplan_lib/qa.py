"""Does a data file look right?"""

import csv
import math
import pathlib
import re

from .access import read_file
from .store import NA, PlanError


def _together(R, cols, small):
    """Pairs of category columns that always go together, so their effects can't be told apart."""
    out = []
    for i, x in enumerate(small):
        for y in small[i + 1 :]:
            pairs = {(r[x], r[y]) for r in R if r[x].strip() not in NA and r[y].strip() not in NA}
            n = len(pairs)
            if n >= 2 and n == len({t[0] for t in pairs}) == len({t[1] for t in pairs}):
                out.append(f"{x} and {y} always go together, so their effects can't be told apart")
    return out


MISSING_WORDS = {
    "n/a",
    "na",
    "null",
    "none",
    "nil",
    "missing",
    "unknown",
    "unk",
    "not known",
    "not recorded",
    "-",
    "--",
    "?",
    "#n/a",
    "tbd",
}


def _date(v):
    for name, rx in (
        ("2024-01-31", r"\d{4}-\d{1,2}-\d{1,2}([T ].*)?"),
        ("31/01/2024 or 01/31/2024", r"\d{1,2}/\d{1,2}/\d{2,4}"),
        ("31.01.2024", r"\d{1,2}\.\d{1,2}\.\d{2,4}"),
        ("31 Jan 2024", r"\d{1,2}[- ][A-Za-z]{3,9}[- ]\d{2,4}"),
    ):
        if re.fullmatch(rx, v):
            return name


def _num_or_none(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def cmd_qa(a):
    """Does the file look the part? First rows, types, missing data, mixed values, duplicates. Compares nothing between groups."""
    f = pathlib.Path(a.file)
    if not f.exists():
        raise PlanError(f"{f} doesn't exist.")
    if f.suffix in (".csv", ".tsv", ".txt"):
        with open(f, newline="", encoding="utf-8-sig") as h:
            q = csv.DictReader(h, delimiter="," if f.suffix == ".csv" else "\t", restkey="__extra__")
            R = list(q)
            cols = list(q.fieldnames or [])
        ragged = sum("__extra__" in r or None in r.values() for r in R)
        R = [{c: (r.get(c) or "") for c in cols} for r in R]
    else:
        df = read_file(f)
        cols = [str(c) for c in df.columns]
        ragged = 0
        R = [
            dict(zip(cols, ("" if v != v or v is None else str(v) for v in row)))
            for row in df.itertuples(index=False)
        ]
    if not R:
        raise PlanError(f"{f.name} has no rows.")
    print(f"{f.name}: {len(R)} rows, {len(cols)} columns\n")
    wid = {c: min(18, max(len(c), *(len(r[c]) for r in R[:5]))) for c in cols}
    for l in [{c: c for c in cols}] + R[:5]:
        print("  " + "  ".join(l[c][: wid[c]].ljust(wid[c]) for c in cols))
    print("\nColumns")
    look = []
    small = []
    for c in cols:
        raw = [r[c] for r in R]
        v = [x.strip() for x in raw if x.strip() not in NA]
        u = {}
        for x in v:
            u[x] = u.get(x, 0) + 1
        miss = 1 - len(v) / len(R)
        x = [_num_or_none(t) for t in v]
        nums = [t for t in x if t is not None]
        share = len(nums) / max(len(v), 1)
        num = share == 1 and bool(nums)
        dates = {}
        for t in u:
            k = _date(t)
            if k:
                dates[k] = dates.get(k, 0) + u[t]
        isdate = sum(dates.values()) > 0.5 * max(len(v), 1)
        order = sorted(u, key=(float if num else str))
        if not v:
            d = "empty"
            look.append(f"{c}: empty in every row")
        elif isdate:
            d = f"date, {len(u)} different"
        elif len(u) <= 12:
            d = ", ".join(f"{k} ({u[k]})" for k in order)
        elif num or share > 0.5:
            d = f"number, {min(nums):g} to {max(nums):g}, {len(u)} different"
        else:
            d = f"text, {len(u)} different"
        print(f"  {c}: {d}" + (f". Missing {miss:.1%}" if miss else ""))
        # mixed or suspicious values
        words = {k: n for k, n in u.items() if k.lower() in MISSING_WORDS}
        wn = sum(words.values())
        if words and not (words.keys() <= {k for k in words if k.lower() == "none"} and len(u) <= 12):
            look.append(f"{c}: {wn} value(s) that probably mean missing: {', '.join(words)}")
        if not isdate and 0.5 < share < 1:
            odd = [k for k in u if _num_or_none(k) is None and k not in words]
            if odd:
                look.append(
                    f"{c}: mostly numbers, but {sum(u[k] for k in odd)} value(s) aren't: {', '.join(odd[:6])}{' ...' if len(odd) > 6 else ''}"
                )
        elif not isdate and 0 < share <= 0.5 and share * len(v) >= 1 and len(u) > 2:
            look.append(f"{c}: mostly text, but {len(nums)} value(s) are numbers")
        if len(dates) > 1 or isdate and sum(dates.values()) < len(v) - wn:
            look.append(f"{c}: dates in more than one format, or not all dates: {', '.join(dates)}")
        if isdate and "31/01/2024 or 01/31/2024" in dates:
            look.append(f"{c}: is it day/month or month/day? Confirm")
        same = {}
        for k in u:
            same.setdefault(re.sub(r"[\s_\-.]+", " ", k.lower()).strip(), []).append(k)
        dup = [g for g in same.values() if len(g) > 1] if share < 0.5 else []
        if dup:
            look.append(f"{c}: same value written differently: " + "; ".join(" = ".join(g) for g in dup[:4]))
        short = (
            [
                (k, w)
                for k in u
                if len(k) == 1 and share == 0
                for w in [[t for t in u if len(t) > 3 and t.lower().startswith(k.lower())]]
                if len(w) == 1
            ]
            if len(u) <= 12
            else []
        )
        if short:
            look.append(f"{c}: short and long forms mixed? " + "; ".join(f"{k} = {w[0]}" for k, w in short))
        sp0 = sum(t != t.strip() for t in raw)
        if sp0:
            look.append(f"{c}: {sp0} value(s) with spaces at the start or end")
        if nums and share > 0.5 and not isdate:
            z = sorted(nums)
            core = [t for t in z if t not in CODES]
            hit = {t: nums.count(t) for t in CODES if t in nums}
            far = {
                t: k
                for t, k in hit.items()
                if core
                and (
                    t > max(core) + 0.5 * (max(core) - min(core))
                    or t < min(core) - 0.05 * (max(core) - min(core)) - 1e-9
                )
                and len(set(core)) > 1
            }
            if far:
                look.append(
                    f"{c}: {', '.join(f'{t:g} ({k} times)' for t, k in far.items())} lies outside all other values, and may be a missing-data code"
                )
            rest = [t for t in z if t not in far]
            lo, hi = rest[len(rest) // 4], rest[3 * len(rest) // 4]
            w = hi - lo
            if len(set(rest)) > 12 and w > 0:
                logs = min(rest) > 0 and max(rest) > 10 * rest[len(rest) // 2]
                y = [math.log(t) for t in rest] if logs else rest
                lo, hi = sorted(y)[len(y) // 4], sorted(y)[3 * len(y) // 4]
                w = hi - lo
                ex = [t for t, q in zip(rest, y) if q < lo - 4 * w or q > hi + 4 * w]
                if ex:
                    look.append(
                        f"{c}: {len(ex)} value(s) far from the rest: {', '.join(f'{t:g}' for t in sorted(set(ex), key=lambda t: -abs(t))[:4])}. Real, wrong units, or typing errors?"
                    )
                top = max(((nums.count(t), t) for t in (min(rest), max(rest))), default=(0, 0))
                if top[0] > max(10, 0.05 * len(rest)):
                    look.append(
                        f"{c}: {top[0]} values sit exactly at {top[1]:g}, the edge of the range. A cap or a default?"
                    )
        runs = 1 + sum(p1 != q1 for p1, q1 in zip(v, v[1:])) if v else 0
        whole = not num or all(t == int(t) for t in nums)
        rep = (
            12 < len(u) < 0.7 * len(v)
            and whole
            and not isdate
            and (
                "id" in c.lower().split("_")
                or share == 0
                or num
                and len(v) / len(u) >= 2
                and min(nums) == 1
                and max(nums) <= 1.05 * len(u)
            )
        )
        if rep:
            print(
                f"      repeats, about {len(v) / len(u):.1f} rows each"
                + (", not sorted together" if runs > 1.05 * len(u) else "")
            )
        if 1 < len(u) <= 12 or (not num and 1 < len(u) <= 100) or rep:
            small.append(c)
    seen = {}
    for r in R:
        k = tuple(r[c] for c in cols)
        seen[k] = seen.get(k, 0) + 1
    if len(seen) < len(R):
        look.append(f"{len(R) - len(seen)} row(s) are exact copies of another row")
    if ragged:
        look.append(f"{ragged} row(s) have more or fewer cells than the header")
    look += _together(R, cols, small)
    print("\nWorth a look")
    print("\n".join("  - " + t for t in look) or "  nothing stood out")


CODES = (-1, -9, -99, -999, -9999, 99, 999, 9999, 99999, 888, 8888)
