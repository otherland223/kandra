"""From each requirement to its code and its tests, and from each code file to its place in the architecture.
Fails when something that is built has no code, no test and no result by hand, or when a code file is in no component or in two.
The links are the markers of StrictDoc in the files themselves. StrictDoc reads them for the web pages, this script for the check
without packages. StrictDoc says nothing about a marker in the wrong place, so this script does. The places are:
scope=file in the docstring of a Python file or in a comment of a shell script, scope=function in the docstring of a function,
scope=line in a comment of its own above the line, scope=range_start and range_end around several lines.
python3 tests/trace.py                check
python3 tests/trace.py write          check, and write docs/requirements/TESTS.md
python3 tests/trace.py links FOLDER   write copies of the documents with links from the architecture, for the web pages

@relation(R-QUA-3, scope=file)
"""
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "requirements"
MARK = re.compile(r"@relation\((R-[A-Z]+-\d+(?:, R-[A-Z]+-\d+)*), scope=(file|function|line|range_start|range_end)\)")
CODE = (".py", ".sh")
ABOVE = {"Container": "System", "Component": "Container"}


def read(p):
    return p.read_text(encoding="utf-8")


def nodes(name, kind):
    for block in re.split(r"\n(?=\[)", read(DOCS / name)):
        if block.startswith(f"[{kind}]"):
            yield dict(re.findall(r"^([A-Z_0-9]+|  VALUE): (?!>>>)(.*)$", block, re.M))


def files():
    """All files with code or instructions. Folders that are not part of the repository are left out."""
    for p in sorted(ROOT.rglob("*")):
        r = p.relative_to(ROOT)
        if p.is_file() and not any(x.startswith(".") or x == "__pycache__" for x in r.parts) and (p.suffix in CODE or r.parts[0] == "claude"):
            yield r.as_posix()


def markers(f):
    """Requirements, scope, name and lines of each marker that StrictDoc understands. The second value has the others."""
    text = read(ROOT / f); lines = text.split("\n"); found, places = [], []
    if f.endswith(".py"):
        tree = ast.parse(text)
        for node in [tree] + [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            if ast.get_docstring(node):
                doc, scope = node.body[0], "file" if node is tree else "function"
                places += [(n, scope) for n in range(doc.lineno, doc.end_lineno + 1)]
                found += [(m[1].split(", "), scope, getattr(node, "name", ""), None if node is tree else (node.lineno, node.end_lineno))
                          for m in MARK.finditer(ast.get_docstring(node)) if m[2] == scope]
        places += [(c.start[0], "line") for c in tokenize.generate_tokens(io.StringIO(text).readline) if c.type == tokenize.COMMENT and c.line.lstrip().startswith("#")]
    else:
        places = [(n, s) for n, l in enumerate(lines, 1) if re.match(r"\s*(#|<!--)", l) for s in ("file", "line")]
        found += [(m[1].split(", "), "file", "", None) for l in lines if re.match(r"\s*(#|<!--)", l) for m in MARK.finditer(l) if m[2] == "file"]
    wrong, start = [], {}
    for n, l in enumerate(lines, 1):
        for m in MARK.finditer(l):
            if (n, "line" if m[2].startswith("range") else m[2]) not in places:
                wrong.append(f"{f}:{n}: StrictDoc does not read scope={m[2]} here")
            elif m[2] == "line":
                found.append((m[1].split(", "), "line", title(lines[n]), (n + 1, n + 1)))
            elif m[2] == "range_start":
                start[m[1]] = n + 1
            elif m[2] == "range_end":
                a = start.pop(m[1], n)
                found.append((m[1].split(", "), "range", title(lines[a - 1]), (a, n - 1)))
        if "@" + "relation(" in l and not MARK.search(l) or re.search(r"#.*\bR-[A-Z]+-\d+", l) and "@" + "relation" not in l and f.endswith(CODE):
            wrong.append(f"{f}:{n}: a requirement is named without a marker that StrictDoc reads")
    return found, wrong + [f"{f}: the range for {r} has no end" for r in start]


def title(line):
    m = re.match(r"\s*(?:check|say|run|case\() ?(?:\"([^\"]+)\"|(\S+))", line)
    return (m[1] or m[2]) if m else line.strip()


def main(write, copy):
    wrong, need = [], {f["UID"]: dict(f, tests=[], manual=[], code=[], places=[]) for f in nodes("requirements.sdoc", "REQUIREMENT")}
    needs = {f["UID"] for f in nodes("requirements.sdoc", "NEED")}

    def link(where, r, key, text, place=None):
        if r not in need:
            wrong.append(f"{r} in {where} does not exist")
            return
        need[r][key].append(text)
        if place and place not in need[r]["places"]:
            need[r]["places"].append(place)

    marked = {}
    for f in list(files()) + ["ledger/INTERFACES.md"]:
        found, bad = markers(f); wrong += bad
        for tags, scope, name, lines in found:
            for r in tags:
                marked.setdefault(f, set()).add(r)
                if scope == "file" or not f.startswith("tests/"):
                    link(f, r, "code", f"[{f}](../../{f})", (f, None))
                else:
                    name = name.removeprefix("test_").replace("_", " ") if scope == "function" else name
                    link(f"{f} ({name})", r, "tests", f"[{Path(f).name}](../../{f}) {name}", (f, lines))
    for r, f in need.items():
        if f.get("INSTRUCTED_IN"):
            p, words = f["INSTRUCTED_IN"].split(": ", 1)
            if not (ROOT / p).is_file() or words not in read(ROOT / p):
                wrong.append(f"{r}: '{words}' is not in {p}")
            elif r not in marked.get(p, ()):
                wrong.append(f"{r}: {p} has no marker for it")
    for r, what, when, result in re.findall(r"^\| (R-[A-Z]+-\d+) \| (.+?) \| (.+?) \| (.+?) \|$", read(DOCS / "manual-checks.md"), re.M):
        link("manual-checks.md", r, "manual", f"{when}: {result}")

    elements = {f["UID"]: f for f in nodes("architecture.sdoc", "ELEMENT")}
    home = {}
    for uid, e in elements.items():
        up = elements.get(e.get("  VALUE"), {}).get("C4_LEVEL")
        if up != ABOVE.get(e["C4_LEVEL"]):
            wrong.append(f"{uid} is a {e['C4_LEVEL']}, but its parent is {up or 'missing'}")
        if e["C4_LEVEL"] == "Component" and not e.get("SOURCE"):
            wrong.append(f"{uid} names no files")
        for s in filter(None, e.get("SOURCE", "").split(", ")):
            if not (ROOT / s).exists():
                wrong.append(f"{uid}: {s} does not exist")
            home.setdefault(s, []).append(uid)
    where = {f: [u for s, us in home.items() for u in us if f == s or s.endswith("/") and f.startswith(s)] for f in files()}
    wrong += [f"{f} is in {'no component' if not us else ' and '.join(us)} of architecture.sdoc" for f, us in where.items() if len(us) != 1]

    built = {r: f for r, f in need.items() if f["STATUS"] != "Draft"}
    wrong += [f"{r} ({f['TITLE']}) has no test and no result by hand" for r, f in built.items() if not f["tests"] and not f["manual"]]
    wrong += [f"{r} ({f['TITLE']}) is named in no code file" for r, f in built.items() if not f["code"]]
    wrong += [f"{r} serves no need" for r, f in need.items() if f.get("  VALUE") not in needs]
    never = [r for r, f in built.items() if not f["tests"] and all(x.startswith("never") for x in f["manual"])]
    auto = sum(bool(f["tests"]) for f in built.values())
    line = f"{len(built)} requirements are built. {auto} have an automated test, {len(built) - auto - len(never)} only a check by hand. Never checked: {', '.join(never) or 'none'}. {len(need) - len(built)} not built yet: {', '.join(r for r in need if r not in built)}."
    row = lambda r, f: f"| {r} | {f['TITLE']} | {'<br>'.join(f['code'])} | {'<br>'.join(f['tests']) or 'none'} | {'<br>'.join(f['manual'])} |"
    page = ("# From each requirement to its code and tests\n\nWritten by `python3 tests/trace.py write`, not by hand. The requirements are in [requirements.sdoc](requirements.sdoc), the parts of the program in [architecture.sdoc](architecture.sdoc), the checks by hand in [manual-checks.md](manual-checks.md).\n\n"
            + line + "\n\n| Requirement | Title | Code | Automated tests | By hand |\n|---|---|---|---|---|\n" + "\n".join(row(r, f) for r, f in built.items()) + "\n")
    out = DOCS / "TESTS.md"
    if write:
        out.write_text(page, encoding="utf-8")
    elif not out.exists() or read(out) != page:
        wrong.append("TESTS.md is old: run python3 tests/trace.py write")
    if copy:
        add_links(Path(copy), need, elements, where)
    print(line, *wrong, sep="\n")
    return bool(wrong)


def add_links(folder, need, elements, where):
    """The files and requirements of each component. The links of the requirements themselves are the markers in the code."""
    for name in ("requirements.sdoc", "architecture.sdoc"):
        out = []
        for block in re.split(r"\n(?=\[)", read(DOCS / name)):
            uid = (re.search(r"^UID: (.*)$", block, re.M) or [0, ""])[1]
            more = ""
            if block.startswith("[ELEMENT]") and elements[uid]["C4_LEVEL"] == "Component":
                mine = [f for f, us in where.items() if us == [uid]]
                more = "".join(f"- TYPE: Parent\n  VALUE: {r}\n  ROLE: Allocated\n" for r, f in need.items() if any(p in mine and not lines for p, lines in f["places"]))
                more += "".join(f"- TYPE: File\n  VALUE: {f}\n" for f in mine)
            out.append(block.rstrip("\n") + "\n" + ("" if "\nRELATIONS:" in block else "RELATIONS:\n") + more if more else block)
        (folder / name).write_text("\n".join(out), encoding="utf-8")


sys.exit(main("write" in sys.argv[1:], sys.argv[2] if sys.argv[1:2] == ["links"] else None))
