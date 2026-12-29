"""What a result was made from: data, code, notebooks and tools, as fingerprints."""

import hashlib
import json
import re

from .store import Project, _amendments

SRC, NOTEBOOKS, KIT = "the code in src/", "the code in notebooks/", "the files in tools/"
FAKE = (
    "notebooks with fake-data tests"  # one fingerprint each, so adding another notebook later changes nothing
)
OUTPUT = (".pyc", ".log", ".smcl", ".lst", ".out", ".rhistory", ".rdata", ".ds_store")
CHUNK = re.compile(r"(?ms)^[ \t]*(`{3,})\{([A-Za-z][^}\n]*)\}[ \t]*\n(.*?)^[ \t]*\1[ \t]*$")


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _sha(P, path):
    """Fingerprint of a file's content. Large files are read again only if their size or time changed."""
    f = P.dir / "files.json"
    C = json.loads(f.read_text()) if f.exists() else {}
    st = path.stat()
    k = str(path)
    now_ = [st.st_size, st.st_mtime_ns]
    if C.get(k, [0, 0, 0])[:2] != now_:
        C[k] = [*now_, hashlib.sha256(path.read_bytes()).hexdigest()[:12]]
        f.write_text(json.dumps(C))
    return C[k][2]


def _files(folder, skip=()):
    """Every file in a folder, whatever the language, except caches, hidden files and program output."""
    if not folder.is_dir():
        return []
    out = []
    for f in sorted(folder.rglob("*")):
        parts = f.relative_to(folder).parts
        hidden = any(p.startswith(".") or p == "__pycache__" for p in parts)
        if f.is_file() and not hidden and parts[0] not in skip and f.suffix.lower() not in OUTPUT:
            out.append(f)
    return out


def _hash_files(P, files):
    """Line-end differences don't count, so Windows and Linux agree."""
    h = lambda f: hashlib.sha256(f.read_bytes().replace(b"\r", b"")).hexdigest()
    return _digest("|".join(f"{f.relative_to(P.root).as_posix()}:{h(f)}" for f in files))


def notebook_code(f):
    """The code in a notebook. Prose is left out, so editing a sentence doesn't make a result outdated."""
    text = f.read_text(encoding="utf-8", errors="ignore").replace("\r", "")
    if f.suffix == ".ipynb":
        cells = json.loads(text).get("cells", [])
        return "\n".join("".join(c["source"]) for c in cells if c.get("cell_type") == "code")
    return "\n".join(f"{m[2]}\n{m[3]}" for m in CHUNK.finditer(text))


def _notebooks(P):
    return [f for f in _files(P.root / "notebooks") if f.suffix.lower() in (".qmd", ".rmd", ".ipynb")]


def _analysis_notebooks(P):
    """Notebooks that can change a result. A report that only shows the log can't."""
    works = re.compile(r"\b(sp[._])?(load|log_\w+)\s*\(")
    return [f for f in _notebooks(P) if "report" not in f.name or works.search(notebook_code(f))]


def _hash_notebooks(P, files):
    parts = [(f.relative_to(P.root).as_posix(), notebook_code(f)) for f in files]
    return _digest("|".join(f"{n}:{_digest(c)}" for n, c in parts if c.strip()))


def _fake_data_notebooks(P):
    """{file: fingerprint} for every notebook that logs a fake-data or swap test. A call that is commented out doesn't count."""
    out = {}
    for f in _notebooks(P):
        code = notebook_code(f)
        live = "\n".join(l for l in code.splitlines() if not l.lstrip().startswith(("#", "*", "//")))
        if re.search(r"log_(simulation|swap_test)\s*\(", live):
            out[f.relative_to(P.root).as_posix()] = _digest(code)
    return out


def _made_from(P):
    """The data files, the code in src/ and notebooks/, and the tools, as they are now."""
    out = {}
    for k, d in P.items.items():
        if k[0] == "D" and d.get("file"):
            f = P.root / d["file"]
            out[f"{k} ({f.name})"] = _sha(P, f) if f.is_file() else "missing"
    out[SRC] = _hash_files(P, _files(P.root / "src"))
    out[NOTEBOOKS] = _hash_notebooks(P, _analysis_notebooks(P))
    out[KIT] = _hash_files(P, _files(P.root / "tools", skip=("steps",)))
    out[FAKE] = _fake_data_notebooks(P)
    return out


def _stamps(P):
    f = P.dir / "made_from.json"
    return json.loads(f.read_text()) if f.exists() else {}


def record_id(P=None):
    """Changes when the plan, data, code, tools, page settings or logged results change. It is printed in the report, so an outdated page can be recognized."""
    P = P or Project()
    pages = [f for f in (P.root / "_quarto.yml",) if f.exists()]
    L = [
        P.locked or P.text,
        json.dumps(_made_from(P), sort_keys=True),
        _hash_notebooks(P, _notebooks(P)),
        _hash_files(P, pages),
        *(f"{r['id']}{r['key']}" for r in P.log),
        str(len(_amendments(P))),
    ]
    return _digest("|".join(L))


def compare(P, results):
    """Which of these results were made from something that has changed since. Returns ({what: ids}, ids with an incomplete record).
    Notebook and tool fingerprints didn't exist before format 2. A missing one means not recorded, which isn't the same as changed.
    A fake-data test is compared with the notebooks that logged such tests when it was logged. If one was edited, deleted, or no longer
    logs a test, nothing shows that the old pass still holds."""
    S, here = _stamps(P), _made_from(P)
    changed, unrecorded = {}, []
    for r in results:
        s = S.get(r["key"], {})
        if not s or any(n not in s for n in (NOTEBOOKS, KIT)):
            unrecorded.append(r["id"])
        tested_on_fake_data = r["kind"] in ("simulation", "no effect", "swap")
        if tested_on_fake_data:
            for f, was in s.get(FAKE, {}).items():
                if here[FAKE].get(f) != was:
                    changed.setdefault(f, []).append(r["id"])
        for n in here:
            if not s or n == FAKE or n in (NOTEBOOKS, KIT) and n not in s:
                continue
            if tested_on_fake_data and (n[0] == "D" or n == NOTEBOOKS):
                continue  # they don't use the real data, and are often run before the other notebooks exist
            if s.get(n) != here[n]:
                changed.setdefault(n, []).append(r["id"])
    return changed, unrecorded
