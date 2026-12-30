#!/usr/bin/env python3
"""Look up results in the register, filtered to the current project unless cross-project visibility is on.

  ledger_query.py [--project P] [--status S] [--text WORDS] [--all-projects]
  ledger_query.py --id R-0001[,D-2026-01-31-1,E01]   results, decisions and experiments in full, without their notes

Project defaults to the project of the current folder. Other projects' results are shown only with
--all-projects AND visibility switched on (scope.py on), because they are hidden by default.
The scientist's decisions and dataset caveats are never hidden: use --decisions or --experiments.
--cited-in FILE checks a draft: the status of each result it cites, never a claim. Exit code 1 when one must go.
Methods are not findings: --methods [--all-projects] lists ids, status and scripts of earlier analyses, never what they found.


@relation(R-REG-10, R-REV-4, R-SEE-1, R-SEE-3, R-OUT-1, scope=file)
"""
import argparse, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import ledger_check as K
import schema as S
import scope


SCRIPT = re.compile(r"[^\s`'\"(),;\[\]]+\.(?:py|R|r|sh|smk|nf|ipynb)\b")


def methods(words, projects, clean):
    """Where earlier analyses say how they were done: id, register status, Method section yes/no, scripts. No text is quoted,
    because a Method section can contain results."""
    import evidence as E
    eff, problem = E.register()
    n = 0
    for proj in projects:
        rows, seen = {}, set()
        docs = glob.glob(os.path.join(glob.escape(os.path.join(C.lab_root(), proj)), "findings", "*", "F-*.md"))
        for r in [r for r in eff if r["project"] == proj] + [{"doc_path": d} for d in sorted(docs)]:
            doc = r.get("doc_path") or ""
            if doc and os.path.realpath(doc) in seen and not r.get("result_id"):
                continue
            seen.add(os.path.realpath(doc))
            text = open(doc, encoding="utf-8", errors="replace").read() if os.path.isfile(doc) else ""
            m = re.search(r"(?ims)^#+ *(?:\d+[.)]? *)?(?:materials? and )?method[^\n]*\n(.*?)(?=^#{1,2} |\Z)", text)
            scripts = K.split(r.get("script_path")) or list(dict.fromkeys(SCRIPT.findall(m.group(1) if m else "")))
            if not (m or scripts):
                continue
            name = r.get("origin_id") or K.fid_of(r) or r.get("result_id") or f"{proj}:{os.path.basename(doc)[:-3]}"
            hay = " ".join([proj, name, str(r.get("claim") or ""), str(r.get("line") or ""), m.group(1) if m else ""] + scripts).lower()
            if all(w in hay for w in words):
                status = K.WORDS[r["effective_status"]] if r.get("result_id") else "not in the register"
                rows.setdefault((status, tuple(scripts), doc if m else ""), []).append(name)
        for (status, scripts, doc), names in rows.items():
            n += len(names)
            print(f"{', '.join(names[:3])}{f' and {len(names) - 3} more' if len(names) > 3 else ''} | {status} | Method section: {doc or 'no'} | scripts: "
                  + ("; ".join(s + ("" if os.path.exists(os.path.join(C.lab_root(), s)) or os.path.exists(os.path.join(C.lab_root(), proj, s)) else " (not found)") for s in scripts) or "none saved"))
        for f in E.work_folders(proj):
            if f.scripts and all(w in f"{proj} {f.name} {' '.join(x for x, _ in f.scripts)}".lower() for w in words):
                print(f"{proj}/{f.label} | folder | {E.plural(len(f.scripts), 'script')}: {'; '.join(x for x, _ in f.scripts[:5])}" + (" …" if len(f.scripts) > 5 else ""))
                n += 1
    if problem:
        print("WARNING: " + problem)
    print((f"{n} method(s). Parameters: read the script. Reuse only what is critic-reviewed; a rejected or withdrawn one is listed so you know it."
           + (" Clean start: scripts of this project and the ones it continues can be read; Method sections stay closed because they can contain "
              "results (the scientist can open them). Other projects' scripts: ask the scientist." if clean else "")) if n else
          f"No method found in {', '.join(projects)}" + (" with these words: run it again without --text." if words else ". Say where you looked in plan.json 'existing_methods'."))


HEADING = re.compile(r"\s*(#{1,6})\s+(.*?)\s*#*$|\s*\\((?:sub)*)section\*?\{(.*)\}\s*$|\s*(?:\*\*|__)([^*_]+)(?:\*\*|__):?\s*$")
WATCHED = re.compile(r"(?:(?:key|main)\s+)?(?:abstract|results?|findings|summary)\b")
FIGREF = re.compile(r"(?i)\b(?:fig(?:ure)?s?|tables?|sections?)\b\.?\s*[a-z]?\d+[a-z]?(?:\s*(?:,|and|to|-|&)\s*[a-z]?\d+[a-z]?(?=[\s.,;)\]]|$))*")
IDS = re.compile(r"\bR-\d{4,}\b|(?<![\w.-])[\w.-]+:F-\d+\b")


def pieces(text):
    """(line, kind, text) of a draft: headings with their level, and sentences. Code blocks, comments and links to files are left out."""
    text = re.sub(r"<!--.*?-->|^\s*(```|~~~).*?^\s*\1[^\n]*$", lambda m: "\n" * m[0].count("\n"), text, flags=re.S | re.M)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|(?<=\])\([^)\n]*\)", "", text)
    lines, para = text.split("\n"), []

    def sentences():
        if not para:
            return
        first, body = para[0][0], "\n".join(x for _, x in para)
        para.clear()
        cuts = [0] if body.lstrip().startswith("|") else [0] + [m.end() for m in re.finditer(
            r"(?<!\bvs)(?<!\bca)(?<!\bcf)(?<!\bal)(?<!e\.g)(?<!i\.e)(?<!\bfig)(?<!\bFig)(?<!\bno)(?<!approx)[.!?][)\"']?\s+(?!\[?(?:R-\d|[\w.-]+:F-\d))", body)]
        for a, b in zip(cuts, cuts[1:] + [len(body)]):
            if body[a:b].strip():
                yield first + body.count("\n", 0, a), 0, body[a:b]
    n = 0
    while n < len(lines):
        line = lines[n]; n += 1
        h = HEADING.match(line)
        under = n < len(lines) and line.strip() and not para and re.match(r"\s*(=+|-{3,})\s*$", lines[n])
        if h or under:
            yield from sentences()
            level = 1 if under and "=" in lines[n] else 2 if under else len(h[1]) if h[1] else 1 + len(h[3]) // 3 if h[4] else 7
            yield n, level, line.strip() if under else h[2] or h[4] or h[5] or ""
            n += bool(under)
        elif not line.strip():
            yield from sentences()
        else:
            if re.match(r"\s*([-*+]|\d+[.)])\s", line):
                yield from sentences()
                line = re.sub(r"^\s*([-*+]|\d+[.)])\s", "", line)
            para.append((n, line))
    yield from sentences()


def cited_in(path):
    """Status of each result that a draft cites, and sentences of Abstract and Results with a number but no id."""
    eff = K.compute(C.HOME, C.LEDGER)
    by_origin = {K.fid_of(r): r for r in eff.values() if K.fid_of(r)}
    where, bare, ranges, watch, skip, seen = {}, [], [], 0, 0, False
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    for n, level, s in pieces(text):
        if level:
            s = re.sub(r"^(?:[\divxIVX]+(?:\.\d+)*[.)]?\s+)+", "", s.replace("*", ""))
            name = s.strip().lower()
            watch = 0 if watch and level <= watch else watch
            skip = 0 if skip and level <= skip else skip
            if WATCHED.match(name) and not watch:
                watch, seen = level, True
            if name.startswith("changes from") and not skip:
                skip = level
        if skip:
            continue
        ids = IDS.findall(s)
        for i in ids:
            if n not in where.setdefault(i, []):
                where[i].append(n)
        if re.search(r"\bR-\d{4,}\s*(?:-|–|to|until|…|\.\.+)\s*(?:R-)?\d{4,}", s):
            ranges.append(n)
        if watch and not ids and re.search(r"\d", FIGREF.sub("", s)) and n not in bare:
            bare.append(n)
    out = {"take out": [], "repair the script or input": [], "mark or review": [], "fine": []}
    for i, lines in sorted(where.items()):
        r = eff.get(i) or by_origin.get(i)
        s = r["effective_status"] if r else None
        kind = ("take out" if s in (None, "withdrawn", "not_reproduced", "superseded", "rejected") else "repair the script or input" if s == "broken-link"
                else "mark or review" if S.at_risk(s) else "fine")
        out[kind].append(f"  {i}  {K.WORDS[s] if s else 'not in the register'}  (line {', '.join(map(str, lines))})")
    for kind, rows in out.items():
        if rows:
            print(kind + ":", *rows, sep="\n")
    if not where:
        print("No result ids found. Every sentence that states a result needs its id, for example [R-0012].")
    if ranges:
        print("write each id, not a range, line " + ", ".join(map(str, ranges)))
    if bare:
        print("a number but no id, line " + ", ".join(map(str, bare)))
    if not seen:
        print("No section Abstract or Results found, so numbers without an id were not looked for.")
    return bool(out["take out"] or out["repair the script or input"] or ranges or not where)


def in_full(r):
    """Everything the critic needs about one result. The notes are left out, because they can say what was hoped for."""
    print(f"{r['result_id']}  {r.get('origin_id') or ''}".rstrip(), f"  status: {K.WORDS[r['effective_status']]}" + (f" ({'; '.join(r['flags'])})" if r["flags"] else ""), f"  claim: {r['claim']}", sep="\n")
    if r.get("notes"):
        print("  notes: not shown")
    for k in ("exp_ids", "source", "script_path", "figure_paths", "definition_id", "criterion_decision_id", "builds_on", "contradicts", "critical_open", "review_path", "doc_path"):
        if r.get(k):
            print(f"  {k}: {r[k]}")


def other_in_full(wanted, expectations):
    """Decisions and experiments among the wanted ids. An expectation is named as such and not shown, so that the critic never reads it."""
    found = set()
    for name, field in (("decisions.csv", "decision_id"), ("experiments.csv", "exp_id")):
        for i, r in C.latest(C.read_csv(name), field).items():
            if i not in wanted:
                continue
            found.add(i)
            if r.get("effect") == "expectation" and not expectations:
                print(f"{i}\n  an expectation of the scientist: not shown")
            else:
                print(i, *(f"  {k}: {v}" for k, v in (r if expectations or not r.get("notes") else dict(r, notes="not shown")).items() if v and k != field), sep="\n")
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project")
    ap.add_argument("--status")
    ap.add_argument("--text")
    ap.add_argument("--id", help="results, decisions or experiments in full, separated by commas")
    ap.add_argument("--all-projects", action="store_true")
    ap.add_argument("--decisions", action="store_true")
    ap.add_argument("--experiments", action="store_true")
    ap.add_argument("--methods", action="store_true", help="how earlier analyses were done (no results); works in a clean start")
    ap.add_argument("--with-expectations", action="store_true",
                    help="also show the scientist's stated expectations (main thread and lab-discovery only; never the critic)")
    ap.add_argument("--cited-in", metavar="FILE", help="check a draft: the status of each result it cites")
    ap.add_argument("--builds-on", help="list results that build on this R-id or Project:F-NNN")
    a = ap.parse_args()
    if a.cited_in:
        sid = scope.current_sid()
        if sid and scope.clean(sid):
            sys.exit("Clean start is on: a draft rests on earlier results. Ask the scientist to end it first.")
        if not os.path.isfile(a.cited_in):
            sys.exit(f"no file {a.cited_in}")
        sys.exit(cited_in(a.cited_in))
    words = (a.text or "").lower().split()
    wanted = [x for x in re.split(r"[,;\s]+", a.id or "") if x]
    missing = set(wanted) - other_in_full(wanted, a.with_expectations)
    if wanted and not missing:
        return
    if a.id is not None and not wanted:
        sys.exit("--id needs an id, for example R-0001")
    if (a.decisions or a.experiments) and not wanted:
        name = "decisions.csv" if a.decisions else "experiments.csv"
        for r in C.read_csv(name) if a.decisions else C.latest(C.read_csv(name), "exp_id").values():
            if a.decisions and r.get("effect") == "expectation" and not a.with_expectations:
                continue
            blob = " ".join(str(v) for v in r.values()).lower()
            if all(w in blob for w in words):
                keys = (["decision_id", "date", "effect", "quote", "applies_to", "affects_findings", "affects_samples", "source_file"] if a.decisions
                        else ["exp_id", "title", "validity", "excluded_samples", "caveats", "raw_path"])
                cut = any(len(str(r.get(k, ""))) > 160 for k in keys)
                print(" | ".join(str(r.get(k, ""))[:160] for k in keys) + (f" … (cut, in full: --id {r[keys[0]]})" if cut else ""))
        return
    if a.methods:
        sid = scope.current_sid()
        own = (scope.session(sid).get("project", "") if sid else "") or C.project_of(os.getcwd())
        fam = scope.family(own)
        return methods(words, [a.project] if a.project else fam + [p for p in C.projects(C.lab_root()) if p not in fam] if a.all_projects or not own else fam,
                       bool(sid and scope.clean(sid)))
    sid = scope.current_sid()
    if sid and scope.clean(sid):
        print("Clean start is on for this session: earlier results are not listed. Use --decisions, --experiments or --methods; "
              "what exists (no results): plan_card.py find.")
        sys.exit(1 if missing else 0)
    own = scope.session(sid).get("project", C.project_of(os.getcwd())) if sid else C.project_of(os.getcwd())
    proj = a.project if a.project is not None else own
    vis = scope.visible(own, sid)
    fam = scope.family(own) if a.project is None else [proj]       # a project this one continues counts as its own
    if (a.all_projects or proj != own and proj not in scope.family(own)) and not vis:
        print(f"Other projects' findings are hidden (this session: {own or 'lab level'}). The scientist's decisions and dataset "
              "caveats are not: --decisions / --experiments. To show findings, ask the scientist, then: python3 ~/ledger/scope.py on")
        sys.exit(1 if missing else 0)
    visible_all = a.all_projects and vis
    eff = K.compute(C.HOME, C.LEDGER)
    for r in sorted(eff.values(), key=lambda r: (r["project"], r.get("origin_id") or r["result_id"])):
        if proj and not visible_all and r["project"] not in fam:
            continue
        if wanted:
            names = {r["result_id"], r.get("origin_id") or r["result_id"], K.fid_of(r) or r["result_id"]} & set(wanted)
            missing -= names
            if names:
                in_full(r)
            continue
        if a.status and r["effective_status"] not in [x.strip() for x in a.status.split(",")]:
            continue
        if a.builds_on and a.builds_on not in [x.strip() for x in (r.get("builds_on") or "").replace(",", ";").split(";")]:
            continue
        hay = " ".join(str(r.get(k) or "") for k in ("result_id", "origin_id", "exp_ids", "claim", "notes")).lower()
        if words and not all(w in hay for w in words):
            continue
        cut = f" … (cut, in full: --id {r['result_id']})" if len(r["claim"]) > 120 else ""
        print(f"{r['result_id']} | {r.get('origin_id', '')} | {K.WORDS[r['effective_status']]} | {r['claim'][:120]}{cut}"
              + (f" | builds on {r['builds_on']}" if r.get("builds_on") else "")
              + (f" | {r['flags'][0]}" if r["flags"] else "") + (f" | doc: {r['doc_path']}" if r.get("doc_path") else ""))
    if missing:
        sys.exit(f"not among the results that this session can see: {', '.join(sorted(missing))}")


if __name__ == "__main__":
    main()
