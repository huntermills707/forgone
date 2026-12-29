#!/usr/bin/env python3
"""Plan-driven statistical inference: one plan, one amendment log, one model log.

Command line (run anywhere inside the project):
  statplan.py init DIR [--language r] [--openspec]    create a project
  statplan.py qa FILE                  does the file look right? First rows, missing data, mixed values, duplicates. Run this first
  statplan.py causes                   read the arrows in the plan: what to adjust for, and what not to
  statplan.py add STEP                 add a notebook, only when the plan needs it:
                                       hypotheses, cohort, preprocessing, simulation, missing, models, checks
  statplan.py validate                 is the plan complete, and has each method been shown to work?
  statplan.py lock --approved-by NAME  freeze the plan (autonomous mode: --self-review "...")
  statplan.py data D1 [--outcome --why W | --explore]   write what may be seen of D1 to a CSV file (for any language)
  statplan.py call FUNCTION            run a logging or report function, arguments as JSON on standard input (for any language)
  statplan.py models [CLASS]           model classes, and the assumptions each must deal with
  statplan.py status                   plan version, what has been seen, tests run
  statplan.py check [--final]          find problems; --final also checks the report
  statplan.py lock                     freeze plan.md as version 1
  statplan.py amend --type data|assumption|results|error --title T --why W --impact I
                                       record edits made to plan.md since the last version
  statplan.py explain F3 "reason"      explain a repeated or unplanned fit

In notebooks:  import statplan as sp
  sp.load("D1")                             data with the outcome values hidden
  sp.load("D1", outcome=True, why="fit M1") the full data; needs a locked plan, and is logged
  sp.outcome_shape("D1")                    overall outcome distribution only, to help choose a model class
  sp.load("D1", part="explore")             the exploration part, outcome included, if the plan sets explore_share
  sp.log_fit("M1", estimate=, se=, p=, n=, spec=)      sp.log_simulation("M1", truth=, estimates=, ses=)
  sp.log_swap_test("M1", truth=, estimate=, se=)
  sp.log_check("C1", plot=, numbers=, saw=, measured=, figure=, lean=, action=)       sp.pool(estimates, ses)   Rubin's rules
  sp.results_table()  sp.checks_table()  sp.amendments_table()  sp.disclosures()    Markdown for the report

Private state is in .statplan/. This makes honest work easy to show. It can't stop someone reading the raw file elsewhere.
"""
import argparse, csv, datetime, difflib, hashlib, json, math, pathlib, re, shutil, subprocess, sys

NEED = {"H": ["claim", "why", "rival", "source", "decision"], "Q": ["role", "estimand", "why"], "D": ["file", "planned", "fallback"], "E": ["rule", "why"], "V": ["means", "built_from", "wrong_when"], "P": ["step", "why"], "I": ["applies_to", "assumption", "method", "why"],
        "M": ["question", "class", "formula", "why", "rejected", "settings", "validation"], "C": ["model", "assumption", "plot", "numbers", "if_fails"], "S": ["question", "change", "why"]}
COLS = ["id", "time", "plan_version", "kind", "item", "question", "role", "spec", "scale", "n", "estimate", "se", "low", "high", "p", "verdict", "plot_reading", "number_reading", "figure", "lean", "note", "method", "explained", "key"]
ACOLS = ["time", "plan_version", "item", "outcome", "why", "sha"]
TYPES = {"data": "data limitation", "assumption": "repair after a failed assumption check", "results": "prompted by results", "error": "error fix"}

class PlanError(RuntimeError): pass
def now(): return datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def root():
    here = pathlib.Path.cwd().resolve()
    for p in [here, *here.parents]:
        if (p/"plan.md").exists() and (p/".statplan").is_dir(): return p
    raise PlanError("No project found here. Run `statplan.py init DIR` first, or change into the project folder.")
def rows(path):
    if not path.exists(): return []
    with open(path, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def write(path, cols, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(data)
    tmp.replace(path)

def parse(text):
    """Header fields and items. An item is '### M1: title' followed by '- field: value' lines (indent to continue)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S); head, items, cur, last = {}, {}, None, None; dup = []
    for line in text.splitlines():
        m = re.match(r"###\s+([HQDEVPIMCS]\d+)\s*:\s*(.*)", line)
        if m:
            if m[1] in items: dup.append(m[1])
            cur = items[m[1]] = {"title": m[2].strip()}; last = None; continue
        if re.match(r"#{1,3}\s", line): cur = None if line.startswith("## ") else cur; last = None; continue
        m = re.match(r"-\s+([A-Za-z_ ]+?)\s*:\s*(.*)", line)
        if m:
            tgt = cur if cur is not None else (head if not items else None)
            if tgt is not None: last = m[1].strip().lower().replace(" ", "_"); tgt[last] = m[2].strip(); box = tgt
        elif last and line.startswith("  ") and line.strip(): box[last] += " "+line.strip()
        elif not line.strip(): last = None
    return head, items, dup

class Project:
    def __init__(s): s.root = root(); s.dir = s.root/".statplan"; s.reload()
    def reload(s):
        s.text = (s.root/"plan.md").read_text(encoding="utf-8"); s.state = json.loads((s.dir/"state.json").read_text()); s.version = s.state["version"]
        s.locked = (s.dir/f"plan-v{s.version}.md").read_text(encoding="utf-8") if s.version else None
        s.head, s.items, s.dup = parse(s.locked if s.version else s.text); s.log = rows(s.root/"models.csv"); s.access = rows(s.dir/"access.csv")
        s.outcomes = [c.strip() for c in s.head.get("outcome", "").split(",") if c.strip()]
    def save_state(s): (s.dir/"state.json").write_text(json.dumps(s.state, indent=1))
    def drifted(s): return bool(s.version) and s.text.strip() != s.locked.strip()
    def seen(s):
        if any(r["kind"] == "fit" for r in s.log): return "results"
        if any(r["outcome"] == "yes" for r in s.access): return "outcome"
        got = {r["outcome"] for r in s.access}
        return ("predictors" if got else "nothing")+(", the overall outcome distribution" if "shape" in got else "")+(", outcomes in the exploration part" if "explore" in got else "")
    def split(s):
        """(share, id column) for the exploration part, or None. Fixed at first use."""
        sh = s.head.get("explore_share", "")
        if not sh: 
            if s.state.get("split"): raise PlanError("The exploration split was used and then removed from the plan. Restore explore_share and split_by.")
            return None
        try: sh = float(sh)
        except ValueError: raise PlanError("explore_share must be a number between 0 and 1.")
        by = s.head.get("split_by", "")
        if not 0 < sh < 1 or not by: raise PlanError("explore_share must be between 0 and 1, with split_by set to the person or cluster id column.")
        if s.state.get("split") and s.state["split"] != [sh, by]: raise PlanError(f"The split was already used as {s.state['split']}. It can't change now.")
        return sh, by
    def need_current(s):
        if not s.version: raise PlanError("The plan isn't locked yet. Finish plan.md, then run `statplan.py lock`.")
        if s.drifted(): raise PlanError("plan.md has changed since version %d. Record the change with `statplan.py amend` first." % s.version)
    def question_of(s, item): return item if item[0] == "Q" else s.items.get(item, {}).get("question", "").strip() or s.items.get(s.items.get(item, {}).get("model", ""), {}).get("question", "")
    def tainted(s, item): return item in s.state["exploratory"] or s.question_of(item) in s.state["exploratory"]
    def confirmatory(s, item): return item in s.items and item in s.state["tests"] and not s.tainted(item)
    def set_tests(s, items):
        """The confirmatory tests and their families. Called only while no results have been seen, so the count can't shrink or grow afterwards."""
        q = lambda k: items.get(items[k].get("question", ""), {}); s.state["tests"] = {k: q(k).get("family") or "main" for k in items if k[0] == "M" and q(k).get("role", "").lower() == "confirmatory"}

    def valid(s, k): return validation(s, s.items, k)

# ---------- validation ----------
MUST_SIMULATE = ("double-ml", "other")
def method_of(items, k):
    """Fingerprint of everything that decides how a model's number is produced. Reasons and titles don't count."""
    f = lambda i, *ks: [f"{i}.{x}="+" ".join(items[i].get(x, "").lower().split()) for x in ks if items[i].get(x)]
    L = f(k, "question", "class", "formula", "prepare", "postprocess", "uncertainty", "settings")+[x for i in sorted(items) for x in (f(i, "step") if i[0] == "P" else f(i, "applies_to", "method") if i[0] == "I" else f(i, "rule") if i[0] == "E" else f(i, "built_from") if i[0] == "V" else [])]
    return hashlib.sha256("|".join(L).encode()).hexdigest()[:10]
def validation(P, items, k):
    """(ok, text): has the method for model k been shown to work, as currently planned?"""
    v = items[k].get("validation", ""); c = items[k].get("class", "").lower().strip(); T = [r for r in P.log if r["kind"] == "simulation" and r["item"] == k]; now_ = [r for r in T if r["method"] == method_of(items, k)]
    if now_: return now_[-1]["verdict"] == "pass", f"{now_[-1]['id']} {now_[-1]['verdict']}: {now_[-1]['spec']}, {now_[-1]['n']} runs"
    if v.lower().startswith("argued") and c not in MUST_SIMULATE:
        why = v.split(":", 1)[1].strip() if ":" in v else ""
        if len(why.split()) < 4: return False, "`validation: argued:` needs a reason"
        W = [r for r in P.log if r["kind"] == "swap" and r["item"] == k]; cur = [r for r in W if r["method"] == method_of(items, k)]
        if not cur: return False, (f"{W[-1]['id']} tested an earlier version of the method. Run the swap test again" if W else "argued, but no swap test logged yet (log_swap_test)")
        return cur[-1]["verdict"] == "pass", f"argued: {why.rstrip('.')}. Swap test {cur[-1]['id']} {cur[-1]['verdict']}: {cur[-1]['spec']}"
    if v.lower().startswith("argued"): return False, f"class {c} needs a fake-data test. An argument isn't enough"
    if not v.lower().startswith("simulat"): return False, "`validation` must start with `simulation` or `argued: reason`"
    return False, f"{T[-1]['id']} tested an earlier version of the method. Run the fake-data test again" if T else "no fake-data test logged yet (sp.log_simulation)"

# ---------- data access ----------
def _read(P, item):
    import pandas as pd
    d = P.items.get(item)
    if not d or item[0] != "D": raise PlanError(f"{item} is not a data source in the plan.")
    path = P.root/d["file"]
    if not path.exists(): raise PlanError(f"{item}: {d['file']} is missing. Planned fallback: {d.get('fallback') or 'none'}. If you use it or anything else, edit plan.md and record it with `statplan.py amend --type data`.")
    return {".parquet": pd.read_parquet, ".xlsx": pd.read_excel, ".tsv": lambda p: pd.read_csv(p, sep="\t")}.get(path.suffix, pd.read_csv)(path), hashlib.sha256(path.read_bytes()).hexdigest()[:12]
def _hides(P, item):
    """Outcome events that are rows, not a column: `- hides: code = W19, W18`. Returns (column, values) or None."""
    h = P.items.get(item, {}).get("hides", "")
    if "=" not in h: return None
    c, v = h.split("=", 1); return c.strip(), {x.strip() for x in v.split(",") if x.strip()}
def _log_access(P, item, outcome, why, sha):
    rec = dict(time=now(), plan_version=P.version, item=item, outcome=outcome, why=why, sha=sha)
    if not any(all(str(a[k]) == str(rec[k]) for k in ("item", "outcome", "why", "sha")) for a in P.access): write(P.dir/"access.csv", ACOLS, P.access+[rec])
def _in_explore(v, share):
    try: v = int(float(v)) if float(v) == int(float(v)) else v          # 7, 7.0 and "7" are the same person, in every language
    except (TypeError, ValueError, OverflowError): pass
    return int(hashlib.sha256(f"statplan|{v}".encode()).hexdigest()[:8], 16)/2**32 < share
def _explore_rows(df, share, by):
    if by not in df: raise PlanError(f"split_by column '{by}' isn't in this file, so it can't be split.")
    if df[by].isna().any(): raise PlanError(f"split_by column '{by}' has missing values, so those rows can't be assigned to a part.")
    return df[by].map(lambda v: _in_explore(v, share)).astype(bool)
def _gate(P, item, has, outcome, why, part, sha):
    """The rules for opening data, in one place. Returns which rows and columns may be seen: explore, confirm, all or hidden."""
    sp_ = P.split()
    if part not in (None, "", "explore"): raise PlanError('part must be "explore" or left out.')
    if part and not sp_: raise PlanError("The plan has no exploration split. Set explore_share and split_by in the plan header before locking.")
    if part: mode = "explore"
    elif outcome:
        P.need_current()
        if not (why or "").strip(): raise PlanError("Say why the outcome is needed, such as why='fit M1'.")
        if has:
            no = [f"{k}: {t}" for k in P.items if P.confirmatory(k) for ok, t in [P.valid(k)] if not ok]
            if no: raise PlanError("The method hasn't been validated as currently planned, so the outcome stays closed. "+"; ".join(no)+".")
        mode = "confirm" if sp_ and has else "all"
    else: mode = "hidden"
    if mode in ("explore", "confirm"): P.state["split"] = list(sp_); P.save_state()
    _log_access(P, item, {"explore": "explore", "hidden": "no"}.get(mode, "yes" if has else "no"), why or "", sha); return mode, sp_
def load(item, outcome=False, why="", part=None):
    """Read a planned data source. Outcome values stay hidden unless outcome=True; <outcome>_observed shows only missingness.
    With an exploration split, part="explore" gives that part with its outcome at any time, and outcome=True gives only the rest."""
    P = Project(); df, sha = _read(P, item); has = [c for c in P.outcomes if c in df]; sp0 = P.split(); hd = _hides(P, item)
    if hd and hd[0] not in df: raise PlanError(f"{item} hides rows by '{hd[0]}', which isn't in the file.")
    ex = _explore_rows(df, *sp0) if sp0 and (part or (outcome and has) or sp0[1] in df) else None
    mode, _ = _gate(P, item, has or (["rows"] if hd else []), outcome, why, part, sha)
    if mode == "hidden" and hd: keep = ~df[hd[0]].astype(str).isin(hd[1]); df = df[keep].reset_index(drop=True); ex = ex[keep.to_numpy()].reset_index(drop=True) if ex is not None else None
    if mode == "explore": return df[ex].reset_index(drop=True)
    if mode == "confirm": return df[~ex].reset_index(drop=True)
    if mode == "all": return df
    for c in has: df[c+"_observed"] = df[c].notna()
    if ex is not None: df["part"] = ex.map({True: "explore", False: "confirm"})
    return df.drop(columns=has)
NA = ("", "NA", "NaN", "nan", ".")
def _table(P, item):
    """Columns, rows and fingerprint, as text, without pandas. For the command line."""
    d = P.items.get(item)
    if d and item[0] == "D" and pathlib.Path(d["file"]).suffix not in (".csv", ".tsv", ".txt"):
        df, sha = _read(P, item); cols = [str(c) for c in df.columns]; return cols, [dict(zip(cols, ("" if v != v or v is None else str(v) for v in row))) for row in df.itertuples(index=False)], sha
    if not d or item[0] != "D": raise PlanError(f"{item} is not a data source in the plan.")
    path = P.root/d["file"]
    if not path.exists(): raise PlanError(f"{item}: {d['file']} is missing. Planned fallback: {d.get('fallback') or 'none'}. If you use it or anything else, edit plan.md and record it with `statplan.py amend --type data`.")
    with open(path, newline="", encoding="utf-8-sig") as f: q = csv.DictReader(f, delimiter="," if path.suffix == ".csv" else "\t"); R = list(q); return list(q.fieldnames), R, hashlib.sha256(path.read_bytes()).hexdigest()[:12]
def _shape(vals):
    """vals: text values of one outcome column."""
    v = [x for x in vals if x not in NA]; d = dict(missing=f"{1-len(v)/max(len(vals), 1):.1%}", distinct=len({x for x in v}))
    try: x = sorted(float(t) for t in v)
    except ValueError: x = None
    if x:
        n = len(x); m = sum(x)/n; sd = math.sqrt(sum((t-m)**2 for t in x)/max(n-1, 1)); med = (x[(n-1)//2]+x[n//2])/2
        d.update(distinct=len(set(x)), whole_numbers=all(t == round(t) for t in x), min=x[0], median=med, mean=round(m, 3), max=x[-1], sd=round(sd, 3), variance_over_mean=round(sd*sd/m, 2) if m > 0 else None, zeros=f"{sum(t == 0 for t in x)/n:.1%}", skew=round(sum((t-m)**3 for t in x)/n/sd**3, 2) if sd else None); v = x
    if d["distinct"] <= 8: d["values"] = ", ".join(f"{k if isinstance(k, str) else format(k, 'g')}: {v.count(k)/len(v):.1%}" for k in sorted(set(v)))
    return d
def outcome_shape(item):
    """Overall distribution of each outcome, not split by anything else. Enough to choose a model class without seeing effects."""
    import pandas as pd
    return pd.DataFrame(_outcome_shape(item))
def _outcome_shape(item):
    P = Project(); cols, R, sha = _table(P, item); has = [c for c in P.outcomes if c in cols]
    if not has: raise PlanError(f"{item} has no outcome columns.")
    _log_access(P, item, "shape", "", sha); return {c: _shape([r[c] for r in R]) for c in has}

# ---------- model log ----------
def _key(r): return hashlib.sha256("|".join("" if r.get(k) is None else str(r[k]) for k in ("kind", "item", "question", "role", "spec", "scale", "n", "estimate", "se", "p", "verdict", "plot_reading", "number_reading", "method")).encode()).hexdigest()[:12]
def _full(r): return hashlib.sha256("|".join("" if r.get(k) is None else str(r[k]) for k in COLS if k != "explained").encode()).hexdigest()[:16]     # the whole row, so any edit shows
class LogId(str):
    def _ipython_display_(s): pass          # don't echo ids in notebooks
def _add(P, **r):
    r["key"] = _key(r)
    for old in P.log:
        if old["key"] == r["key"]: return LogId(old["id"])          # same result again, e.g. a notebook was re-rendered
    pre = {"explore": "X", "fit": "F", "simulation": "T", "check": "K", "swap": "W"}[r["kind"]]; r["id"] = pre+str(1+sum(o["kind"] == r["kind"] for o in P.log)); r.update(time=now(), plan_version=P.version)
    write(P.root/"models.csv", COLS, P.log+[r]); P.state["log"][r["id"]] = _full(r); P.save_state(); return LogId(r["id"])
def _num(x, d=6): return "" if x is None else float(f"{float(x):.{d}g}")
def log_fit(item, estimate, se=None, p=None, n=None, spec="", low=None, high=None, question=None, fallback=None, note="", part=None, scale=""):
    """Log a fit on real data. item: a planned M or S item, or None with question= for anything unplanned.
    scale: what the estimate is, such as "mean difference" or "log hazard ratio". Anything starting with "log " is shown as a ratio in the results table.
    part="explore": a fit on the exploration part. item may be an H item. It never counts as a result."""
    P = Project()
    if part == "explore":
        if not P.split(): raise PlanError("The plan has no exploration split.")
        if low is None and se is not None: low, high = estimate-1.96*se, estimate+1.96*se
        return _add(P, kind="explore", item=item or "", question=question or "", role="exploration part", spec=" ".join(str(spec).split()), scale=scale, n=n if n is None else int(n), estimate=_num(estimate), se=_num(se), low=_num(low), high=_num(high), p=_num(p), note=note)
    P.need_current()
    if item and (item not in P.items or item[0] not in "MS"): raise PlanError(f"{item} is not a model (M) or sensitivity (S) item in the plan. For unplanned work use log_fit(None, question='Q1', ...).")
    if item and item[0] == "M" and not P.valid(item)[0]: raise PlanError(f"{item} isn't validated as currently planned: {P.valid(item)[1]}.")
    q = P.question_of(item) if item else question
    if not q or q not in P.items: raise PlanError("Give question='Q1' (a question in the plan) for an unplanned fit.")
    role = "exploratory"
    if item and item[0] == "S" and not P.tainted(item): role = "sensitivity"
    if item and P.confirmatory(item): role = "confirmatory"
    if fallback:
        c = P.items.get(fallback, {})
        if fallback[0] != "C" or c.get("model") != item: raise PlanError(f"{fallback} is not a planned check of {item}.")
        k = [r for r in P.log if r["kind"] == "check" and r["item"] == fallback]
        if not k or k[-1]["verdict"] not in ("mild", "serious"): raise PlanError(f"{fallback} hasn't been logged as failing, so its fallback can't be used yet.")
        note = (f"planned fallback {fallback}. "+note).strip()
    if low is None and se is not None: low, high = estimate-1.96*se, estimate+1.96*se
    return _add(P, kind="fit", item=item or ("exploratory" if P.items[q].get("role", "").lower() == "exploratory" else "unplanned"), question=q, role=role, spec=" ".join(str(spec).split()), scale=scale, n=n if n is None else int(n), estimate=_num(estimate), se=_num(se), low=_num(low), high=_num(high), p=_num(p), note=note, method=method_of(P.items, item) if item and item[0] == "M" else "")
def validation_status(item):
    """One line for a notebook: how this model's method was validated, as currently planned."""
    P = Project(); items = P.items if P.version else parse(P.text)[1]; ok, t = validation(P, items, item); print(f"{item} {'is' if ok else 'is NOT'} validated. {t}")
def method_id(item):
    """Changes whenever the planned method changes. Put it in the file name of saved simulation results, so old ones are never reused."""
    P = Project(); return method_of(P.items, item)
def log_simulation(item, truth, estimates, ses=None, intervals=None, note=""):
    """Log a fake-data test: does the whole planned method (prepare, fit, postprocess, uncertainty) recover a known answer?
    Give ses, or intervals as (low, high) pairs for a bootstrap. Needs 100 runs or more."""
    P = Project(); e = [float(x) for x in estimates]
    if item not in P.items or item[0] != "M": raise PlanError(f"{item} is not a model (M) in the plan.")
    if P.drifted(): raise PlanError("plan.md has unrecorded edits. Run `statplan.py amend` first, so the test belongs to the current method.")
    if len(e) < 100: raise PlanError("Use 100 runs or more. Fewer can't show whether intervals cover the truth.")
    if ses is None and intervals is None: raise PlanError("Give ses= or intervals=. An estimate can be right while its interval is wrong.")
    if not truth: raise PlanError("Use a known effect that isn't zero. With zero, a flipped sign or swapped group can't be seen.")
    m = sum(e)/len(e); sd = math.sqrt(sum((x-m)**2 for x in e)/(len(e)-1)); mc = sd/math.sqrt(len(e)); bias = m-truth
    iv = intervals if intervals is not None else [(x-1.96*float(b), x+1.96*float(b)) for x, b in zip(e, ses)]
    if len(iv) != len(e): raise PlanError("estimates and ses/intervals have different lengths.")
    cov = sum(lo <= truth <= hi for lo, hi in iv)/len(e); power = sum(lo > 0 or hi < 0 for lo, hi in iv)/len(e)
    ok = (abs(bias) <= max(3*mc, .05*abs(truth))) and cov >= .95-max(.03, 3*math.sqrt(.0475/len(e)))
    txt = f"truth {truth:g}, mean {m:.4g}, bias {bias:+.3g} (Monte Carlo error {mc:.2g}), 95% interval coverage {cov:.0%}, interval excludes zero {power:.0%}"
    t = _threshold(P, P.question_of(item)) if P.version else _threshold(type("X", (), {"items": P.items}), P.items[item].get("question"))
    if t is not None:
        lg = "log " in P.items[item].get("settings", "").lower() and t > 0; u = math.log(t) if lg else t; txt += f", interval clears the smallest effect that matters {sum(_verdict(lo, hi, u, 0).startswith('clears') for lo, hi in iv)/len(e):.0%}"
    return _add(P, kind="simulation", item=item, question=P.question_of(item), role="simulation", spec=txt, n=len(e), verdict="pass" if ok else "fail", note=note, method=method_of(P.items, item))
def log_swap_test(item, truth, estimate, se, note=""):
    """One large fake dataset with a known, strong effect, run through the planned code. Catches flipped signs, swapped groups or event levels,
    wrong scales and forgotten offsets. The effect must be at least 8 standard errors from zero, so a swap can't look like a pass."""
    P = Project(); truth, estimate, se = float(truth), float(estimate), float(se)
    if P.drifted(): raise PlanError("plan.md has unrecorded edits. Run `statplan.py amend` first, so the test belongs to the current method.")
    if item not in P.items or item[0] != "M": raise PlanError(f"{item} is not a model (M) in the plan.")
    if not se > 0 or not math.isfinite(estimate): raise PlanError("estimate and se must be finite, and se above 0.")
    if abs(truth) < 8*se: raise PlanError(f"The known effect ({truth:g}) is too small next to its standard error ({se:.3g}) to tell a swap from noise. Simulate more rows or a stronger effect.")
    ok = abs(estimate-truth) <= 4*se; why = "" if ok else " WRONG SIGN: check event level, reference group and the order of the contrast." if estimate*truth < 0 else " Wrong size: check the scale, offset and units."
    return _add(P, kind="swap", item=item, question=P.question_of(item), role="swap test", spec=f"truth {truth:.4g}, estimate {estimate:.4g} (standard error {se:.2g})."+why, n="", verdict="pass" if ok else "fail", note=note, method=method_of(P.items, item))
LEVELS = ("none", "mild", "serious", "cant_tell")
def log_check(item, plot, numbers, saw="", measured="", figure="", lean="", verdict=None, action=""):
    """Log an assumption check, read two ways.
    plot, numbers: none, mild, serious, cant_tell or "not used". saw: what the figure shows, and where. measured: size, against noise.
    figure: the image, inside work/. lean: which reading decided and why, needed when they differ or only one was used.
    verdict: needed when they differ. action: what you did about a problem."""
    P = Project()
    if item not in P.items or item[0] != "C": raise PlanError(f"{item} is not a planned check (C) item.")
    for n, v in (("plot", plot), ("numbers", numbers)):
        if v not in (*LEVELS, "not used"): raise PlanError(f"{n} must be none, mild, serious, cant_tell or 'not used'.")
    used = [v for v in (plot, numbers) if v != "not used"]
    if not used: raise PlanError("Use the plot, the numbers or both.")
    if plot != "not used":
        if len(saw.split()) < 3: raise PlanError("saw= must say what the figure shows and where, such as 'smoother bends up above age 70'.")
        if not figure or not (P.root/figure).exists(): raise PlanError("figure= must point to the saved image, such as work/c1.png, so a reviewer can look at it.")
    if numbers != "not used" and not measured.strip(): raise PlanError("measured= must give the size, and what noise alone would give.")
    if (len(set(used)) > 1 or len(used) == 1) and len(lean.split()) < 4: raise PlanError("The two readings differ. Say which one you lean on and why (lean=)." if len(used) > 1 else "Only one reading was used. Say why the other wouldn't help (lean=).")
    if len(set(used)) > 1 and verdict is None: raise PlanError("The two readings differ, so give the verdict= you settled on.")
    verdict = verdict or used[0]
    if verdict not in LEVELS: raise PlanError("verdict must be none, mild, serious or cant_tell.")
    if verdict in ("mild", "serious") and not action.strip(): raise PlanError(f"Say what you did about it (action=). The plan says: {P.items[item].get('if_fails')}")
    f = lambda v, t: v if v == "not used" else f"{v}: {' '.join(t.split())}"
    return _add(P, kind="check", item=item, question=P.question_of(item), role="check", spec=f"plot {plot}, numbers {numbers}", verdict=verdict, plot_reading=f(plot, saw), number_reading=f(numbers, str(measured)), figure=figure, lean=" ".join(lean.split()), note=action, method=method_of(P.items, P.items[item].get("model")) if P.items[item].get("model") in P.items else "")
def checks_table():
    P = Project(); K = [r for r in P.log if r["kind"] == "check"]; last = {r["item"]: r["id"] for r in K}
    L = ["| Check | Assumption | Plot | Numbers | Verdict | Decided by, and action |", "|------|----------------|----------------------|----------------------|--------|--------------------|"]
    for r in sorted(K, key=lambda r: list(last).index(r["item"])):
        k = r["item"]; L.append(f"| {k} ({P.items.get(k, {}).get('model', '')}){'' if last[k] == r['id'] else ', earlier model or reading'} | {P.items.get(k, {}).get('assumption', '')} | {r['plot_reading'].replace('|', ';')} | {r['number_reading'].replace('|', ';')} | {r['verdict']} | {'. '.join(x.rstrip('.') for x in (r['lean'] or 'both agree', r['note']) if x).replace('|', ';')} |")
    return "\n".join(L) if K else "No checks logged."
def pool(estimates, ses, df_complete=None):
    """Rubin's rules with the Barnard-Rubin degrees of freedom."""
    import numpy as np; from scipy.stats import t
    q, u = np.asarray(estimates, float), np.asarray(ses, float)**2; m = len(q); b = q.var(ddof=1); T = u.mean()+(1+1/m)*b; lam = (1+1/m)*b/T if T else 0
    df = (m-1)/lam**2 if lam > 1e-12 else np.inf
    if df_complete: obs = (df_complete+1)/(df_complete+3)*df_complete*(1-lam); df = 1/(1/df+1/obs) if np.isfinite(df) else obs
    s = math.sqrt(T); c = t.ppf(.975, df); return dict(estimate=q.mean(), se=s, low=q.mean()-c*s, high=q.mean()+c*s, p=2*t.sf(abs(q.mean())/s, df), df=float(df), missing_info=float(lam))

# ---------- who is in the study ----------
def cohort(d, steps, id=None, by=None):
    """Apply eligibility rules in order and count who is left. steps: [("E1: adults", lambda d: d.age >= 18), ...], True = keep.
    id: the person column, when people have several rows. by: exposure column, to count each group. Returns the rows kept."""
    n = lambda x: x[id].nunique() if id else len(x); g = lambda x: {str(k): int(v) for k, v in (x.groupby(by)[id].nunique() if id else x.groupby(by).size()).items()} if by else {}
    out = [dict(step="Start", left=int(n(d)), dropped=0, rows=len(d), groups=g(d))]
    for name, rule in steps:
        k = (rule(d) if callable(rule) else rule.reindex(d.index)); k = k.fillna(False).astype(bool); e = d[k]; out.append(dict(step=name, left=int(n(e)), dropped=int(n(d)-n(e)), rows=len(e), groups=g(e))); d = e
    P = Project(); (P.root/"work").mkdir(exist_ok=True); (P.root/"work"/"cohort.json").write_text(json.dumps(out, indent=1)); return d
def _cohort():
    f = Project().root/"work"/"cohort.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
def cohort_table():
    C = _cohort()
    if not C: return "No eligibility rules were applied."
    G = list(C[-1].get("groups") or {}); L = ["| Step | Dropped | Left |"+"".join(f" {k} |" for k in G), "|------------------------------|---------|---------|"+"---------|"*len(G)]
    return "\n".join(L+[f"| {c['step']} | {c['dropped']:,} | {c['left']:,} |"+"".join(f" {(c.get('groups') or {}).get(k, 0):,} |" for k in G) for c in C])
def cohort_figure(out="work/cohort.png"):
    """Flow diagram of the cohort, for a paper."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, textwrap
    C = _cohort()
    if not C: raise PlanError("No cohort yet. Run cohort() first.")
    P = Project(); G = C[-1].get("groups") or {}; n = len(C)+bool(G); fig, ax = plt.subplots(figsize=(8, 1.15*n+.4)); ax.set(xlim=(0, 10), ylim=(-n+.45, .6)); ax.axis("off"); box = dict(boxstyle="round,pad=.45", fc="white", ec="#4477aa"); red = dict(box, ec="#999999")
    for i, c in enumerate(C):
        ax.text(2.6, -i, f"{'All records' if i == 0 else 'Left'}: {c['left']:,}", ha="center", va="center", bbox=box, fontsize=10)
        if i: ax.annotate("", (2.6, -i+.27), (2.6, -i+.73), arrowprops=dict(arrowstyle="->", color="#666666")); ax.annotate("", (4.9, -i+.5), (2.6, -i+.5), arrowprops=dict(arrowstyle="->", color="#999999")); ax.text(5, -i+.5, textwrap.fill(f"Dropped {c['dropped']:,}. Kept only: {c['step']}", 52), va="center", bbox=red, fontsize=8.5)
    for j, (k, v) in enumerate(G.items()): x = 2.6+(j-(len(G)-1)/2)*2.9; ax.text(x, -n+1, f"{k}: {v:,}", ha="center", va="center", bbox=box, fontsize=10); ax.annotate("", (x, -n+1.27), (2.6, -n+1.73), arrowprops=dict(arrowstyle="->", color="#666666"))
    fig.savefig(P.root/out, dpi=110, bbox_inches="tight"); plt.close(fig); return str(P.root/out)
def baseline(d, by, cols, weights=None):
    """Baseline table: each group's values and the standardized difference (0.1 or more is worth a look). No p-values: they answer another question.
    Numbers: mean (SD), or median [quartiles] if clearly skewed. Categories: count (%). Two groups give a difference column."""
    import numpy as np, pandas as pd
    lev = sorted(d[by].dropna().unique()); W = d[weights].astype(float) if weights else pd.Series(1., index=d.index); G = [d[by] == l for l in lev]; rows = []; num = lambda c: pd.api.types.is_numeric_dtype(d[c]) and d[c].nunique() > 2
    f = lambda v: f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.1f}" if abs(v) >= 10 else f"{v:.2f}"
    rows.append(["People"+(" (weighted)" if weights else ""), *[f"{W[g].sum():,.0f}" for g in G], "", ""])
    for c in cols:
        ok = d[c].notna(); miss = f"{(~ok).mean():.1%}" if (~ok).any() else ""
        if num(c):
            x = d[c].astype(float); m = [np.average(x[g & ok], weights=W[g & ok]) for g in G]; v = [np.average((x[g & ok]-a)**2, weights=W[g & ok]) for g, a in zip(G, m)]; z = x[ok]; sk = abs(((z-z.mean())**3).mean()/z.std(ddof=0)**3) > 1.5 and not weights
            cell = [f"{f(x[g].median())} [{f(x[g].quantile(.25))} to {f(x[g].quantile(.75))}]" if sk else f"{f(a)} ({f(math.sqrt(b))})" for g, a, b in zip(G, m, v)]; k = [((g & ok).sum()-1)/max((g & ok).sum(), 1) for g in G]
            s = abs(m[1]-m[0])/math.sqrt((v[0]/k[0]+v[1]/k[1])/2) if len(lev) == 2 and v[0]+v[1] > 0 else None
            rows.append([c+(", median [quartiles]" if sk else ", mean (SD)"), *cell, "" if s is None else f"{s:.2f}", miss])
        else:
            L = sorted(d[c].dropna().unique()); yes = len(L) == 2 and set(map(str, L)) <= {"0", "1", "0.0", "1.0", "True", "False"}; q = np.array([[np.average(d.loc[g & ok, c] == l, weights=W[g & ok]) for l in L] for g in G]); s = None
            if len(lev) == 2 and len(L) > 1: a, b = q[0][1:], q[1][1:]; S = (np.diag(a)-np.outer(a, a)+np.diag(b)-np.outer(b, b))/2; s = math.sqrt(max((b-a)@np.linalg.pinv(S)@(b-a), 0))
            for j, l in enumerate(L):
                if yes and j == 0: continue
                rows.append([c+", n (%)" if yes else f"{c}: {l}, n (%)", *[f"{(W[g & ok]*(d.loc[g & ok, c] == l)).sum():,.0f} ({q[i][j]:.1%})" for i, g in enumerate(G)], "" if s is None or j != int(yes) else f"{s:.2f}", miss if j == int(yes) else ""])
    return pd.DataFrame(rows, columns=["", *[str(l) for l in lev], "Std. difference", "Missing"]).set_index("")

# ---------- what causes what ----------
def _arrows(text):
    """Lines such as `age, frailty -> treated` in the plan. A name followed by * isn't in the data."""
    E, hid = set(), set(); text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for l in text.splitlines():
        m = re.match(r"^\s*[-*]?\s*([\w*, ]+?)\s*->\s*([\w*, ]+?)\s*$", l)
        if not m: continue
        a, b = ([x.strip() for x in t.split(",") if x.strip()] for t in m.groups())
        for x in a+b: hid |= {x.rstrip("*")} if x.endswith("*") else set()
        E |= {(x.rstrip("*"), y.rstrip("*")) for x in a for y in b}
    return E, hid
def _down(E, x):
    out, todo = set(), [x]
    while todo:
        k = todo.pop(); new = {b for a, b in E if a == k}-out; out |= new; todo += new
    return out
def _blocked(E, x, y, Z):
    """Is every non-causal path from x to y closed by Z? (Back-door check: moral graph of the ancestors, without x's own arrows.)"""
    F = {(a, b) for a, b in E if a != x}; up = lambda S: S | {a for s in S for a in {n for e in F for n in e} if s in _down(F, a)}; A = up({x, y, *Z}); F = {(a, b) for a, b in F if a in A and b in A}; N = {frozenset(e) for e in F}
    for c in A: pa = [a for a, b in F if b == c]; N |= {frozenset((p, q)) for i, p in enumerate(pa) for q in pa[i+1:]}
    seen, todo = {x}, [x]
    while todo:
        k = todo.pop()
        for e in N:
            if k in e:
                o = next(iter(e-{k}), k)
                if o == y: return False
                if o not in seen and o not in Z: seen.add(o); todo.append(o)
    return True
def _causes(text, x, y, Z=None):
    import itertools
    E, hid = _arrows(text); nodes = {n for e in E for n in e}
    if any(n in _down(E, n) for n in nodes): raise PlanError("The arrows run in a circle. Split a variable by time, such as pain_before and pain_after.")
    for n in (x, y):
        if n not in nodes: raise PlanError(f"No arrow mentions '{n}'.")
    late = _down(E, x); can = sorted(nodes-late-{x, y}-hid); H = hid-late-{x, y}
    def smallest(extra):
        good = []
        for k in range(len(can)+1):
            for S in itertools.combinations(can, k):
                if not any(set(g) <= set(S) for g in good) and _blocked(E, x, y, set(S) | extra): good.append(S)
            if len(good) >= 6 or k >= 8: break
        return good
    good = smallest(set()); part = smallest(H) if not good and H else []
    out = dict(enough=[list(g) for g in good], best=[list(g) for g in part], after_exposure=sorted(late-{y}), unrecorded=sorted(hid), notes=[])
    if not good: out["notes"].append("No set of recorded variables closes every non-causal path"+(f", because of {', '.join(sorted(H))}. Say so, and see bias.md." if H else "."))
    if Z is not None:
        Z = {z for z in Z}; unk = Z-nodes; Z &= nodes
        if unk: out["notes"].append(f"Not in the arrows: {', '.join(sorted(unk))}. Why adjust for them?")
        if Z & late: out["notes"].append(f"Comes after the exposure, so adjusting for it removes or distorts part of the effect: {', '.join(sorted(Z & late))}.")
        out["closes"] = not (Z & late) and _blocked(E, x, y, Z)
        if not out["closes"] and not Z & late and part and _blocked(E, x, y, Z | H): out["closes"] = None; out["notes"].append(f"Closes every path except those through {', '.join(sorted(H))}, which isn't recorded.")
        elif not out["closes"] and not Z & late:
            if part: good = part
            add = [sorted(set(g)-Z) for g in good if _blocked(E, x, y, Z | set(g) | (H if part else set()))]; out["notes"].append("A non-causal path stays open."+(f" Adding {' + '.join(min(add, key=len))} would close it." if add and min(add, key=len) else ""))
            opened = [z for z in sorted(Z) if _blocked(E, x, y, Z-{z})]
            if opened: out["notes"].append(f"Adjusting for {', '.join(opened)} opens a path that was closed (a common effect of two causes). Leave it out.")
    return out
def causes_figure(out="work/causes.png"):
    """Draw the arrows in the plan."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    P = Project(); E, hid = _arrows(P.text); N = sorted({n for e in E for n in e})
    if not E: raise PlanError("The plan has no arrows, such as `age -> treated`.")
    Q = [d for k, d in P.items.items() if k[0] == "Q" and d.get("exposure")] or [d for d in parse(P.text)[1].values() if d.get("exposure")]; x0, y0 = (Q[0].get("exposure"), Q[0].get("outcome_variable")) if Q else (None, None); hot = {x0, y0}-{None}
    lay = {}
    def depth(n):
        if n not in lay: lay[n] = 1+max([depth(a) for a, b in E if b == n and a != n], default=-1)
        return lay[n]
    late = _down(E, x0)-{y0} if x0 in N else set(); top = [n for n in N if n not in hot | late]; [depth(n) for n in top]; levels = sorted({lay[n] for n in top}); wide = max([len([n for n in top if lay[n] == l]) for l in levels]+[2]); span = max(5., 2.3*(wide-1)+1.5); pos = {}
    import random
    g = random.Random(1); fixed = {**({x0: (0., 0.)} if x0 in N else {}), **({y0: (span, 0.)} if y0 in N else {}), **{n: ((j+1)/(len(late)+1)*span, -1.1) for j, n in enumerate(sorted(late))}}; half = {n: .075*len(n)+.22 for n in N}
    def through(pos):
        """Arrows that run through a box they don't belong to, and boxes that touch."""
        k = 0
        for a, b in E:
            (ax_, ay), (bx, by) = pos[a], pos[b]
            for n in N:
                if n in (a, b): continue
                x, y = pos[n]
                for t in (i/24 for i in range(25)):
                    if abs(ax_+t*(bx-ax_)-x) < half[n]+.08 and abs(ay+t*(by-ay)-y) < .3: k += 1; break
        return k+sum(5 for n in N for m in N if n < m and abs(pos[n][1]-pos[m][1]) < .5 and abs(pos[n][0]-pos[m][0]) < half[n]+half[m]+.15)
    best = (10**9, None); wide_ = span+1.6
    for start in range(12):                               # several starts, each improved by moving one box at a time
        q = dict(fixed)
        for i, l in enumerate(reversed(levels)):          # causes above, the earliest at the top
            row = [n for n in top if lay[n] == l]; g.shuffle(row)
            for j, n in enumerate(row): q[n] = ((j+.5)/len(row)*wide_-.8, 1.45*(i+1)+g.uniform(-.3, .3))
        k = through(q)
        for _ in range(500):
            if not k or not top: break
            n = g.choice(top); i = list(reversed(levels)).index(lay[n]); t = {**q, n: (g.uniform(-1.6, wide_), 1.45*(i+1)+g.uniform(-.6, .6))}; kt = through(t)
            if kt <= k: q, k = t, kt
        if k < best[0]: best = (k, q)
        if k == 0: break
    pos = best[1]
    fig, ax = plt.subplots(figsize=(max(6, 1.25*span+2), 1.25*len(levels)+1.6+(1 if late else 0)))
    tx = {n: ax.text(x, y, n.replace("_", " "), ha="center", va="center", fontsize=10, zorder=5, bbox=dict(boxstyle="round,pad=.4", fc="#dfe9f5" if n in hot else "white", ec="#4477aa" if n in hot else "#888888", ls="--" if n in hid else "-")) for n, (x, y) in pos.items()}
    X, Y = zip(*pos.values()); ax.set(xlim=(min(X)-1.1, max(X)+1.1), ylim=(min(Y)-.6, max(Y)+.6)); ax.axis("off"); fig.canvas.draw()
    for a, b in E: ax.annotate("", pos[b], pos[a], arrowprops=dict(arrowstyle="-|>", color="#4477aa" if {a, b} == hot else "#888888", lw=2.2 if {a, b} == hot else 1.1, mutation_scale=13, patchA=tx[a].get_bbox_patch(), patchB=tx[b].get_bbox_patch(), shrinkA=1, shrinkB=3), zorder=6)
    fig.savefig(P.root/out, dpi=110, bbox_inches="tight"); plt.close(fig); return str(P.root/out)

# ---------- hidden bias, in numbers ----------
def evalue(estimate, low, high, scale, common=False, sd=None):
    """How strongly would something unrecorded have to be tied to both exposure and outcome (risk ratio) to explain the result away?
    scale: risk ratio, rate ratio, hazard ratio, odds ratio (common=True if over about 15% have the outcome), or mean difference (give sd). Ratios, not logs."""
    if scale == "mean difference":
        if not sd: raise PlanError("Give sd=, the outcome's standard deviation.")
        rr = [math.exp(.91*v/sd) for v in (estimate, low, high)]
    else:
        if min(estimate, low, high) <= 0: raise PlanError("Give ratios, not logs.")
        if scale not in ("risk ratio", "rate ratio", "hazard ratio", "odds ratio"): raise PlanError("scale must be risk ratio, rate ratio, hazard ratio, odds ratio or mean difference.")
        g = (lambda v: math.sqrt(v)) if common and scale == "odds ratio" else (lambda v: (1-.5**math.sqrt(v))/(1-.5**math.sqrt(1/v))) if common and scale == "hazard ratio" else (lambda v: v); rr = [g(v) for v in (estimate, low, high)]
    e = lambda v: (lambda w: w+math.sqrt(w*(w-1)))(v if v >= 1 else 1/v); near = rr[1] if rr[0] >= 1 else rr[2]; crosses = rr[1] <= 1 <= rr[2]
    return dict(estimate=round(e(rr[0]), 2), interval=1.0 if crosses else round(e(near), 2))
def hidden_confounder(estimate, low, high, share_exposed, share_unexposed, risk_ratio):
    """Result corrected for one unrecorded yes/no cause: its share in each group, and how much it multiplies the outcome's risk. Lists try every combination."""
    L = lambda v: list(v) if isinstance(v, (list, tuple)) else [v]; out = []
    for a in L(share_exposed):
        for b in L(share_unexposed):
            for r in L(risk_ratio): k = (r*a+1-a)/(r*b+1-b); out.append({"share, exposed": a, "share, unexposed": b, "its risk ratio": r, "corrected": round(estimate/k, 3), "low": round(low/k, 3), "high": round(high/k, 3)})
    return out
def misrecorded_outcome(risk_exposed, n_exposed, risk_unexposed, n_unexposed, sensitivity, specificity, same=True, draws=20000, seed=1):
    """Risk ratio and difference if the outcome is recorded imperfectly. sensitivity, specificity: a value or a (low, high) range.
    same=False draws them separately for each group, as when one group is watched more closely. Includes sampling error."""
    import random; g = random.Random(seed); pick = lambda v: g.uniform(*v) if isinstance(v, (list, tuple)) else v; R, D = [], []; bad = 0
    for _ in range(draws):
        s, c = pick(sensitivity), pick(specificity); s0, c0 = (s, c) if same else (pick(sensitivity), pick(specificity)); q = [min(max(g.gauss(p, math.sqrt(p*(1-p)/n)), 0), 1) for p, n in ((risk_exposed, n_exposed), (risk_unexposed, n_unexposed))]; t = [(q[0]+c-1)/(s+c-1) if s+c > 1 else -1, (q[1]+c0-1)/(s0+c0-1) if s0+c0 > 1 else -1]
        if not all(0 < x < 1 for x in t): bad += 1; continue
        R.append(t[0]/t[1]); D.append(t[0]-t[1])
    if bad > .2*draws: raise PlanError(f"{bad/draws:.0%} of the draws are impossible: with that specificity there would be more false cases than recorded ones. Use a higher specificity.")
    R.sort(); D.sort(); q = lambda v, p: round(v[int(p*(len(v)-1))], 4); return dict(risk_ratio=q(R, .5), rr_low=q(R, .025), rr_high=q(R, .975), risk_difference=q(D, .5), rd_low=q(D, .025), rd_high=q(D, .975), impossible_draws=f"{bad/draws:.1%}")

# ---------- post-processing and uncertainty ----------
def contrast(fit, df, a, b, measure="difference"):
    """Average prediction with everyone set to `a` against everyone set to `b`, e.g. contrast(fit, df, dict(x=1), dict(x=0)).
    fit: a statsmodels formula fit. Uses the fit's own (robust, clustered) covariance through the delta method. measure: difference or ratio.
    The interval is for people like those in df. Bootstrap if they should count as a random sample."""
    import numpy as np; from scipy.stats import norm
    if measure not in ("difference", "ratio"): raise PlanError("measure must be difference or ratio.")
    from patsy import dmatrix
    info = getattr(fit.model.data, "design_info", None) or getattr(fit.model.data, "model_spec", None)
    if info is None: raise PlanError("contrast() needs a model fitted with a formula.")
    X = [np.asarray(dmatrix(info, df.assign(**v), return_type="dataframe")) for v in (a, b)]; th = np.asarray(fit.params, float); V = np.asarray(fit.cov_params(), float)
    if len(X[0]) != len(df): raise PlanError("df has missing values in the model's variables. Pass the rows used in the fit.")
    mean = lambda t, x: float(np.mean(fit.model.predict(t, x))); g = (lambda t: math.log(mean(t, X[0])/mean(t, X[1]))) if measure == "ratio" else (lambda t: mean(t, X[0])-mean(t, X[1]))
    h = 1e-5*np.maximum(1, abs(th)); J = np.array([(g(th+h[i]*np.eye(len(th))[i])-g(th-h[i]*np.eye(len(th))[i]))/(2*h[i]) for i in range(len(th))])
    est, se = g(th), math.sqrt(J@V@J); return dict(estimate=est, se=se, low=est-1.96*se, high=est+1.96*se, p=2*norm.sf(abs(est/se)), scale="log risk ratio" if measure == "ratio" else "difference", at_a=mean(th, X[0]), at_b=mean(th, X[1]))
def bootstrap(df, fn, by=None, n=1000, seed=1, null=0):
    """Percentile bootstrap of fn(data) -> number. by: the unit that was sampled (person, clinic); its rows stay together.
    fn must redo every step that used the data: imputation, selection, weights, fitting, post-processing."""
    import numpy as np
    rng = np.random.default_rng(seed); est = float(fn(df)); out = []; bad = 0
    if by: codes = df[by].factorize()[0]; order = np.argsort(codes, kind="stable"); start = np.r_[0, np.cumsum(np.bincount(codes))]; G = len(start)-1
    for _ in range(n):
        if by:
            pick = rng.integers(0, G, G); idx = np.concatenate([order[start[g]:start[g+1]] for g in pick]); d = df.iloc[idx].reset_index(drop=True); d[by] = np.repeat(np.arange(G), [start[g+1]-start[g] for g in pick])     # a unit drawn twice becomes two units
        else: d = df.iloc[rng.integers(0, len(df), len(df))].reset_index(drop=True)
        try: v = float(fn(d))
        except Exception: v = math.nan
        if math.isfinite(v): out.append(v)
        else: bad += 1
    if bad > .02*n: raise PlanError(f"{bad} of {n} bootstrap samples failed. Leaving them out would bias the interval. Simplify the model, or use another method.")
    out = np.array(out); lo, hi = np.quantile(out, [.025, .975]); tail = min((out <= null).sum(), (out >= null).sum())
    return dict(estimate=est, se=float(out.std(ddof=1)), low=float(lo), high=float(hi), p=min(1, 2*(tail+1)/(len(out)+1)), failed=bad)

# ---------- summaries ----------
def current_fits(P):
    cur = {}
    for r in P.log:
        if r["kind"] == "fit" and r["role"] in ("confirmatory", "sensitivity"): cur[r["item"]] = r
    return cur
def adjusted(P):
    """Holm within each family. The count is every confirmatory model planned before results were seen, whether or not it was run."""
    cur = {r["item"]: r for r in P.log if r["kind"] == "fit" and r["role"] == "confirmatory"}; fam, out = {}, {}
    for k, f in P.state["tests"].items(): fam.setdefault(f, []).append(k)
    for f, ks in fam.items():
        ps = sorted((float(cur[k]["p"]), k) for k in ks if k in cur and cur[k]["p"] != ""); run = 0
        for i, (p, k) in enumerate(ps): run = max(run, min(1, p*(len(ks)-i))); out[k] = (run, len(ks), f)
    return out
fp = lambda p: "" if p == "" else "<0.001" if float(p) < .001 else f"{float(p):.3f}"
f3 = lambda v: "" if v == "" else f"{float(v):,.0f}" if abs(float(v)) >= 1000 else f"{float(v):.3g}"
def results_table():
    P = Project(); adj = adjusted(P); L = ["| Fit | Plan item | Question | Role | n | Measure | Estimate (95% CI) | p | Adjusted p |", "|"+"|".join("-"*w for w in (6, 9, 9, 14, 6, 16, 26, 8, 10))+"|"]; order = ["confirmatory", "sensitivity", "exploratory"]; cur = {r["id"] for r in current_fits(P).values()}
    for r in sorted((r for r in P.log if r["kind"] == "fit"), key=lambda r: order.index(r["role"])):
        old = r["role"] != "exploratory" and r["id"] not in cur; a = adj.get(r["item"]) if r["role"] == "confirmatory" and not old else None
        sc = r.get("scale") or ""; lg = sc.startswith("log "); g = lambda v: f3(math.exp(float(v))) if lg and v != "" else f3(v)
        L.append(f"| {r['id']} | {r['item']} | {r['question']} | {r['role']}{' (superseded)' if old else ' (after a repair)' if any(int(r["plan_version"]) >= x["version"] for x in P.state.get("repaired", {}).get(r["item"], [])) else ' (after an error fix)' if int(r["plan_version"]) >= P.state["corrected"].get(r["item"], 10**9) else ''} | {r['n']} | {sc[4:] if lg else sc or 'not stated'} | {g(r['estimate'])} {'('+g(r['low'])+' to '+g(r['high'])+')' if r['low'] != '' else ''} | {fp(r['p'])} | {fp(a[0]) if a else ''} |")
    return "\n".join(L)
def _amendments(P):
    f = P.root/"amendments.md"; out = []
    for b in re.split(r"(?m)^## (?=A\d+:)", f.read_text(encoding="utf-8") if f.exists() else "")[1:]:
        out.append({"title": b.splitlines()[0], **{m[1].lower(): m[2] for m in re.finditer(r"(?m)^- \*\*(.+?):\*\* (.*)$", b)}})
    return out
def amendments_table():
    A = _amendments(Project())
    if not A: return "No amendments."
    return "\n".join(["| Amendment | Items | Type | Seen at the time | Status |", "|----------------------|--------|-----------|------------|------------------|"]+[f"| {a['title']} | {a.get('items','')} | {a.get('type','')} | {a.get('seen','')} | {a.get('status','')} |" for a in A])
def _threshold(P, q):
    try: return float(P.items.get(q, {}).get("threshold", "").split()[0])
    except (ValueError, IndexError): return None
def _verdict(lo, hi, t, null):
    """Interval against the smallest effect that matters, on the scale shown in the table."""
    if t < null: lo, hi, t, null = -hi, -lo, -t, -null
    return "clears it: the whole interval is at or beyond it" if lo >= t else "falls short: the whole interval is on the near side" if hi < t else "leaves it unresolved: the interval includes values on both sides"
def _against(P):
    out = []
    for k, r in current_fits(P).items():
        t = _threshold(P, r["question"])
        if k[0] != "M" or t is None or r["low"] == "": continue
        lg = (r.get("scale") or "").startswith("log "); g = (lambda v: math.exp(float(v))) if lg else float; lo, hi = g(r["low"]), g(r["high"])
        out.append(f"- **{r['question']} against the smallest effect that matters ({t:g}):** {k} gives {f3(lo)} to {f3(hi)}, which {_verdict(lo, hi, t, 1 if lg else 0)}.")
    return out
def quote(item):
    """The current result of a planned item as text, for use in report sentences: 0.62 (0.51 to 0.76)."""
    P = Project(); r = current_fits(P).get(item)
    if not r: raise PlanError(f"{item} has no logged result.")
    lg = (r.get("scale") or "").startswith("log "); g = lambda v: f3(math.exp(float(v))) if lg and v != "" else f3(v)
    return f"{g(r['estimate'])} ({g(r['low'])} to {g(r['high'])})" if r["low"] != "" else g(r["estimate"])
def disclosures():
    P = Project(); F = [r for r in P.log if r["kind"] == "fit"]; n = lambda k: sum(r["role"] == k for r in F); adj = adjusted(P); fam = {f: sum(g == f for g in P.state["tests"].values()) for f in P.state["tests"].values()}; A = _amendments(P); late = sum("results" in a.get("seen", "") for a in A)
    ran = {r["item"] for r in F if r["role"] == "confirmatory"}; miss = [k for k in P.state["tests"] if k not in ran]; fixes = [a["title"].split(":")[0]+" ("+a.get("items", "")+")" for a in A if a.get("type") == TYPES["error"] and "results" in a.get("seen", "")]; K = [r for r in P.log if r["kind"] == "check" and r["verdict"] in ("mild", "serious")]
    X = sum(r["kind"] == "explore" for r in P.log); H = [k for k in P.items if k[0] == "H"]
    L = [f"- Plan version {P.version}, with {len(A)} amendment(s), {late} of them made after results were seen.", f"- {len(F)} fit(s) on real data: {n('confirmatory')} confirmatory, {n('sensitivity')} sensitivity, {n('exploratory')} exploratory.",
         "- Confirmatory p-values use Holm adjustment within each family: "+("; ".join(f"{k}, {v} planned test(s)" for k, v in fam.items()) or "none")+". Exploratory p-values are not adjusted and don't confirm anything.", f"- Assumption checks that found a problem: {'; '.join(r['item']+' ('+r['verdict']+'): '+r['note'] for r in K) or 'none'}."]
    head = P.head; sg = P.state.get("signed", {}); L.insert(0, "- **Run without a person in the loop.** An agent made and reviewed every decision." if head.get("mode", "").lower() == "autonomous" else "- Plan versions approved: "+("; ".join(f"version {k} {v}" for k, v in sg.items()))+".")
    L.append(f"- Known about these data beforehand: {head.get('prior_knowledge', 'not stated').rstrip('.')}.")
    L.append("- How each method was validated: "+"; ".join(f"{k} {P.valid(k)[1].rstrip('.')}" for k in P.items if k[0] == "M")+".")
    asm = [f"{k}: {d['assumed'].rstrip('.')}" for k, d in P.items.items() if d.get("assumed")]
    if asm: L.append("- **Decided by the agent, worth a person's check:** "+"; ".join(asm)+".")
    for m, xs in P.state.get("repaired", {}).items():
        fs = [r for r in P.log if r["kind"] == "fit" and r["item"] == m]; b0 = [r for r in fs if int(r["plan_version"]) < xs[0]["version"]]; g = lambda r: (lambda e: f3(math.exp(float(r[e]))) if (r.get("scale") or "").startswith("log ") else f3(r[e]))
        t = lambda r: f"{g(r)('estimate')} ({g(r)('low')} to {g(r)('high')})" if r["low"] != "" else g(r)("estimate")
        L.append(f"- **{m}'s form was repaired after results were seen,** because check {', '.join(x['check'] for x in xs)} failed. The question is the same, so it isn't counted as an extra test. Before: {t(b0[-1]) if b0 else 'not fitted'}. After: {t(fs[-1]) if fs and fs[-1] not in b0 else 'not refitted yet'}.")
    vq = [f"{d['title']} ({d['wrong_when'].rstrip('.')})" for k, d in P.items.items() if k[0] == "V"]
    if vq: L.append("- Variables that may be recorded wrongly: "+"; ".join(vq)+".")
    if P.state.get("split"): L.append(f"- {P.state['split'][0]:.0%} of units (by {P.state['split'][1]}) were set aside for exploration, with {X} fit(s) logged there. They are not in any result above.")
    if H: L.append(f"- {len(H)} hypothesis(es) considered before the plan was locked: "+"; ".join(f"{k} {P.items[k]['decision']}" for k in H)+".")
    if fixes: L.append("- **Fixed after results were seen, described as errors:** "+", ".join(fixes)+". Check that each would be wrong whatever the result had been. Old and new results are both in the table.")
    no = [f"{k} ({d['title'].rstrip('?.')}): {d['why'].rstrip('.')}" for k, d in P.items.items() if k[0] == "Q" and d.get("role", "").lower() == "unanswerable"]
    if no: L.insert(0, "- **Not answerable with these data:** "+"; ".join(no)+".")
    fb = [f"{r['item']} ({r['id']}, {r['note'].split('.')[0]})" for r in current_fits(P).values() if "planned fallback" in r["note"]]
    if fb: L.append("- Reported results that use a planned fallback, which was not itself tested on fake data: "+"; ".join(fb)+".")
    L += _against(P)
    if miss: L.append("- Planned but not run: "+", ".join(miss)+".")
    return "\n".join(L)

# ---------- checks ----------
def _library():
    f = pathlib.Path(__file__).resolve().parent/"models.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
PIN = r"\b([A-Za-z][\w.\-]*) v?(\d+(?:[.\-]\d+)+)\b"
def _installed(lang, names):
    """Installed versions of the packages named in `settings`, where they can be found."""
    out = {}
    if lang == "python":
        import importlib.metadata as im
        for n in names:
            try: out[n] = im.version(n)
            except im.PackageNotFoundError: pass
    elif lang == "r" and names and shutil.which("Rscript"):
        q = "for (p in c(%s)) if (requireNamespace(p, quietly = TRUE)) cat(p, as.character(packageVersion(p)), '\\n')" % ", ".join(f"'{n}'" for n in sorted(names))
        for l in subprocess.run(["Rscript", "-e", q], capture_output=True, text=True).stdout.splitlines():
            if len(l.split()) == 2: out[l.split()[0]] = l.split()[1]
    return out
def bad_fields(d): return not d.get("validation") or any("TODO" in v for v in d.values())
def problems(P, final=False):
    bad, warn = [], []; head, items, dup = parse(P.text)
    if head.get("track", "").lower() != "inference": bad.append("plan.md: `track` must be inference. The prediction track isn't built yet.")
    if head.get("mode", "").lower() not in ("review", "autonomous"): bad.append("plan.md: `mode` must be review (a person approves the plan) or autonomous.")
    if not head.get("prior_knowledge") or "TODO" in head["prior_knowledge"]: bad.append("plan.md: `prior_knowledge` must say which results from these data are already known. 'Nothing' is fine if true, and checking the file for quality doesn't count.")
    if not head.get("outcome"): bad.append("plan.md: list the outcome column(s) in `- outcome:`, so they can be hidden.")
    bad += [f"plan.md: {k} is defined twice." for k in dup]
    for k, d in items.items():
        for f in NEED[k[0]]:
            if not d.get(f) or "TODO" in d[f]: bad.append(f"plan.md: {k} needs `{f}`.")
        if "TODO" in d["title"] or not d["title"]: bad.append(f"plan.md: {k} needs a title.")
        for f, pre in (("question", "Q"), ("model", "M")):
            if f in NEED[k[0]] and d.get(f) and "TODO" not in d[f] and (d[f] not in items or d[f][0] != pre): bad.append(f"plan.md: {k} points to {d[f]}, which isn't a {pre} item.")
        if k[0] == "Q" and head.get("mode", "").lower() == "autonomous" and (not d.get("assumed") or "TODO" in d["assumed"]): bad.append(f"plan.md: {k} needs `assumed`: what a person would normally have decided here, and what you chose. Or 'nothing, stated in the request'.")
        if k[0] == "Q" and d.get("role") and d["role"].lower() not in ("confirmatory", "exploratory", "unanswerable"): bad.append(f"plan.md: {k} role must be confirmatory, exploratory or unanswerable (these data can't answer it, and `why` says why).")
    lib = _library(); lang = head.get("language", "").lower()
    if not lang or "todo" in lang: bad.append("plan.md: `language` must name the software, such as python or r.")
    pins = [(k, *m) for k, d in items.items() if k[0] == "M" for m in re.findall(PIN, d.get("settings", ""))]; inst = _installed(lang, {n for _, n, _ in pins})
    for k, n, v in pins:
        if inst.get(n) and inst[n] != v: warn.append(f"{k} settings name {n} {v}, but {inst[n]} is installed. Defaults may differ. Check them, then update `settings`.")
    for k, d in items.items():
        if k[0] == "M" and d.get("settings") and "TODO" not in d["settings"]:
            t = d["settings"].lower()
            if not re.search(PIN, d["settings"]): bad.append(f"plan.md: {k} `settings` must name the package and its version, such as `survival 3.5.8 coxph()`.")
            miss = [n for n, w in {**lib.get(d.get("class", "").lower().strip(), {}).get("settings", {}), "what the estimate compares": [" vs ", "versus", "against", "minus", " per "]}.items() if not any(x in t for x in w)]
            if miss: warn.append(f"{k} `settings` doesn't say: {', '.join(miss)}. Look it up in the installed documentation and set it explicitly.")
        if k[0] == "H" and d.get("source", "").lower().startswith("explor") and not head.get("explore_share"): bad.append(f"plan.md: {k} came from exploring the data, but there is no exploration split. Testing it on the same rows would be circular. Set explore_share, or make its question exploratory.")
        if k[0] == "H" and d.get("source", "").lower().startswith("explor") and head.get("explore_share") and not any(r["kind"] == "explore" for r in P.log): bad.append(f"plan.md: {k} is said to come from the exploration part, but no exploration is logged. Explore first, with log_fit(..., part='explore').")
        if k[0] == "C" and d.get("plot") and "TODO" not in d["plot"]:
            pl = d["plot"].lower(); guides = sorted({g for v in lib.values() for g in v.get("plots", [])})
            if not pl.startswith("not used") and not any(re.match(rf"{re.escape(g)}\b", pl) for g in guides+["other"]): bad.append(f"plan.md: {k} `plot` must start with a guide name ({', '.join(guides)}), 'other:' or 'not used:' with the reason.")
        if k[0] == "Q" and d.get("from") and d["from"] not in items: bad.append(f"plan.md: {k} comes from {d['from']}, which doesn't exist.")
        if k[0] == "M" and d.get("class") and "TODO" not in d["class"] and lib:
            c = d["class"].lower().strip()
            if c not in lib: bad.append(f"plan.md: {k} class '{d['class']}' isn't in the library. Run `statplan.py models`, or use class: other."); continue
            covered = " ".join(items[c2].get("assumption", "")+" "+items[c2]["title"] for c2 in items if c2[0] == "C" and items[c2].get("model") == k)+" "+d.get("argued", "")+" "+" ".join(x["title"]+" "+x.get("change", "")+" "+x.get("why", "") for i, x in items.items() if i[0] == "S" and x.get("question") == d.get("question"))
            for name, words in lib[c]["assumptions"].items():
                if not any(w in covered.lower() for w in words): warn.append(f"{k} ({c}): nothing covers '{name}'. Add a check, or argue it in M's `argued` field.")
    conf = [k for k, d in items.items() if k[0] == "Q" and d.get("role", "").lower() == "confirmatory"]
    for q in conf:
        ms = [k for k, d in items.items() if k[0] == "M" and d.get("question") == q]
        if not ms: bad.append(f"plan.md: confirmatory question {q} has no model.")
        if len(ms) > 1 and not items[q].get("several_models"): warn.append(f"{q} has {len(ms)} planned models ({', '.join(ms)}). Each counts as a test. If only one is primary, make the others sensitivity (S) items. If all are, say why in the question's `several_models` field.")
        for m in ms:
            ok, t = validation(P, items, m)
            if not ok and not P.tainted(m) and not bad_fields(items[m]): bad.append(f"{m} isn't validated: {t}.")
            if t.startswith("argued") and "bootstrap" in items[m].get("uncertainty", "").lower(): warn.append(f"{m} uses a bootstrap, but its validation is only argued. A short fake-data test would show whether the intervals work.")
            if not any(d.get("model") == m for k, d in items.items() if k[0] == "C") and not items[m].get("argued"): warn.append(f"{m} has no planned assumption check (C item) and no `argued` assumptions.")
        if not any(d.get("question") == q for k, d in items.items() if k[0] == "S") and not items[q].get("no_sensitivity"): warn.append(f"{q} has no sensitivity analysis. Add an S item, or say why in the question's `no_sensitivity` field.")
    for k, d in items.items():
        if k[0] == "Q" and d.get("threshold"):
            try: float(d["threshold"].split()[0])
            except ValueError: bad.append(f"plan.md: {k} `threshold` must start with a number, on the scale of the results table (0.85 for a ratio, -5 for points).")
    for m, d in items.items():
        q = items.get(d.get("question"), {})
        if m[0] == "M" and d.get("adjusts_for") and q.get("exposure") and q.get("outcome_variable") and _arrows(P.text)[0]:
            try: warn += [f"{m} and the arrows: {n}" for n in _causes(P.text, q["exposure"], q["outcome_variable"], [x.strip() for x in d["adjusts_for"].split(",") if x.strip() and x.strip() != "nothing"])["notes"] if "isn't recorded" not in n and "No set of recorded" not in n]
            except PlanError as e: bad.append(f"plan.md: {e}")
    if not items: bad.append("plan.md has no items yet.")
    if not any(k[0] == "I" for k in items): warn.append("The plan says nothing about missing data. One I item is enough, and it can say 'none expected' or 'complete cases, because...'.")
    if P.drifted(): bad.append(f"plan.md has changed since version {P.version} without an amendment. Run `statplan.py amend`.")
    shas = {}
    for a in P.access: shas.setdefault(a["item"], []).append(a["sha"]) if a["sha"] not in shas.get(a["item"], []) else None
    for k, s in shas.items():
        if len(s) > 1 and k not in P.state["amended"]: bad.append(f"{k}: the data file changed {len(s)-1} time(s) after it was first read, with no amendment to {k}.")
    have = {r["id"]: r for r in P.log}
    bad += [f"models.csv: {k} was {'deleted' if k not in have else 'edited by hand'}. Restore it." for k, v in P.state["log"].items() if k not in have or _full(have[k]) != v]
    bad += [f"models.csv: {k} was added by hand. Use sp.log_fit()." for k in have if k not in P.state["log"]]
    fits = [r for r in P.log if r["kind"] == "fit"]; groups = {}
    bad += [f"plan.md: {k} estimates {d['question']}, which is marked unanswerable. Give the description its own exploratory question." for k, d in items.items() if k[0] in "MS" and items.get(d.get("question"), {}).get("role", "").lower() == "unanswerable"]
    for r in fits: groups.setdefault((r["item"], r["plan_version"], r["note"][:20] if "fallback" in r["note"] else ""), []).append(r)
    for (k, v, _), g in groups.items():
        if k not in ("unplanned", "exploratory") and len(g) > 1:
            un = [r["id"] for r in g[1:] if not r["explained"]]
            if un: bad.append(f"{k} gave {len(g)} different results under plan version {v}. Explain {', '.join(un)} with `statplan.py explain`.")
    names = [pathlib.Path(d["file"]).name for k, d in items.items() if k[0] == "D" and d.get("file") and "TODO" not in d["file"]]; pat = re.compile(r"\bread[._]?\w+\s*\(|\bopen\s*\(|\bloadtxt\s*\(|\bgenfromtxt\s*\(|\b(fread|scan|file|readLines|vroom)\s*\(|\b(use|import|insheet|infile|datafile)\b", re.I)
    for f in sorted([*P.root.rglob("*.qmd"), *P.root.rglob("*.py"), *P.root.rglob("*.ipynb"), *(f for x in ("*.R", "*.r", "*.Rmd", "*.do", "*.sas") for f in P.root.rglob(x))]):
        rel = f.relative_to(P.root)
        if rel.parts[0] in ("tools", ".statplan", "_site", "openspec") or any(p.startswith((".", "_")) for p in rel.parts[:-1]): continue
        for i, l in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if pat.search(l) and any(re.search(r"(?<!work/)"+re.escape(n), l) for n in names): bad.append(f"{rel}:{i} reads planned data directly. Use sp.load(), so the outcome stays hidden and access is logged.")
    if any(r["outcome"] == "yes" for r in P.access):
        t0 = min(r["time"] for r in P.access if r["outcome"] == "yes")
        for k in P.items:
            if P.confirmatory(k):
                T = [r for r in P.log if r["kind"] == "simulation" and r["item"] == k]
                if T and datetime.datetime.fromisoformat(T[0]["time"]) > datetime.datetime.fromisoformat(t0): warn.append(f"{k} was tested on fake data only after the outcome was opened.")
    for m, xs in P.state.get("repaired", {}).items():
        sc = {(r["scale"] or "not stated") for r in fits if r["item"] == m}
        if len(sc) > 1: bad.append(f"{m} was repaired, but now measures something else ({' and '.join(sorted(sc))}). That changes the question. Convert back to the planned measure (postprocess), or make it a new exploratory question.")
        if final and not any(r["kind"] == "check" and int(r["plan_version"]) >= xs[-1]["version"] and P.items.get(r["item"], {}).get("model") == m for r in P.log): bad.append(f"{m} was repaired, but its checks weren't repeated on the new form.")
    if final and any(k[0] == "E" for k in P.items) and not (P.root/"work"/"cohort.json").exists(): warn.append("The plan has eligibility rules, but no counts. cohort() applies them and counts who is dropped at each step.")
    if final:
        cur = current_fits(P); done = {r["item"] for r in P.log if r["kind"] == "check"}
        if not P.version: bad.append("The plan was never locked.")
        bad += [f"{k}'s result ({r['id']}) comes from an earlier version of the method. Rerun it." for k, r in cur.items() if k[0] == "M" and k in P.items and r["method"] != method_of(P.items, k)]
        ran = {r["item"] for r in fits if r["role"] == "confirmatory"}
        for k in P.state["tests"]:
            if k not in ran: (bad if P.confirmatory(k) else warn).append(f"{k} is a planned confirmatory test with no logged fit."+("" if P.confirmatory(k) else " The report must say it was not run."))
        bad += [f"{k} is planned but has no logged fit." for k in P.items if k[0] == "S" and k not in cur and not P.tainted(k)]
        nbs = " ".join(f.read_text(encoding="utf-8") for f in (P.root/"notebooks").glob("*.qmd"))
        bad += [f"{r['item']}'s figure {r['figure']} isn't shown in any notebook, so a reviewer can't see it." for r in P.log if r["kind"] == "check" and r["figure"] and not re.search(rf"[\"'/]{re.escape(pathlib.Path(r['figure']).stem)}(\.|[\"'])", nbs)]
        bad += [f"{k} is planned but has no logged check." for k in P.items if k[0] == "C" and k not in done]
        rep = next(iter(sorted((P.root/"notebooks").glob("*report*.qmd"))), None)
        for nb in sorted((P.root/"notebooks").glob("*.qmd")):
            h = P.root/"_site"/"notebooks"/(nb.stem+".html")
            if not h.exists(): bad.append(f"{nb.name} has no rendered page. Run `quarto render`, and read its output for errors.")
            elif h.stat().st_mtime < nb.stat().st_mtime-1: bad.append(f"{nb.name} changed after it was last rendered. Run `quarto render`.")
        if not rep: bad.append("No report notebook found (notebooks/*report*.qmd).")
        else:
            t = rep.read_text(encoding="utf-8"); prose = re.sub(r"```.*?```", "", t, flags=re.S)
            for fn in ("results_table", "checks_table", "amendments_table", "disclosures"):
                if not re.search(rf"(?m)^[^#\n]*{fn}\s*\(", t): bad.append(f"The report doesn't call sp.{fn}().")
            ps = [float(r["p"]) for r in fits if r["p"] != ""]+[v[0] for v in adjusted(P).values()]
            for m in re.finditer(r"\bp\s*(=|<|&lt;)\s*(0?\.\d+)", prose, re.I):
                x = float(m[2]); d = len(m[2].split(".")[1])
                if not (any(v < x for v in ps) if m[1] != "=" else any(round(v, d) == x for v in ps)): bad.append(f"The report says \"{m[0]}\", which matches nothing in models.csv.")
            for q in conf+[k for k, d in items.items() if k[0] == "Q" and d.get("role", "").lower() == "unanswerable"]:
                if not re.search(rf"\b{q}\b", prose): bad.append(f"The report never mentions question {q}.")
            for r in fits:
                if r["item"] == "unplanned" and not re.search(rf"\b{r['id']}\b", prose): warn.append(f"Unplanned fit {r['id']} is in the results table but isn't discussed in the text.")
            if "TODO" in prose: bad.append("The report still contains TODO.")
    return bad, warn

# ---------- commands ----------
def _writable(d):
    for f in [d, *d.rglob("*")]: f.chmod(f.stat().st_mode | 0o200)
def cmd_init(a):
    d = pathlib.Path(a.dir); src = pathlib.Path(__file__).resolve().parent.parent/"assets"
    if not (src/"project").is_dir(): raise PlanError("Run init from the skill's own copy of statplan.py. The copy inside a project has no templates.")
    if (d/"plan.md").exists(): raise PlanError(f"{d}/plan.md already exists, so nothing was changed.")
    shutil.copytree(src/"project", d, dirs_exist_ok=True); _writable(d); (d/"tools").mkdir(exist_ok=True); (d/"data").mkdir(exist_ok=True); (d/"src").mkdir(exist_ok=True); (d/"work").mkdir(exist_ok=True); (d/".statplan").mkdir()
    shutil.copytree(src/"steps", d/"tools"/"steps", dirs_exist_ok=True); _writable(d/"tools")
    if a.language == "r":
        for n in (d/"notebooks").glob("*.qmd"): n.unlink()
        for n in (d/"tools"/"steps").glob("*.qmd"): n.unlink()
        shutil.copytree(src/"r"/"notebooks", d/"notebooks", dirs_exist_ok=True); _writable(d); shutil.copytree(src/"r"/"steps", d/"tools"/"steps", dirs_exist_ok=True); shutil.copy(pathlib.Path(__file__).resolve().parent/"statplan.R", d/"tools"/"statplan.R"); (d/"requirements.txt").unlink(missing_ok=True)
    (d/"plan.md").write_text((d/"plan.md").read_text(encoding="utf-8").replace("- language: python", f"- language: {a.language}"), encoding="utf-8")
    for f in ("statplan.py", "diagnose.py", "models.json"): shutil.copy(pathlib.Path(__file__).resolve().parent/f, d/"tools"/f)
    (d/".statplan"/"state.json").write_text(json.dumps(dict(version=0, exploratory=[], amended=[], tests={}, corrected={}, log={}, split=None, signed={}), indent=1)); write(d/"models.csv", COLS, []); write(d/".statplan"/"access.csv", ACOLS, [])
    _writable(d/"tools"); _writable(d/"notebooks")
    if a.openspec:
        o = d/"openspec"; shutil.copytree(src/"openspec", o/"schemas"/"stats-plan", dirs_exist_ok=True)
        if not (o/"config.yaml").exists(): (o/"config.yaml").write_text("schema: stats-plan\n")
    print(f"Created {d}. Next: put data files in {d}/data, write {d}/plan.md, then run `python tools/statplan.py check`.")
def cmd_add(a):
    P = Project(); src = pathlib.Path(__file__).resolve().parent/"steps"; have = sorted(f.stem for f in src.glob("*.qmd"))
    if a.step not in have: raise PlanError(f"Unknown step '{a.step}'. Choose from: {', '.join(have)}.")
    nb = P.root/"notebooks"; num = [int(m[1]) for f in nb.glob("*.qmd") if (m := re.match(r"(\d+)-", f.name)) and "report" not in f.name]; n = max(num, default=0)+1
    if list(nb.glob(f"*-{a.step}.qmd")): raise PlanError(f"There is already a {a.step} notebook.")
    f = nb/f"{n:02d}-{a.step}.qmd"; shutil.copy(src/f"{a.step}.qmd", f); f.chmod(f.stat().st_mode | 0o200); print(f"Added {f.relative_to(P.root)}.")
CALLS = ("cohort_table", "cohort_figure", "causes_figure", "evalue", "hidden_confounder", "misrecorded_outcome", "checks_table", "log_fit", "log_check", "log_simulation", "log_swap_test", "results_table", "amendments_table", "disclosures", "validation_status", "method_id", "outcome_shape", "quote")
def cmd_call(a):
    """Bridge for other languages: arguments as JSON on standard input, result on standard output."""
    if a.name not in CALLS: raise PlanError(f"Unknown function '{a.name}'. Available: {', '.join(CALLS)}.")
    t = sys.stdin.read().strip(); args = (json.loads(t) if t else {}) or {}
    if not isinstance(args, dict): raise PlanError("Arguments must be a JSON object.")
    out = (_outcome_shape if a.name == "outcome_shape" else globals()[a.name])(**args)
    if out is not None: print(json.dumps(out) if isinstance(out, (dict, list)) else out)
def _together(R, cols, small):
    """Pairs of category columns that always go together, so their effects can't be told apart."""
    out = []
    for i, x in enumerate(small):
        for y in small[i+1:]:
            pairs = {(r[x], r[y]) for r in R if r[x].strip() not in NA and r[y].strip() not in NA}; n = len(pairs)
            if n >= 2 and n == len({t[0] for t in pairs}) == len({t[1] for t in pairs}): out.append(f"{x} and {y} always go together, so their effects can't be told apart")
    return out
MISSING_WORDS = {"n/a", "na", "null", "none", "nil", "missing", "unknown", "unk", "not known", "not recorded", "-", "--", "?", "#n/a", "tbd"}
def _date(v):
    for name, rx in (("2024-01-31", r"\d{4}-\d{1,2}-\d{1,2}([T ].*)?"), ("31/01/2024 or 01/31/2024", r"\d{1,2}/\d{1,2}/\d{2,4}"), ("31.01.2024", r"\d{1,2}\.\d{1,2}\.\d{2,4}"), ("31 Jan 2024", r"\d{1,2}[- ][A-Za-z]{3,9}[- ]\d{2,4}")):
        if re.fullmatch(rx, v): return name
def _num_or_none(v):
    try: x = float(v); return x if math.isfinite(x) else None
    except ValueError: return None
def cmd_qa(a):
    """Does the file look the part? First rows, types, missing data, mixed values, duplicates. Compares nothing between groups."""
    f = pathlib.Path(a.file)
    if not f.exists(): raise PlanError(f"{f} doesn't exist.")
    if f.suffix in (".csv", ".tsv", ".txt"):
        with open(f, newline="", encoding="utf-8-sig") as h: q = csv.DictReader(h, delimiter="," if f.suffix == ".csv" else "\t", restkey="__extra__"); R = list(q); cols = list(q.fieldnames or [])
        ragged = sum("__extra__" in r or None in r.values() for r in R); R = [{c: (r.get(c) or "") for c in cols} for r in R]
    else:
        import pandas as pd
        df = (pd.read_parquet if f.suffix == ".parquet" else pd.read_excel)(f); cols = [str(c) for c in df.columns]; ragged = 0; R = [dict(zip(cols, ("" if v != v or v is None else str(v) for v in row))) for row in df.itertuples(index=False)]
    if not R: raise PlanError(f"{f.name} has no rows.")
    print(f"{f.name}: {len(R)} rows, {len(cols)} columns\n"); wid = {c: min(18, max(len(c), *(len(r[c]) for r in R[:5]))) for c in cols}
    for l in [{c: c for c in cols}]+R[:5]: print("  "+"  ".join(l[c][:wid[c]].ljust(wid[c]) for c in cols))
    print("\nColumns"); look = []; small = []
    for c in cols:
        raw = [r[c] for r in R]; v = [x.strip() for x in raw if x.strip() not in NA]; u = {}
        for x in v: u[x] = u.get(x, 0)+1
        miss = 1-len(v)/len(R); x = [_num_or_none(t) for t in v]; nums = [t for t in x if t is not None]; share = len(nums)/max(len(v), 1); num = share == 1 and bool(nums); dates = {}
        for t in u:
            k = _date(t)
            if k: dates[k] = dates.get(k, 0)+u[t]
        isdate = sum(dates.values()) > .5*max(len(v), 1); order = sorted(u, key=(float if num else str))
        if not v: d = "empty"; look.append(f"{c}: empty in every row")
        elif isdate: d = f"date, {len(u)} different"
        elif len(u) <= 12: d = ", ".join(f"{k} ({u[k]})" for k in order)
        elif num or share > .5: d = f"number, {min(nums):g} to {max(nums):g}, {len(u)} different"
        else: d = f"text, {len(u)} different"
        print(f"  {c}: {d}"+(f". Missing {miss:.1%}" if miss else ""))
        # mixed or suspicious values
        words = {k: n for k, n in u.items() if k.lower() in MISSING_WORDS}; wn = sum(words.values())
        if words and not (words.keys() <= {k for k in words if k.lower() == "none"} and len(u) <= 12): look.append(f"{c}: {wn} value(s) that probably mean missing: {', '.join(words)}")
        if not isdate and .5 < share < 1:
            odd = [k for k in u if _num_or_none(k) is None and k not in words]
            if odd: look.append(f"{c}: mostly numbers, but {sum(u[k] for k in odd)} value(s) aren't: {', '.join(odd[:6])}{' ...' if len(odd) > 6 else ''}")
        elif not isdate and 0 < share <= .5 and share*len(v) >= 1 and len(u) > 2: look.append(f"{c}: mostly text, but {len(nums)} value(s) are numbers")
        if len(dates) > 1 or isdate and sum(dates.values()) < len(v)-wn: look.append(f"{c}: dates in more than one format, or not all dates: {', '.join(dates)}")
        if isdate and "31/01/2024 or 01/31/2024" in dates: look.append(f"{c}: is it day/month or month/day? Confirm")
        same = {}
        for k in u: same.setdefault(re.sub(r"[\s_\-.]+", " ", k.lower()).strip(), []).append(k)
        dup = [g for g in same.values() if len(g) > 1] if share < .5 else []
        if dup: look.append(f"{c}: same value written differently: "+"; ".join(" = ".join(g) for g in dup[:4]))
        short = [(k, w) for k in u if len(k) == 1 and share == 0 for w in [[t for t in u if len(t) > 3 and t.lower().startswith(k.lower())]] if len(w) == 1] if len(u) <= 12 else []
        if short: look.append(f"{c}: short and long forms mixed? "+"; ".join(f"{k} = {w[0]}" for k, w in short))
        sp0 = sum(t != t.strip() for t in raw)
        if sp0: look.append(f"{c}: {sp0} value(s) with spaces at the start or end")
        if nums and share > .5 and not isdate:
            z = sorted(nums); n = len(z); core = [t for t in z if t not in CODES]; hit = {t: nums.count(t) for t in CODES if t in nums}
            far = {t: k for t, k in hit.items() if core and (t > max(core)+.5*(max(core)-min(core)) or t < min(core)-.05*(max(core)-min(core))-1e-9) and len(set(core)) > 1}
            if far: look.append(f"{c}: {', '.join(f'{t:g} ({k} times)' for t, k in far.items())} lies outside all other values, and may be a missing-data code")
            rest = [t for t in z if t not in far]; lo, hi = rest[len(rest)//4], rest[3*len(rest)//4]; w = hi-lo
            if len(set(rest)) > 12 and w > 0:
                logs = min(rest) > 0 and max(rest) > 10*rest[len(rest)//2]; y = [math.log(t) for t in rest] if logs else rest; lo, hi = sorted(y)[len(y)//4], sorted(y)[3*len(y)//4]; w = hi-lo; ex = [t for t, q in zip(rest, y) if q < lo-4*w or q > hi+4*w]
                if ex: look.append(f"{c}: {len(ex)} value(s) far from the rest: {', '.join(f'{t:g}' for t in sorted(set(ex), key=lambda t: -abs(t))[:4])}. Real, wrong units, or typing errors?")
                top = max(((nums.count(t), t) for t in (min(rest), max(rest))), default=(0, 0))
                if top[0] > max(10, .05*len(rest)): look.append(f"{c}: {top[0]} values sit exactly at {top[1]:g}, the edge of the range. A cap or a default?")
        runs = 1+sum(p1 != q1 for p1, q1 in zip(v, v[1:])) if v else 0; whole = not num or all(t == int(t) for t in nums)
        rep = 12 < len(u) < .7*len(v) and whole and not isdate and ("id" in c.lower().split("_") or share == 0 or num and len(v)/len(u) >= 2 and min(nums) == 1 and max(nums) <= 1.05*len(u))
        if rep: print(f"      repeats, about {len(v)/len(u):.1f} rows each"+(", not sorted together" if runs > 1.05*len(u) else ""))
        if 1 < len(u) <= 12 or (not num and 1 < len(u) <= 100) or rep: small.append(c)
    seen = {}
    for r in R: k = tuple(r[c] for c in cols); seen[k] = seen.get(k, 0)+1
    if len(seen) < len(R): look.append(f"{len(R)-len(seen)} row(s) are exact copies of another row")
    if ragged: look.append(f"{ragged} row(s) have more or fewer cells than the header")
    look += _together(R, cols, small)
    print("\nWorth a look"); print("\n".join("  - "+t for t in look) or "  nothing stood out")
CODES = (-1, -9, -99, -999, -9999, 99, 999, 9999, 99999, 888, 8888)
def cmd_data(a):
    """Write what may be seen of a data source to a CSV file, under the same rules as load()."""
    P = Project(); cols, R, sha = _table(P, a.item); has = [c for c in P.outcomes if c in cols]; sp_ = P.split(); part = "explore" if a.explore else None; ex = None
    if sp_ and (sp_[1] in cols or part or (a.outcome and has)):
        if sp_[1] not in cols: raise PlanError(f"split_by column '{sp_[1]}' isn't in this file, so it can't be split.")
        if any(r[sp_[1]] in NA for r in R): raise PlanError(f"split_by column '{sp_[1]}' has missing values, so those rows can't be assigned to a part.")
        ex = [_in_explore(r[sp_[1]], sp_[0]) for r in R]
    hd = _hides(P, a.item); mode, _ = _gate(P, a.item, has or (["rows"] if hd else []), a.outcome, a.why, part, sha)
    if mode == "hidden" and hd: k = [r[hd[0]] not in hd[1] for r in R]; ex = [e for e, q in zip(ex, k) if q] if ex else ex; R = [r for r, q in zip(R, k) if q]
    if mode == "explore": R = [r for r, e in zip(R, ex) if e]
    if mode == "confirm": R = [r for r, e in zip(R, ex) if not e]
    if mode == "hidden":
        for i, r in enumerate(R):
            for c in has: r[c+"_observed"] = "TRUE" if r.pop(c) not in NA else "FALSE"
            if ex: r["part"] = "explore" if ex[i] else "confirm"
        cols = [c for c in cols if c not in has]+[c+"_observed" for c in has]+(["part"] if ex else [])
    out = pathlib.Path(a.out) if a.out else P.root/"work"/f"{a.item}_{mode}.csv"; out.parent.mkdir(exist_ok=True); write(out, cols, R); print(out)
def cmd_causes(a):
    """Read the arrows in the plan: what to adjust for, and what not to."""
    P = Project(); items = parse(P.text)[1]; Q = [(k, d) for k, d in items.items() if k[0] == "Q" and d.get("exposure")]
    if not Q: raise PlanError("Give the question an `exposure` and an `outcome_variable`, using the names in the arrows.")
    for q, d in Q:
        c = _causes(P.text, d["exposure"], d.get("outcome_variable", "")); print(f"{q}: {d['exposure']} -> {d.get('outcome_variable')}\n  enough to adjust for: {' | '.join(' + '.join(g) or 'nothing' for g in c['enough']) or 'no recorded set'}"+(f"\n  the best the data allow: {' | '.join(' + '.join(g) or 'nothing' for g in c['best'])}" if c['best'] else '')+f"\n  don't adjust for (after the exposure): {', '.join(c['after_exposure']) or 'none'}"+(f"\n  not in the data: {', '.join(c['unrecorded'])}" if c["unrecorded"] else "")); [print("  NOTE: "+n) for n in c["notes"]]
        for m, md in items.items():
            if m[0] in "MS" and md.get("question") == q and md.get("adjusts_for"): z = [x.strip() for x in md["adjusts_for"].split(",") if x.strip() and x.strip() != "nothing"]; e = _causes(P.text, d["exposure"], d["outcome_variable"], z); print(f"  {m} adjusts for {', '.join(z) or 'nothing'}: "+("closes every non-causal path" if e["closes"] else "; ".join(n for n in e["notes"] if n not in c["notes"])))
def cmd_models(a):
    lib = _library()
    if a.name and a.name not in lib: raise PlanError(f"No class '{a.name}'. Classes: {', '.join(lib)}.")
    for k, v in lib.items():
        if a.name in (None, k): print(f"{k}: {v['use']}"+(f"\n  deal with: {', '.join(v['assumptions']) or 'state your own'}\n  settings must say: package and version, what the estimate compares{''.join(', '+x for x in v.get('settings', {}))}\n  plots to read: {', '.join(v.get('plots', []))}" if a.name else ""))
def cmd_status(a):
    P = Project(); s = P.seen(); F = [r for r in P.log if r["kind"] == "fit"]
    print(f"Plan: {'version %d' % P.version if P.version else 'not locked'}{' (EDITED SINCE, needs an amendment)' if P.drifted() else ''}\nSeen so far: {s}\nAmendments: {len(_amendments(P))}\nFits on real data: {len(F)}")
    for q in (k for k in P.items if k[0] == "Q"): print(f"  {q}: "+(", ".join(f"{sum(r['question']==q and r['role']==x for r in F)} {x}" for x in ("confirmatory", "sensitivity", "exploratory"))))
    if P.state["exploratory"]: print("Now exploratory because of amendments: "+", ".join(P.state["exploratory"]))
def cmd_check(a):
    b, w = problems(Project(), a.final)
    for x in b: print("PROBLEM  "+x)
    for x in w: print("warning  "+x)
    print(f"{len(b)} problem(s), {len(w)} warning(s)."); return 1 if b else 0
def signoff(P, a, mode):
    """Who stands behind this version of the plan."""
    if mode == "autonomous":
        t = (a.self_review or "").strip()
        if len(t.split()) < 8: raise PlanError("In autonomous mode, give --self-review: what you tried to break in this plan, and what you changed because of it. See references/autonomous.md.")
        return "agent, no human approval. Self-review: "+" ".join(t.split())
    if not (a.approved_by or "").strip(): raise PlanError("This plan needs a person's approval. Show them the plan, and once they agree use --approved-by \"their name\".")
    return "approved by "+a.approved_by.strip()
def cmd_validate(a):
    P = Project(); items = parse(P.text)[1]; b, w = problems(P); print("1. Is the plan complete?")
    b1 = [x for x in b if "isn't validated" not in x]; print("\n".join("   PROBLEM  "+x for x in b1) or "   yes"); print("\n".join("   warning  "+x for x in w)) if w else None
    print("2. Does each method work, as currently planned?"); no = 0
    for k in (k for k in items if k[0] == "M"): ok, t = validation(P, items, k); no += not ok; print(f"   {'yes' if ok else 'NO '}  {k}: {t}")
    print("3. Is it the right analysis? No script can tell. Go through references/validation.md, part 3."); return 1 if b1 or no else 0
def cmd_lock(a):
    P = Project()
    if P.version: raise PlanError(f"The plan is already at version {P.version}. Edit plan.md and run `statplan.py amend`.")
    b, w = problems(P)
    if b: raise PlanError("Fix these before locking:\n  "+"\n  ".join(b))
    who = signoff(P, a, P.head["mode"].lower())
    (P.dir/"plan-v1.md").write_text(P.text, encoding="utf-8"); s = P.seen(); P.set_tests(P.items); P.state.update(version=1, locked=now(), seen_at_lock=s, signed={"1": who}); P.save_state()
    for x in w: print("warning  "+x)
    print(f"Plan locked as version 1. Seen before locking: {s}.")
REPAIR_FIELDS = {"title", "class", "formula", "prepare", "postprocess", "uncertainty", "settings", "validation", "why", "rejected", "argued"}
def _repair(P, old, new, ch, hd):
    """Which models this amendment repairs after a failed check, or why it doesn't count as a repair."""
    if hd: return {}, "the plan's header changed too"
    bad = [k for k in ch if k[0] not in "MCS" or k[0] == "M" and (k not in old or k not in new)]
    if bad: return {}, f"{', '.join(bad)} changed too. A repair may only change how an existing model is fitted, not the question, the data or the exclusions"
    ms = [k for k in ch if k[0] == "M"]; out = {}
    if not ms: return {}, "no model changed"
    for m in ms:
        diff = {f for f in {*old[m], *new[m]} if old[m].get(f) != new[m].get(f)}
        if diff-REPAIR_FIELDS: return {}, f"{m} now has a different {', '.join(sorted(diff-REPAIR_FIELDS))}"
        last = {}
        for r in P.log:
            if r["kind"] == "check" and old.get(r["item"], {}).get("model") == m: last[r["item"]] = r
        hit = [k for k, r in last.items() if r["verdict"] in ("mild", "serious") and r["method"] == method_of(old, m)]
        if not hit: return {}, f"no logged check of {m}, as currently planned, found a problem"
        if len(P.state.get("repaired", {}).get(m, [])) >= 2: return {}, f"{m} has been repaired twice already. Changing it until it fits is searching, not repairing"
        out[m] = hit[0]
    return out, ""
def cmd_amend(a):
    P = Project()
    if not P.version: raise PlanError("The plan isn't locked, so just edit it.")
    if not P.drifted(): raise PlanError("plan.md hasn't changed. Edit it first, then run amend.")
    for f in ("title", "why", "impact"):
        if not getattr(a, f).strip(): raise PlanError(f"--{f} can't be empty.")
    b = [x for x in problems(P)[0] if x.startswith("plan.md:")]
    if b: raise PlanError("Fix the edited plan first:\n  "+"\n  ".join(b))
    who = signoff(P, a, P.head["mode"].lower())
    h0, old, _ = parse(P.locked); h1, new, _ = parse(P.text); ch = sorted(k for k in {*old, *new} if old.get(k) != new.get(k)); hd = [k for k in {*h0, *h1} if h0.get(k) != h1.get(k)]; seen = P.seen()
    fix, why_not = _repair(P, old, new, ch, hd) if a.type == "assumption" and seen == "results" else ({}, "")
    if a.type == "results" and seen != "results": raise PlanError("No results have been logged, so this can't be prompted by results. Choose data, assumption or error.")
    if {"explore_share", "split_by"} & set(hd) and seen in ("outcome", "results"): raise PlanError("The outcome has already been opened, so an exploration part can't be set aside or changed now.")
    if seen == "results": status = "corrected: rerun, and report the old and new results" if a.type == "error" else "repaired: "+", ".join(f"{m} after check {k}" for m, k in fix.items())+". Same question, not an extra test. Both results are reported" if fix else "exploratory: results had already been seen"+(f", and this isn't a repair because {why_not}" if why_not else "")
    elif seen == "outcome": status = "still confirmatory, but the outcome values had been seen"
    else: status = "still confirmatory"
    if "outcome" in hd: status += "; the list of outcome columns changed"
    if status.startswith("exploratory"):
        P.state["exploratory"] = sorted({*P.state["exploratory"], *(k for k in ch if k[0] in "QMS")})
        for k in ch:                                   # data, exclusion and missing-data changes reach every model
            if k[0] in "DEPI": P.state["exploratory"] = sorted({*P.state["exploratory"], *(m for m in new if m[0] in "MS")})
    moved = [k for k in new if k[0] == "M" and k in old and method_of(old, k) != method_of(new, k)]; same = [k for k in moved if new[k].get("validation", "").lower().startswith("argued") and new[k]["validation"] == old[k].get("validation")]
    if same: raise PlanError(f"The method for {', '.join(same)} changed, but `validation` still argues for the old one. Update the argument, or change it to a simulation.")
    if seen != "results": P.set_tests(new)
    elif a.type == "error": P.state["corrected"].update({k: P.version+1 for k in (new if any(c[0] in "DEPI" for c in ch) else ch) if k[0] in "MS"})
    for m, k in fix.items(): P.state.setdefault("repaired", {}).setdefault(m, []).append(dict(version=P.version+1, check=k))
    v = P.version+1; num = len(_amendments(P))+1; diff = [l for l in difflib.unified_diff(P.locked.splitlines(), P.text.splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    e = [f"\n## A{num}: {a.title.strip()}", "", f"- **Date:** {now()}", f"- **Plan version:** {P.version} to {v}", f"- **Items:** {', '.join(ch+['header: '+k for k in hd]) or 'wording only'}", f"- **Type:** {TYPES[a.type]}", f"- **Seen:** {seen}", f"- **Why:** {' '.join(a.why.split())}", f"- **Expected effect:** {' '.join(a.impact.split())}", f"- **Status:** {status}", f"- **Signed off:** {who}", *([f"- **Method changed, validate again:** {', '.join(moved)}"] if moved else []), "", "```diff", *diff, "```", ""]
    with open(P.root/"amendments.md", "a", encoding="utf-8") as f: f.write("\n".join(e))
    (P.dir/f"plan-v{v}.md").write_text(P.text, encoding="utf-8"); P.state["version"] = v; P.state["signed"][str(v)] = who; P.state["amended"] = sorted({*P.state["amended"], *ch}); P.save_state()
    print(f"A{num} recorded. Plan is now version {v}.\nSeen at the time: {seen}. Status: {status}."); Q = Project()
    for k in moved: print(f"{k}'s method changed. Validation now: {Q.valid(k)[1]}.")
def cmd_explain(a):
    P = Project(); r = next((r for r in P.log if r["id"] == a.id), None)
    if not r: raise PlanError(f"No entry {a.id} in models.csv.")
    if not a.reason.strip(): raise PlanError("Give a reason.")
    r["explained"] = a.reason; write(P.root/"models.csv", COLS, P.log); print(f"{a.id} explained.")
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("init"); x.add_argument("dir"); x.add_argument("--openspec", action="store_true"); x.add_argument("--language", default="python", choices=["python", "r"]); s.add_parser("add").add_argument("step"); s.add_parser("qa").add_argument("file"); s.add_parser("causes"); s.add_parser("models").add_argument("name", nargs="?"); s.add_parser("status"); s.add_parser("check").add_argument("--final", action="store_true"); s.add_parser("validate"); x = s.add_parser("lock"); x.add_argument("--approved-by"); x.add_argument("--self-review")
    x = s.add_parser("amend"); x.add_argument("--type", required=True, choices=TYPES); [x.add_argument("--"+k, required=True) for k in ("title", "why", "impact")]; x.add_argument("--approved-by"); x.add_argument("--self-review")
    x = s.add_parser("call"); x.add_argument("name"); x = s.add_parser("data"); x.add_argument("item"); x.add_argument("--outcome", action="store_true"); x.add_argument("--explore", action="store_true"); x.add_argument("--why", default=""); x.add_argument("--out")
    x = s.add_parser("explain"); x.add_argument("id"); x.add_argument("reason"); a = p.parse_args()
    try: sys.exit(globals()["cmd_"+a.cmd](a) or 0)
    except PlanError as e: sys.exit("Error: "+str(e))
if __name__ == "__main__": main()
