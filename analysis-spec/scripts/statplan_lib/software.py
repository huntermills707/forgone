"""Languages and software versions. What is known about a language is in languages.json, so adding one needs no change here."""

import importlib.metadata as im
import json
import platform
import re
import shutil
import subprocess

from .store import TOOLS, PlanError, Project

PIN = r"\b([A-Za-z][\w.\-]*) v?(\d+(?:[.\-]\d+)+)\b"


def languages():
    return json.loads((TOOLS / "languages.json").read_text(encoding="utf-8"))


def language(name):
    """(name, what is known about it). A language that isn't in languages.json works too, through `statplan.py call`."""
    name = name.strip().lower()
    known = languages()
    first = (name.split() or [""])[0]  # `stata 18` is Stata
    name = next((k for k, d in known.items() if first == k or first in d["aliases"]), name)
    plain = dict(
        aliases=[], code=[], client=[], templates="scripts", status="no client. Use `statplan.py call`"
    )
    return name, known.get(name, {**plain, "lock": f"{re.sub(r'[^a-z0-9]+', '-', name)}-versions.txt"})


def _canonical(name):
    return language(name)[0]


def code_extensions():
    return {x for d in languages().values() for x in d["code"]} | {".qmd"}


def _run(command):
    if not shutil.which(command[0]):
        return ""
    return subprocess.run(command, capture_output=True, text=True).stdout.strip()


def _pairs(text):
    return {l.split()[0]: l.split()[1] for l in text.splitlines() if len(l.split()) == 2}


def _r_packages(names):
    if not names:
        return {}
    q = "for (p in c(%s)) if (requireNamespace(p, quietly = TRUE)) cat(p, as.character(packageVersion(p)), '\\n')"
    return _pairs(_run(["Rscript", "-e", q % ", ".join(f"'{n}'" for n in sorted(names))]))


def _reported(P, lang):
    """Versions the analysis itself reported with log_versions(). The only way for software that can't be asked from outside."""
    f = P.dir / "versions.json"
    return json.loads(f.read_text(encoding="utf-8")).get(lang, {}) if f.exists() else {}


def log_versions(language, versions):
    """Record the versions in use, as {"stata": "18.0", "reghdfe": "6.12.3"}. For software that can't be asked from outside."""
    P = Project()
    name = _canonical(language)
    if not isinstance(versions, dict) or not versions:
        raise PlanError('versions must be names and versions, such as {"stata": "18.0"}.')
    f = P.dir / "versions.json"
    known = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    known[name] = {str(k): str(v).strip() for k, v in versions.items()}
    f.write_text(json.dumps(known, indent=1), encoding="utf-8")


def installed(P, names):
    """Installed versions of the packages named in `settings`, where they can be found."""
    out = {}
    for lang in dict.fromkeys(map(_canonical, P.languages())):
        if lang == "python":
            for n in names:
                try:
                    out[n] = im.version(n)
                except im.PackageNotFoundError:
                    pass
        elif lang == "r":
            out.update(_r_packages(names))
        elif names:
            out.update({k: v for k, v in _environment(P, lang).items() if k in names})
    return out


def _read_all(files):
    return " ".join(f.read_text(encoding="utf-8", errors="ignore") for f in files if f.exists())


def _environment_r(P):
    text = _read_all(
        [
            *(P.root / "src").rglob("*.R"),
            *(P.root / "notebooks").glob("*.qmd"),
            *(P.root / "tools").glob("*.R"),
            P.root / "plan.md",
        ]
    )
    named = set(re.findall(r"(?:library|require)\((\w[\w.]*)\)", text))
    out = _r_packages(named | set(re.findall(r"\b([A-Za-z][\w.]*)::", text)))
    version = _run(["Rscript", "-e", "cat(as.character(getRversion()))"])
    return {**out, **({"R": version} if version else {})}


def _environment_python(P):
    """Packages from requirements.txt, those the code imports, and everything they need."""
    f = P.root / "requirements.txt"
    asked = [l.strip() for l in (f.read_text().splitlines() if f.exists() else [])]
    todo = [re.split(r"[^\w.\-]", l)[0] for l in asked if l and not l.startswith("#")]
    code = _read_all([*(P.root / "src").rglob("*.py"), *(P.root / "notebooks").glob("*.qmd")])
    names = im.packages_distributions()
    for m in set(re.findall(r"(?m)^\s*(?:import|from)\s+([A-Za-z_]\w*)", code)):
        todo += names.get(m, [])
    out = {"python": platform.python_version()}
    while todo:
        n = todo.pop()
        k = re.sub(r"[-_.]+", "-", n).lower()
        if k in out:
            continue
        try:
            out[k] = im.version(n)
        except im.PackageNotFoundError:
            continue
        todo += [re.split(r"[^\w.\-]", q)[0] for q in im.requires(n) or [] if "extra ==" not in q]
    return out


def _environment(P, lang):
    """Versions in use for one language: asked from the language itself, or reported by the analysis."""
    if lang == "python":
        return _environment_python(P)
    if lang == "r":
        return _environment_r(P)
    ask = language(lang)[1].get("versions")
    found = _pairs(_run([x.replace("{root}", str(P.root)) for x in ask])) if ask else {}
    return {**found, **_reported(P, lang)}


def freeze(P):
    """Write the versions in use, one file per language. Returns [(file name, number of versions)]."""
    out = []
    for lang in dict.fromkeys(map(_canonical, P.languages())):
        E, name = _environment(P, lang), language(lang)[1]["lock"]
        own, pip = {"python": "python", "r": "R"}.get(lang, lang), lang == "python"
        lines = ["# Versions this analysis was run with. Written by statplan.py"]
        if pip:
            lines[0] += f". Install with: pip install -r {name}"
        if not E:
            lines.append(
                "# None recorded yet. Report them from the analysis with log_versions, then run `statplan.py freeze`"
            )
        lines += [f"# {own} {E[own]}"] if own in E else []
        lines += [f"{k}{'==' if pip else ' '}{v}" for k, v in sorted(E.items()) if k != own]
        (P.root / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
        out.append((name, len(E)))
    return out


def environment_changes(P):
    out = []
    for lang in dict.fromkeys(map(_canonical, P.languages())):
        f = P.root / language(lang)[1]["lock"]
        if not f.exists():
            out.append(f"Software versions for {lang} aren't recorded. Run `statplan.py freeze`.")
            continue
        line = r"(?m)^(?:# )?([\w.\-]+?)(?:==| )(\d\S*)$"
        was = {m[1]: m[2] for m in re.finditer(line, f.read_text(encoding="utf-8"))}
        now_ = _environment(P, lang)
        if not was and not now_:
            out.append(
                f"No software versions are recorded for {lang}. Report them with log_versions, then run `statplan.py freeze`."
            )
            continue
        d = [f"{k} {was.get(k, 'not recorded')} to {v}" for k, v in sorted(now_.items()) if was.get(k) != v]
        if d:
            out.append(
                f"Software changed since {f.name} was written: {', '.join(d[:6])}{' and more' if len(d) > 6 else ''}. If the results still hold after rendering, run `statplan.py freeze`."
            )
    return out
