"""From each requirement to its code and its tests, and from each code file to its place in the architecture.
Fails when something that is built has no code, no test and no result by hand, or when a code file is in no component or in two.
A Python test names its requirements behind "def test_...:", a shell check or hook case at the end of its line.
A code file names them near its top: "# Requirements: R-..., R-...". An instruction to the AI is named by the requirement itself.
python3 tests/trace.py                check
python3 tests/trace.py write          check, and write docs/requirements/TESTS.md
python3 tests/trace.py links FOLDER   write copies of the documents with links to tests, code and components, for the web pages"""
# Requirements: R-QUA-3
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "requirements"
IDS = r"R-[A-Z]+-\d+(?:, R-[A-Z]+-\d+)*"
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


def tests():
    """File, name of the test, its requirements, first and last line."""
    for f in sorted((ROOT / "tests").glob("*")):
        if f.suffix not in CODE or f.name == "trace.py":
            continue
        lines = read(f).split("\n")
        for n, line in enumerate(lines):
            if m := re.match(rf"(\s*)def (test_\w+)\(.*# ({IDS})$", line):
                end = next((k for k in range(n + 1, len(lines)) if lines[k].strip() and len(lines[k]) - len(lines[k].lstrip()) <= len(m[1])), len(lines))
                while not lines[end - 1].strip():
                    end -= 1
                yield f.name, m[2][5:].replace("_", " "), m[3].split(", "), (n + 1, end)
            elif m := re.match(rf"(?:check|say|run|case\() ?(?=\"([^\"]+)\"|(\S+)).*# ({IDS})$", line) or re.match(rf"# ({IDS}): (.+)$", line):
                name, tags = (m[1] or m[2], m[3]) if m.re.groups == 3 else (m[2], m[1])
                yield f.name, name, tags.split(", "), (n + 1, n + 1)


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

    for file, name, tags, lines in tests():
        for r in tags:
            link(f"{file} ({name})", r, "tests", f"[{file}](../../tests/{file}) {name}", (f"tests/{file}", lines))
    for f in files():
        if f.endswith(CODE) and (m := re.search(rf"^# Requirements: ({IDS})$", read(ROOT / f), re.M)):
            for r in m[1].split(", "):
                link(f, r, "code", f"[{f}](../../{f})", (f, None))
    for r, f in need.items():
        if f.get("INSTRUCTED_IN"):
            p, words = f["INSTRUCTED_IN"].split(": ", 1)
            if (ROOT / p).is_file() and words in read(ROOT / p):
                link(r, r, "code", f"[{p}](../../{p})", (p, None))
            else:
                wrong.append(f"{r}: '{words}' is not in {p}")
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
    """Links with line numbers are only in the copy, because in the original they would soon be wrong."""
    for name in ("requirements.sdoc", "architecture.sdoc"):
        out = []
        for block in re.split(r"\n(?=\[)", read(DOCS / name)):
            uid = (re.search(r"^UID: (.*)$", block, re.M) or [0, ""])[1]
            more = ""
            if block.startswith("[REQUIREMENT]"):
                for path, lines in need[uid]["places"]:
                    more += f"- TYPE: File\n  VALUE: {path}\n" + (f"  LINE_RANGE: {lines[0]}, {lines[1]}\n" if lines else "")
            elif block.startswith("[ELEMENT]") and elements[uid]["C4_LEVEL"] == "Component":
                mine = [f for f, us in where.items() if us == [uid]]
                more = "".join(f"- TYPE: Parent\n  VALUE: {r}\n  ROLE: Allocated\n" for r, f in need.items() if any(p in mine and not lines for p, lines in f["places"]))
                more += "".join(f"- TYPE: File\n  VALUE: {f}\n" for f in mine)
            out.append(block.rstrip("\n") + "\n" + ("" if "\nRELATIONS:" in block else "RELATIONS:\n") + more if more else block)
        (folder / name).write_text("\n".join(out), encoding="utf-8")


sys.exit(main("write" in sys.argv[1:], sys.argv[2] if sys.argv[1:2] == ["links"] else None))
