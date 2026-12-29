"""The project on disk: plan.md, its locked versions, the logs and private state. Standard library only."""

import csv
import datetime
import json
import pathlib
import re

from .methods import validation


NEED = {
    "H": ["claim", "why", "rival", "source", "decision"],
    "Q": ["role", "estimand", "why"],
    "D": ["file", "planned", "fallback"],
    "E": ["rule", "why"],
    "V": ["means", "built_from", "wrong_when"],
    "P": ["step", "why"],
    "I": ["applies_to", "assumption", "method", "why"],
    "M": ["question", "class", "formula", "why", "rejected", "settings", "validation"],
    "C": ["model", "assumption", "plot", "numbers", "if_fails"],
    "S": ["question", "change", "why", "validation"],
    "B": ["model", "change", "why", "validation"],
}

COLS = [
    "id",
    "time",
    "plan_version",
    "kind",
    "item",
    "question",
    "role",
    "spec",
    "scale",
    "n",
    "estimate",
    "se",
    "low",
    "high",
    "p",
    "verdict",
    "plot_reading",
    "number_reading",
    "figure",
    "lean",
    "note",
    "method",
    "explained",
    "key",
]

ACOLS = ["time", "plan_version", "item", "outcome", "why", "sha"]

TYPES = {
    "data": "data limitation",
    "assumption": "repair after a failed assumption check",
    "results": "prompted by results",
    "error": "error fix",
}


FORMAT = (
    2  # how the logs are written. Changing a fingerprint means a new format, and a migration in migrate.py
)
LATE = ("outcome", "results")  # once either has been seen, the questions, tests and methods are fixed
TOOLS = pathlib.Path(__file__).resolve().parent.parent  # the folder that holds statplan.py


class PlanError(RuntimeError):
    pass


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def root():
    here = pathlib.Path.cwd().resolve()
    for p in [here, *here.parents]:
        if (p / "plan.md").exists() and (p / ".statplan").is_dir():
            return p
    raise PlanError(
        "No project found here. Run `statplan.py init DIR` first, or change into the project folder."
    )


def rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, cols, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    tmp.replace(path)


def parse(text):
    """Header fields and items. An item is '### M1: title' followed by '- field: value' lines (indent to continue)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    head, items, cur, last = {}, {}, None, None
    dup = []
    for line in text.splitlines():
        m = re.match(r"###\s+([HQDEVPIMCSB]\d+)\s*:\s*(.*)", line)
        if m:
            if m[1] in items:
                dup.append(m[1])
            cur = items[m[1]] = {"title": m[2].strip()}
            last = None
            continue
        if re.match(r"#{1,3}\s", line):
            cur = None if line.startswith("## ") else cur
            last = None
            continue
        m = re.match(r"-\s+([A-Za-z_ ]+?)\s*:\s*(.*)", line)
        if m:
            tgt = cur if cur is not None else (head if not items else None)
            if tgt is not None:
                last = m[1].strip().lower().replace(" ", "_")
                tgt[last] = m[2].strip()
                box = tgt
        elif last and line.startswith("  ") and line.strip():
            box[last] += " " + line.strip()
        elif not line.strip():
            last = None
    return head, items, dup


class Project:
    def __init__(s, any_format=False):
        s.root = root()
        s.dir = s.root / ".statplan"
        s.reload()
        made = s.state.get("format", 1)
        if made != FORMAT and not any_format:
            raise PlanError(
                f"This project's logs are in format {made}, and this version of the tools needs format {FORMAT}. "
                + (
                    "From the skill's folder, run `python scripts/statplan.py upgrade PROJECT_FOLDER`. It keeps a backup."
                    if made < FORMAT
                    else "Use the newer version of the tools that made it."
                )
            )

    def reload(s):
        s.text = (s.root / "plan.md").read_text(encoding="utf-8")
        s.state = json.loads((s.dir / "state.json").read_text())
        s.version = s.state["version"]
        s.locked = (s.dir / f"plan-v{s.version}.md").read_text(encoding="utf-8") if s.version else None
        s.head, s.items, s.dup = parse(s.locked if s.version else s.text)
        s.log = rows(s.root / "models.csv")
        s.access = rows(s.dir / "access.csv")
        s.outcomes = [c.strip() for c in s.head.get("outcome", "").split(",") if c.strip()]

    def save_state(s):
        (s.dir / "state.json").write_text(json.dumps(s.state, indent=1))

    def drifted(s):
        return bool(s.version) and s.text.strip() != s.locked.strip()

    def seen(s):
        if any(r["kind"] == "fit" for r in s.log):
            return "results"
        if any(r["outcome"] == "yes" for r in s.access):
            return "outcome"
        got = {r["outcome"] for r in s.access}
        return (
            ("predictors" if got else "nothing")
            + (", the overall outcome distribution" if "shape" in got else "")
            + (", outcomes in the exploration part" if "explore" in got else "")
        )

    def split(s):
        """(share, id column) for the exploration part, or None. Fixed at first use."""
        sh = s.head.get("explore_share", "")
        if not sh:
            if s.state.get("split"):
                raise PlanError(
                    "The exploration split was used and then removed from the plan. Restore explore_share and split_by."
                )
            return None
        try:
            sh = float(sh)
        except ValueError:
            raise PlanError("explore_share must be a number between 0 and 1.")
        by = s.head.get("split_by", "")
        if not 0 < sh < 1 or not by:
            raise PlanError(
                "explore_share must be between 0 and 1, with split_by set to the person or cluster id column."
            )
        if s.state.get("split") and s.state["split"] != [sh, by]:
            raise PlanError(f"The split was already used as {s.state['split']}. It can't change now.")
        return sh, by

    def need_current(s):
        if not s.version:
            raise PlanError("The plan isn't locked yet. Finish plan.md, then run `statplan.py lock`.")
        if s.drifted():
            raise PlanError(
                "plan.md has changed since version %d. Record the change with `statplan.py amend` first."
                % s.version
            )

    def question_of(s, item):
        return (
            item
            if item[0] == "Q"
            else s.items.get(item, {}).get("question", "").strip()
            or s.items.get(s.items.get(item, {}).get("model", ""), {}).get("question", "")
        )

    def tainted(s, item):
        return item in s.state["exploratory"] or s.question_of(item) in s.state["exploratory"]

    def confirmatory(s, item):
        if item[0] == "B" and item in s.items:
            return item not in s.state["exploratory"] and s.confirmatory(
                s.items[item].get("model", "")
            )  # a fallback answers its model's question, as the same planned test
        return item in s.items and item in s.state["tests"] and not s.tainted(item)

    def tested(s, item):
        """Is this item's question answered with a test? `inference: estimation` means an estimate and interval, and no p-value."""
        q = s.items.get(s.question_of(item), {})
        return not q.get("inference", "test").lower().startswith("estimation")

    def languages(s):
        """The analysis languages named in the plan, such as ["stata"] or ["python", "r"]."""
        return [x.strip().lower() for x in s.head.get("language", "").split(",") if x.strip()]

    def set_tests(s, items):
        """The confirmatory tests and their families. Called only before the outcome is opened, so the count can't shrink or grow afterwards."""
        q = lambda k: items.get(items[k].get("question", ""), {})
        s.state["tests"] = {
            k: q(k).get("family") or "main"
            for k in items
            if k[0] == "M" and q(k).get("role", "").lower() == "confirmatory"
        }

    def valid(s, k):
        return validation(s, s.items, k)


NA = ("", "NA", "NaN", "nan", ".")


def _names(t):
    return [x.strip() for x in t.split(",") if x.strip() and x.strip().lower() != "nothing"]


def _amendments(P):
    f = P.root / "amendments.md"
    out = []
    for b in re.split(r"(?m)^## (?=A\d+:)", f.read_text(encoding="utf-8") if f.exists() else "")[1:]:
        out.append(
            {
                "title": b.splitlines()[0],
                **{m[1].lower(): m[2] for m in re.finditer(r"(?m)^- \*\*(.+?):\*\* (.*)$", b)},
            }
        )
    return out
