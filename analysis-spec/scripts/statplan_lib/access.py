"""The gate in front of the data. Outcomes stay hidden until the plan allows them."""

import csv
import hashlib
import math
import pathlib
import re

from .store import ACOLS, NA, PlanError, Project, now, write


def separator(path):
    """What separates the columns of a text file. A .txt file can use either, so its header decides."""
    if path.suffix.lower() != ".txt":
        return "\t" if path.suffix.lower() == ".tsv" else ","
    with open(path, encoding="utf-8-sig") as f:
        return "\t" if "\t" in f.readline() else ","


def read_file(path):
    """A data file as a pandas table. Stata and SAS files keep their raw codes, so nothing depends on value labels."""
    import pandas as pd

    kind = path.suffix.lower()
    if kind == ".dta":
        return pd.read_stata(path, convert_categoricals=False)
    if kind in (".sas7bdat", ".xpt"):
        return pd.read_sas(path, encoding="infer" if kind == ".sas7bdat" else "utf-8")
    if kind in (".tsv", ".txt"):
        return pd.read_csv(path, sep=separator(path))
    return {".parquet": pd.read_parquet, ".xlsx": pd.read_excel, ".xls": pd.read_excel}.get(
        kind, pd.read_csv
    )(path)


def _read(P, item):
    d = P.items.get(item)
    if not d or item[0] != "D":
        raise PlanError(f"{item} is not a data source in the plan.")
    path = P.root / d["file"]
    if not path.exists():
        raise PlanError(
            f"{item}: {d['file']} is missing. Planned fallback: {d.get('fallback') or 'none'}. If you use it or anything else, edit plan.md and record it with `statplan.py amend --type data`."
        )
    return read_file(path), hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _hides(P, item):
    """Outcome events that are rows, not a column: `- hides: code = W19, W18`. Returns (column, values) or None."""
    h = P.items.get(item, {}).get("hides", "")
    if "=" not in h:
        return None
    c, v = h.split("=", 1)
    return c.strip(), {_code(x) for x in v.split(",") if x.strip()}


def _code(v):
    """A code as text. 19, 19.0 and "019" are the same: pandas turns whole numbers into 19.0 when any are missing."""
    t = str(v).strip()
    try:
        x = float(t)
    except ValueError:
        return t
    return str(int(x)) if x.is_integer() else str(x)


def _like(name):
    """Died, died and DIED_ are probably meant to be the same column."""
    return re.sub(r"[\W_]+", "", name.casefold())


def _misspelled(item, outcomes, cols):
    """Columns that differ from an outcome's name only in capitals, spaces or punctuation, so they wouldn't be hidden."""
    return [
        f"{item} has a column '{c}', but `outcome` says '{o}', so it wouldn't be hidden. Write the name exactly as in the file. If both are meant, list both."
        for o in outcomes
        for c in cols
        if o not in cols and c not in outcomes and _like(o) and _like(o) == _like(c)
    ]


def _columns(path):
    """The column names of a data file, or None if they can't be read."""
    try:
        if path.suffix.lower() in (".csv", ".tsv", ".txt"):
            with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
                return next(csv.reader(f, delimiter=separator(path)), [])
        return [str(c) for c in read_file(path).columns]
    except Exception:  # not here yet, or pandas can't open it: reading it for the analysis will say why
        return None


def outcome_names(root, head, items):
    """Outcome names that hide nothing. Returns (misspelled, found nowhere), as sentences."""
    outcomes = [c.strip() for c in head.get("outcome", "").split(",") if c.strip()]
    built = {c.strip() for c in head.get("outcome_built", "").split(",")}
    D = {k: d for k, d in items.items() if k[0] == "D" and d.get("file") and "TODO" not in d["file"]}
    cols = {k: _columns(root / d["file"]) for k, d in D.items()}
    near = [t for k, c in cols.items() if c for t in _misspelled(k, outcomes, c)]
    if not cols or None in cols.values() or any("=" in d.get("hides", "") for d in D.values()):
        return near, []  # it may be in a file that can't be read yet, or be made of the rows that are hidden
    known = {c for v in cols.values() for c in v}
    return near, [
        f"`outcome` lists '{o}', which isn't a column in any data file, so nothing is hidden for it. Correct the name. If your code builds it, add `- outcome_built: {o}`, and list the columns it is built from in `outcome` too."
        for o in outcomes
        if o not in known | built and not any(f"'{o}'" in t for t in near)
    ]


def _need_outcome_names(P, item, cols):
    """Refuse to show data while a wrong outcome name would leave the outcome in plain sight."""
    bad = _misspelled(item, P.outcomes, cols)
    if not bad and not P.version:
        if not P.outcomes:
            raise PlanError(
                "List the outcome column(s) in `- outcome:` in plan.md first, so they can be hidden."
            )
        if not set(P.outcomes) <= set(cols):
            bad = outcome_names(P.root, P.head, P.items)[1]
    if bad:
        raise PlanError(" ".join(bad))


def _log_access(P, item, outcome, why, sha):
    rec = dict(time=now(), plan_version=P.version, item=item, outcome=outcome, why=why, sha=sha)
    if not any(all(str(a[k]) == str(rec[k]) for k in ("item", "outcome", "why", "sha")) for a in P.access):
        write(P.dir / "access.csv", ACOLS, P.access + [rec])


def _in_explore(v, share):
    try:
        v = (
            int(float(v)) if float(v) == int(float(v)) else v
        )  # 7, 7.0 and "7" are the same person, in every language
    except (TypeError, ValueError, OverflowError):
        pass
    return int(hashlib.sha256(f"statplan|{v}".encode()).hexdigest()[:8], 16) / 2**32 < share


def _explore_rows(df, share, by):
    if by not in df:
        raise PlanError(f"split_by column '{by}' isn't in this file, so it can't be split.")
    if df[by].isna().any():
        raise PlanError(
            f"split_by column '{by}' has missing values, so those rows can't be assigned to a part."
        )
    return df[by].map(lambda v: _in_explore(v, share)).astype(bool)


def _gate(P, item, has, outcome, why, part, sha):
    """The rules for opening data, in one place. Returns which rows and columns may be seen: explore, confirm, all or hidden."""
    sp_ = P.split()
    if part not in (None, "", "explore"):
        raise PlanError('part must be "explore" or left out.')
    if part and not sp_:
        raise PlanError(
            "The plan has no exploration split. Set explore_share and split_by in the plan header before locking."
        )
    if part:
        mode = "explore"
    elif outcome:
        P.need_current()
        if not (why or "").strip():
            raise PlanError("Say why the outcome is needed, such as why='fit M1'.")
        if has:
            no = [f"{k}: {t}" for k in P.items if P.confirmatory(k) for ok, t in [P.valid(k)] if not ok]
            if no:
                raise PlanError(
                    "The method hasn't been validated as currently planned, so the outcome stays closed. "
                    + "; ".join(no)
                    + "."
                )
        mode = "confirm" if sp_ and has else "all"
    else:
        mode = "hidden"
    if mode in ("explore", "confirm"):
        P.state["split"] = list(sp_)
        P.save_state()
    _log_access(
        P, item, {"explore": "explore", "hidden": "no"}.get(mode, "yes" if has else "no"), why or "", sha
    )
    return mode, sp_


def load(item, outcome=False, why="", part=None):
    """Read a planned data source. Outcome values stay hidden unless outcome=True; <outcome>_observed shows only missingness.
    With an exploration split, part="explore" gives that part with its outcome at any time, and outcome=True gives only the rest."""
    P = Project()
    df, sha = _read(P, item)
    _need_outcome_names(P, item, [str(c) for c in df.columns])
    has = [c for c in P.outcomes if c in df]
    sp0 = P.split()
    hd = _hides(P, item)
    if hd and hd[0] not in df:
        raise PlanError(f"{item} hides rows by '{hd[0]}', which isn't in the file.")
    ex = _explore_rows(df, *sp0) if sp0 and (part or (outcome and has) or sp0[1] in df) else None
    mode, _ = _gate(P, item, has or (["rows"] if hd else []), outcome, why, part, sha)
    if mode == "hidden" and hd:
        keep = ~df[hd[0]].map(_code).isin(hd[1])
        df = df[keep].reset_index(drop=True)
        ex = ex[keep.to_numpy()].reset_index(drop=True) if ex is not None else None
    if mode == "explore":
        return df[ex].reset_index(drop=True)
    if mode == "confirm":
        return df[~ex].reset_index(drop=True)
    if mode == "all":
        return df
    for c in has:
        df[c + "_observed"] = df[c].notna()
    if ex is not None:
        df["part"] = ex.map({True: "explore", False: "confirm"})
    return df.drop(columns=has)


def _table(P, item):
    """Columns, rows and fingerprint, as text, without pandas. For the command line."""
    d = P.items.get(item)
    if d and item[0] == "D" and pathlib.Path(d["file"]).suffix not in (".csv", ".tsv", ".txt"):
        df, sha = _read(P, item)
        cols = [str(c) for c in df.columns]
        return (
            cols,
            [
                dict(zip(cols, ("" if v != v or v is None else str(v) for v in row)))
                for row in df.itertuples(index=False)
            ],
            sha,
        )
    if not d or item[0] != "D":
        raise PlanError(f"{item} is not a data source in the plan.")
    path = P.root / d["file"]
    if not path.exists():
        raise PlanError(
            f"{item}: {d['file']} is missing. Planned fallback: {d.get('fallback') or 'none'}. If you use it or anything else, edit plan.md and record it with `statplan.py amend --type data`."
        )
    with open(path, newline="", encoding="utf-8-sig") as f:
        q = csv.DictReader(f, delimiter=separator(path))
        R = list(q)
        return list(q.fieldnames), R, hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _shape(vals):
    """vals: text values of one outcome column."""
    v = [x for x in vals if x not in NA]
    d = dict(missing=f"{1 - len(v) / max(len(vals), 1):.1%}", distinct=len({x for x in v}))
    try:
        x = sorted(float(t) for t in v)
    except ValueError:
        x = None
    if x:
        n = len(x)
        m = sum(x) / n
        sd = math.sqrt(sum((t - m) ** 2 for t in x) / max(n - 1, 1))
        med = (x[(n - 1) // 2] + x[n // 2]) / 2
        d.update(
            distinct=len(set(x)),
            whole_numbers=all(t == round(t) for t in x),
            min=x[0],
            median=med,
            mean=round(m, 3),
            max=x[-1],
            sd=round(sd, 3),
            variance_over_mean=round(sd * sd / m, 2) if m > 0 else None,
            zeros=f"{sum(t == 0 for t in x) / n:.1%}",
            skew=round(sum((t - m) ** 3 for t in x) / n / sd**3, 2) if sd else None,
        )
        v = x
    if d["distinct"] <= 8:
        d["values"] = ", ".join(
            f"{k if isinstance(k, str) else format(k, 'g')}: {v.count(k) / len(v):.1%}"
            for k in sorted(set(v))
        )
    return d


def outcome_shape(item):
    """Overall distribution of each outcome, not split by anything else. Enough to choose a model class without seeing effects."""
    import pandas as pd

    return pd.DataFrame(_outcome_shape(item))


def _outcome_shape(item):
    P = Project()
    cols, R, sha = _table(P, item)
    has = [c for c in P.outcomes if c in cols]
    if not has:
        raise PlanError(f"{item} has no outcome columns.")
    _log_access(P, item, "shape", "", sha)
    return {c: _shape([r[c] for r in R]) for c in has}


def write_data(item, outcome=False, why="", explore=False, out=None, blank_missing=False):
    """Write what may be seen of a data source to a CSV file, under the same rules as load(). Returns the file. For any language.
    blank_missing: write NA, NaN and a lone dot as empty cells, for software that would otherwise read the column as text."""
    P = Project()
    cols, R, sha = _table(P, item)
    _need_outcome_names(P, item, cols)
    has = [c for c in P.outcomes if c in cols]
    sp_ = P.split()
    part = "explore" if explore else None
    ex = None
    if sp_ and (sp_[1] in cols or part or (outcome and has)):
        if sp_[1] not in cols:
            raise PlanError(f"split_by column '{sp_[1]}' isn't in this file, so it can't be split.")
        if any(r[sp_[1]] in NA for r in R):
            raise PlanError(
                f"split_by column '{sp_[1]}' has missing values, so those rows can't be assigned to a part."
            )
        ex = [_in_explore(r[sp_[1]], sp_[0]) for r in R]
    hd = _hides(P, item)
    if hd and hd[0] not in cols:
        raise PlanError(f"{item} hides rows by '{hd[0]}', which isn't in the file.")
    mode, _ = _gate(P, item, has or (["rows"] if hd else []), outcome, why, part, sha)
    if mode == "hidden" and hd:
        k = [_code(r[hd[0]]) not in hd[1] for r in R]
        ex = [e for e, q in zip(ex, k) if q] if ex else ex
        R = [r for r, q in zip(R, k) if q]
    if mode == "explore":
        R = [r for r, e in zip(R, ex) if e]
    if mode == "confirm":
        R = [r for r, e in zip(R, ex) if not e]
    if mode == "hidden":
        for i, r in enumerate(R):
            for c in has:
                r[c + "_observed"] = "TRUE" if r.pop(c) not in NA else "FALSE"
            if ex:
                r["part"] = "explore" if ex[i] else "confirm"
        cols = [c for c in cols if c not in has] + [c + "_observed" for c in has] + (["part"] if ex else [])
    out = pathlib.Path(out) if out else P.root / "work" / f"{item}_{mode}.csv"
    out.parent.mkdir(exist_ok=True)
    if blank_missing:
        R = [{c: "" if r[c] in NA else r[c] for c in cols} for r in R]
    write(out, cols, R)
    return str(out)
