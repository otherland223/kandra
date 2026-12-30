#!/usr/bin/env python3
# Requirements: R-REG-10, R-REV-4, R-SEE-1, R-SEE-3
"""Look up results in the register, filtered to the current project unless cross-project visibility is on.

  ledger_query.py [--project P] [--status S] [--text WORDS] [--all-projects]

Project defaults to the project of the current folder. Other projects' results are shown only with
--all-projects AND visibility switched on (scope.py on), because they are hidden by default.
The scientist's decisions and dataset caveats are never hidden: use --decisions or --experiments.
Methods are not findings: --methods [--all-projects] lists ids, status and scripts of earlier analyses, never what they found.
"""
import argparse, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import ledger_check as K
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project")
    ap.add_argument("--status")
    ap.add_argument("--text")
    ap.add_argument("--all-projects", action="store_true")
    ap.add_argument("--decisions", action="store_true")
    ap.add_argument("--experiments", action="store_true")
    ap.add_argument("--methods", action="store_true", help="how earlier analyses were done (no results); works in a clean start")
    ap.add_argument("--with-expectations", action="store_true",
                    help="also show the scientist's stated expectations (main thread and lab-discovery only; never the critic)")
    ap.add_argument("--builds-on", help="list results that build on this R-id or Project:F-NNN")
    a = ap.parse_args()
    words = (a.text or "").lower().split()
    if a.decisions or a.experiments:
        name = "decisions.csv" if a.decisions else "experiments.csv"
        for r in C.read_csv(name) if a.decisions else C.latest(C.read_csv(name), "exp_id").values():
            if a.decisions and r.get("effect") == "expectation" and not a.with_expectations:
                continue
            blob = " ".join(str(v) for v in r.values()).lower()
            if all(w in blob for w in words):
                keys = (["decision_id", "date", "effect", "quote", "applies_to", "affects_findings", "affects_samples", "source_file"] if a.decisions
                        else ["exp_id", "title", "validity", "excluded_samples", "caveats", "raw_path"])
                print(" | ".join(str(r.get(k, ""))[:160] for k in keys))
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
        return
    own = scope.session(sid).get("project", C.project_of(os.getcwd())) if sid else C.project_of(os.getcwd())
    proj = a.project if a.project is not None else own
    vis = scope.visible(own, sid)
    fam = scope.family(own) if a.project is None else [proj]       # a project this one continues counts as its own
    if (a.all_projects or proj != own and proj not in scope.family(own)) and not vis:
        print(f"Other projects' findings are hidden (this session: {own or 'lab level'}). The scientist's decisions and dataset "
              "caveats are not: --decisions / --experiments. To show findings, ask the scientist, then: python3 ~/ledger/scope.py on")
        return
    visible_all = a.all_projects and vis
    eff = K.compute(C.HOME, C.LEDGER)
    for r in sorted(eff.values(), key=lambda r: (r["project"], r.get("origin_id") or r["result_id"])):
        if proj and not visible_all and r["project"] not in fam:
            continue
        if a.status and r["effective_status"] not in [x.strip() for x in a.status.split(",")]:
            continue
        if a.builds_on and a.builds_on not in [x.strip() for x in (r.get("builds_on") or "").replace(",", ";").split(";")]:
            continue
        hay = " ".join(str(r.get(k) or "") for k in ("result_id", "origin_id", "exp_ids", "claim", "notes")).lower()
        if words and not all(w in hay for w in words):
            continue
        print(f"{r['result_id']} | {r.get('origin_id', '')} | {K.WORDS[r['effective_status']]} | {r['claim'][:120]}"
              + (f" | builds on {r['builds_on']}" if r.get("builds_on") else "")
              + (f" | {r['flags'][0]}" if r["flags"] else "") + (f" | doc: {r['doc_path']}" if r.get("doc_path") else ""))


if __name__ == "__main__":
    main()
