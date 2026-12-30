"""Draft handover: what exists for a project and the projects it continues (run as: plan_card.py handover [PROJECT]).
The document goes to ~/ledger/handover/<project>.md. The terminal shows counts and states only, no names from the scientist's work.

@relation(R-PLAN-5, scope=file)
"""
import json, os, re, sys
import labcommon as C
import evidence as E
import plan_card as P
import scope

TASK = re.compile(r"^\s*[-*] \[([ xX~-])\]\s*(.+)")


def pieces(f):
    """Planned pieces of a work folder: [(id, short text)] from plan.json rows, plan.md tasks and pre-registrations."""
    out = {}
    try:
        for r in json.load(open(os.path.join(f.path, "plan.json"), encoding="utf-8"))["rows"]:
            out[r["id"]] = P.norm(r.get("comparison"))
    except Exception:
        pass
    for _, l in E.plan_lines(f):
        m = TASK.match(l)
        if m:
            t = re.split(r"\s+[—–:|-]\s+", P.norm(m.group(2)).strip("*` "))[0].strip("*` ")[:80]
            if t:
                out.setdefault(t, t)
    try:
        for n in sorted(os.listdir(f.path)):
            if n.endswith("_null_hypothesis.json"):
                out.setdefault(n[:-len("_null_hypothesis.json")], n[:-len("_null_hypothesis.json")])
    except OSError:
        pass
    return list(out.items())


def piece_evidence(f, rid, text):
    q = [x for x in (E.phrases(rid), E.phrases(text)) if x]
    files = [x for x, t in f.texts if E.named(rid, x[0]) or any(t.share(p) == 1 for p in q)]
    res = [r for r in f.results for s in [" ".join(str(r.get(k) or "") for k in ("source", "script_path", "figure_paths", "line", "notes", "claim"))]
           if E.named(rid, s) or any(E.Text(s).share(p) == 1 for p in q)]
    return res, files


def verdicts(f):
    n = {}
    for name, _ in f.reviews:
        try:
            m = re.findall(r"^\W*VERDICT:\W*(ACCEPT|REVISE|REJECT)", open(os.path.join(f.path, name), encoding="utf-8", errors="replace").read(), re.M)
        except OSError:
            m = []
        k = m[-1] if m else "no verdict"
        n[k] = n.get(k, 0) + 1
    return ", ".join(f"{v} {k}" for k, v in sorted(n.items())) or "none"


def main(project):
    root = C.lab_root()
    if not project or not os.path.isdir(os.path.join(root, project)):
        raise P.PlanError(f"no project folder '{project}' in {root}: plan_card.py handover PROJECT")
    projects = scope.family(project)
    L = [f"# Handover for {project}: DRAFT made by a script on {C.now()[:10]}, not checked by anybody", "",
         "It lists what exists (files, dates, review state), not what was found. 'No files found' does not mean 'never run'.", "",
         "Projects: " + ", ".join([project] + [f"{p} (continued here)" for p in projects[1:]]), ""]
    T = [f"handover draft for 1 project and {len(projects) - 1} linked project(s)"]
    log, proposed, asks, n_folder = P.read_log(), [], [], 0
    told = {x for e in log if e["event"] == "set" and e.get("status") == "shown" for x in [(e["plan"], i) for i in e["rows"]]}
    for proj in projects:
        if not os.path.isdir(os.path.join(root, proj)):
            L += [f"## {proj}", f"No folder found at {os.path.join(root, proj)}.", ""]
            T.append("- a linked project folder was not found")
            continue
        rs = [r for r in E.register()[0] if r["project"] == proj]
        L += [f"## {proj}", f"Register: {E.describe(rs, []) or 'no results registered for this project'}.", ""]
        n = {k: sum(E.review(r) == k for r in rs) for k in ("not reviewed", "reviewed", "rejected", "superseded")}
        T.append(f"- project {projects.index(proj) + 1}: {len(rs)} registered results: " + ", ".join(f"{v} {k}" for k, v in n.items()))
        for f in E.work_folders(proj):
            ps = pieces(f)
            if not (f.files or f.results or f.reviews or f.scripts or ps):
                continue
            n_folder += 1
            md = E.plan_lines(f)
            days = sorted(d[:10] for _, d in f.files + f.scripts + f.reviews)
            L += [f"### {P.cell(f.label)}", f"- Files: {E.describe([], f.files) or 'no result files found'}; {E.plural(len(f.scripts), 'script')}; dates {days[0]} to {days[-1]}" if days
                  else "- No result files found", f"- Register: {E.describe(f.results, []) or 'no result points to this folder'}",
                  f"- Critic review files: {verdicts(f)}"]
            if f.unread:
                L.append(f"- {E.plural(f.unread, 'subfolder')} could not be read")
            with_, without, seen = [], [], set()
            for rid, text in ps:
                ev = piece_evidence(f, rid, text)
                same = (tuple(r["result_id"] for r in ev[0]), tuple(ev[1]))
                if any(ev) and same in seen:
                    continue                            # a plan row and its task: the same files
                seen.add(same)
                (with_ if any(ev) else without).append((rid, text, ev))
            L += [f"- Planned piece '{P.cell(t)}': {E.describe(*ev)}" for _, t, ev in with_[:40]]
            if len(with_) > 40:
                L.append(f"- and {len(with_) - 40} more planned pieces with files")
            if without:
                L.append(f"- No files found under these names in {P.cell(f.label)} (the files may have other names): "
                         + "; ".join(P.cell(t) for _, t, _ in without[:40]) + (f"; and {len(without) - 40} more" if len(without) > 40 else ""))
            qs = [i for i, l in md if re.match(r"\W*(open questions?|questions? (to|for) the scientist)\b", l, re.I)]
            if qs:
                asks.append(f"{proj}/{P.cell(f.label)}/plan.md, line {', '.join(map(str, qs[-3:]))}")
            L.append("")
            late = [(t, ev) for rid, t, ev in with_ if (P.key(f.path), rid) not in told] or ([("all work in " + f.label, (f.results, f.files))] if f.files and not ps else [])
            proposed += [(proj, f, t, ev) for t, ev in late]
            T.append(f"  - work folder {n_folder} ({days[0] if days else 'no date'} to {days[-1] if days else 'no date'}): {E.plural(len(f.files), 'result file')}, "
                     f"{E.plural(len(f.results), 'registered result')} ({sum(E.review(r) == 'not reviewed' for r in f.results)} not reviewed), "
                     f"planned pieces: {len(with_)} with files, {len(without)} with no files found under their name")
        placed = {r["result_id"] for f in E.work_folders(proj) for r in f.results}
        loose = [r for r in rs if r["result_id"] not in placed]
        if loose:
            L += [f"Results that point to no folder found here: {E.describe(loose, [])}.", ""]
    everything = [r for r in E.register()[0] if r["project"] in projects]
    silent = [r for r in everything if E.review(r) != "superseded" and not r.get("doc_path")]
    L += ["## shown to the scientist, as far as known",
          f"{E.plural(len(told), 'plan row')} noted as shown. {E.plural(len(silent), 'registered result')} with no finding document and no note that they were shown: "
          f"{E.describe(silent, []) or 'none'}. The chat itself was not read, so ask the scientist.", "",
          "## Open questions", *([f"- see {x}" for x in asks] or ["- no 'Open questions' heading found in the plan.md files"]), "",
          "## Proposed rows for a plan card: DRAFT, needs the scientist's check", ""]
    proposed.sort(key=lambda x: (-sum(E.review(r) == "not reviewed" for r in x[3][0]), -len(x[3][0]), x[1].name))
    if proposed:
        L += ["First proposal for every row: report what already exists, after the critic has reviewed it. No new pipeline.", "", "| Row | Comparison | Where | Exists |", "|---|---|---|---|"]
        L += [f"| H{i} | {P.cell(t)} | {proj}/{P.cell(f.label)} | {E.describe(*ev)} |" for i, (proj, f, t, ev) in enumerate(proposed[:15], 1)]
        L += [f"\nand {len(proposed) - 15} more pieces above"] if len(proposed) > 15 else []
    else:
        L.append("No piece with files was found.")
    if E.register()[1]:
        L += ["", "WARNING: " + E.register()[1]]
        T.append("WARNING: " + E.register()[1])
    out = os.path.join(C.LEDGER, "handover", f"{project}.md")
    scope.write_text(out, "\n".join(L) + "\n")
    T += [f"- not documented and no note that they were shown: {len(silent)}", f"- open-question sections: {len(asks)}; proposed rows (draft): {min(len(proposed), 15)} of {len(proposed)}",
          f"written: {out}"]
    print("\n".join(T))
