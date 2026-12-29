"""Arguments as plain text, for languages without JSON: one name=value each.

estimate=-5.2                       a number
spec=sbp6 ~ coach + sbp0            text, taken as it is. No quotes needed
se=   se=.   se=NA                  not given
estimates=@work/sim.csv:b           a column of a CSV file
intervals=@work/sim.csv:low,high    several columns, as pairs
steps=@work/cohort.csv              a whole CSV file, as rows
sensitivity=0.7,0.9                 a list, where the function takes one
versions=stata 18.0, reghdfe 6.12   names and versions
"""

import csv
import inspect
import pathlib

from .store import PlanError

NUMBERS = {"estimate", "se", "low", "high", "p", "n", "truth", "failed", "df_complete", "sd"}
NUMBERS |= {"risk_exposed", "n_exposed", "risk_unexposed", "n_unexposed", "draws", "seed"}
LISTS = {"estimates", "ses", "sensitivity", "specificity", "share_exposed", "share_unexposed", "risk_ratio"}
FLAGS = {"outcome", "explore", "blank_missing", "common", "same"}
EMPTY = ("", ".", "NA", "NaN", "nan", "null", "None", "missing")


def _number(name, v):
    if v.strip() in EMPTY:
        return None
    try:
        return float(v)
    except ValueError:
        raise PlanError(f"{name} must be a number, not '{v}'.")


def _table(name, spec):
    """@file.csv, @file.csv:column or @file.csv:low,high. A colon is only a separator before column names, so C:\\x.csv works."""
    path, _, columns = spec.rpartition(":")
    if not path or not pathlib.Path(path).exists():
        path, columns = spec, ""
    if not pathlib.Path(path).exists():
        raise PlanError(f"{name}: {path} doesn't exist.")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not columns:
        return rows
    want = [c.strip() for c in columns.split(",")]
    miss = [c for c in want if not rows or c not in rows[0]]
    if miss:
        raise PlanError(f"{name}: {path} has no column {', '.join(miss)}.")
    out = [[_number(name, r[c] or "") for c in want] for r in rows]
    return [r[0] for r in out] if len(want) == 1 else out


def _value(name, v):
    if v.startswith("@"):
        return _table(name, v[1:].strip())
    if name in FLAGS:
        if v.strip().lower() not in ("1", "0", "true", "false", "yes", "no", ""):
            raise PlanError(f"{name} must be true or false.")
        return v.strip().lower() in ("1", "true", "yes")
    if name == "versions":
        pairs = [x.rsplit(None, 1) for x in v.split(",") if x.strip()]
        if any(len(x) != 2 for x in pairs):
            raise PlanError("versions must look like: stata 18.0, reghdfe 6.12.3")
        return {a.strip(): b for a, b in pairs}
    if name in LISTS and ("," in v or name in ("estimates", "ses")):
        return [_number(name, x) for x in v.split(",")]
    if name in NUMBERS or name in LISTS:
        return _number(name, v)
    return v


def plain_arguments(function, lines):
    """{name: value} from name=value lines. Empty ones are left out, so the function's own default applies."""
    known, out = set(inspect.signature(function).parameters), {}
    for line in lines:
        if not line.strip():
            continue
        name, eq, v = line.partition("=")
        name, v = name.strip(), v.strip()
        if not eq or name not in known:
            raise PlanError(
                f"'{line.strip()}' should be name=value, where name is one of: {', '.join(sorted(known))}."
            )
        if name in out:
            raise PlanError(f"{name} is given twice.")
        value = _value(name, v)
        if value is not None and value != "":
            out[name] = value
    for name in ("item", "estimate"):  # without a default, because leaving them out must be a decision
        if name in known and name not in out and function.__name__ == "log_fit":
            out[name] = None
    return out
