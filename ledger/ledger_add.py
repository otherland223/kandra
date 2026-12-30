#!/usr/bin/env python3
"""Append to the lab registers (append-only, locked). Used by Claude and the agents.

  ledger_add.py result   --project P --claim TEXT [--line L] [--source S] [--exp-ids E1;E2] [--status loose]
                         [--definition-id D] [--script PATH] [--figures P1;P2] [--doc PATH] [--builds-on R1;R2]
                         [--contradicts R3] [--critical-open TEXT] [--criterion D] [--grouping] [--notes N]
  ledger_add.py status   --id R-0001 --status critic_accepted --review FILE [--critical-open TEXT|--clear-critical]
                         [--review-model M] [--same-model yes|no] [--doc PATH] [--definition-id D]
                         [--builds-on R1;P:F-NNN] [--notes WHY]     (status rejected = critic REJECT)
                         critic_accepted needs the review once: its last lines say VERDICT: ACCEPT, or REVISE with TEXT_ONLY: yes
  ledger_add.py decision --quote "the scientist's words" --effect E [--scope S] [--applies-to R-0001;OtherProject:F-002] [--applies-to-match "batch 3"] [--affects-samples IDS]
                         [--source-file F] [--replaces D-OLD] [--notes N]
  ledger_add.py experiment --title T --raw-path P [--sample-sheet FILE] [--sample-sheet-state PI-confirmed] [--caveats TEXT] [--notes N]
  ledger_add.py experiment --id E01 [--validity void|partially_void|valid] [--decision D-...] [--caveats TEXT]   (changes one)
  ledger_add.py output   --type T --title T --file F [--cites R1;R2] [--status draft] [--review FILE] [--replaces O01]
                         a draft that the critic did not accept, or that was changed after the review, is written with that note

A result marked loose without --source and --exp-ids is written as no-source. Prints the new id.


@relation(R-REG-1, R-REG-2, R-REG-5, R-REG-6, R-REV-1, R-REV-2, R-OUT-2, scope=file)
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C


def live_definitions():
    import ledger_check as K
    ds = C.read_csv("decisions.csv")
    rep = K.replaced_ids(ds)
    return {d["decision_id"] for d in ds if d.get("effect") == "definition" and d["decision_id"] not in rep}


def C_split(v):
    return [x.strip() for x in (v or "").replace(",", ";").split(";") if x.strip()]


NONE = {"", "none", "-", "no", "n/a", "na"}


def clean_critical(v):
    return "" if v is None or v.strip().lower() in NONE else v.strip()


def refuse_unknown(results="", experiments="", decisions=""):
    """An id that is not in the register looks like a link and reaches nothing."""
    import ledger_check as K
    rs = C.latest(C.read_csv("results.csv"), "result_id")
    wrong = [i for i in C_split(results) if i not in set(rs) | {K.fid_of(r) for r in rs.values()}]
    wrong += [i for i in C_split(experiments) if i not in {e["exp_id"] for e in C.read_csv("experiments.csv")}]
    wrong += [i for i in C_split(decisions) if i not in {d["decision_id"] for d in C.read_csv("decisions.csv")}]
    if wrong:
        sys.exit(f"not in the register: {', '.join(wrong)}. Nothing was written. Look up the ids with ledger_query.py. "
                 "A new experiment is registered with: ledger_add.py experiment --title T --raw-path P")


def result(a):
    status = a.status
    if status == "critic_accepted":
        sys.exit("A new result is not reviewed yet. Register it, then use: status --id R-... --status critic_accepted --review FILE. Nothing was written.")
    if status not in C.RESULT_STATUS:
        sys.exit(f"unknown status {status}; use one of {sorted(C.RESULT_STATUS)}")
    note, why = a.notes or "", []
    refuse_unknown(";".join(filter(None, [a.builds_on, a.contradicts])), a.exp_ids, a.criterion)
    if C.S.rank(status) >= C.S.rank("loose") and not (a.source and a.exp_ids):
        status = "no-source"; why.append("no source or experiment given")
    if a.grouping or a.definition_id:
        if a.definition_id not in live_definitions():
            status = "provisional"; why.append("definition not confirmed by the scientist (register the scientist's yes with "
                                               "'decision --effect definition' and pass --definition-id)")
    note = " | ".join([note] + why).strip(" |")
    row = {"ts": C.now(), "project": a.project, "line": a.line or "", "claim": a.claim,
           "source": a.source or "", "exp_ids": a.exp_ids or "", "definition_id": a.definition_id or "",
           "script_path": a.script or "", "figure_paths": a.figures or "", "doc_path": a.doc or "", "status": status,
           "builds_on": a.builds_on or "", "contradicts": a.contradicts or "",
           "critical_open": clean_critical(a.critical_open), "criterion_decision_id": a.criterion or "",
           "same_model_review": "", "origin_id": "", "notes": note}
    out = C.append_rows("results.csv", C.RESULT_FIELDS, [], make=lambda rows: [dict(row, result_id=C.next_id(rows, "result_id", "R-"))])
    rid = out[0]["result_id"]
    print(rid if status == a.status else f"{rid} written as {status}: " + "; ".join(why))


def reviewed(path, status):
    """(why the review does not fit to the status or '', the open check that it names). The last lines count."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            tail = fh.read().strip().splitlines()[-4:]
    except OSError:
        return f"{path} cannot be read", ""
    last = {k: v.strip() for k, v in (l.split(":", 1) for l in tail if ":" in l)}          # of two verdicts the later one
    verdict = last.get("VERDICT", "")
    fits = {"critic_accepted": verdict == "ACCEPT" or verdict == "REVISE" and last.get("TEXT_ONLY") == "yes", "rejected": verdict == "REJECT"}
    if not fits.get(status, bool(verdict)):
        want = {"critic_accepted": "VERDICT: ACCEPT", "rejected": "VERDICT: REJECT"}.get(status, "a verdict")
        return f"{path} does not end with {want}", ""
    return "", clean_critical(last.get("CRITICAL_OPEN"))


def status(a):
    last = C.latest(C.read_csv("results.csv"), "result_id").get(a.id)
    if not last:
        sys.exit(f"no result {a.id}")
    if a.status not in C.RESULT_STATUS:
        sys.exit(f"unknown status {a.status}")
    refuse_unknown(a.builds_on)
    review = a.review or (last.get("review_path") if a.status == "critic_accepted" else "")
    if review or a.status == "critic_accepted":          # an earlier review is read again: it can be a rejection
        why, still_open = reviewed(review, a.status) if review else ("critic_accepted needs --review with the file of the critic", "")
        if why:
            sys.exit(why + ". Nothing was written.")
        if a.review and still_open and a.critical_open is None and not a.clear_critical:
            a.critical_open = still_open       # the critic named it, also when nobody passed it on
    row = dict(last)                       # a status row copies every column except ts, status and notes
    row.update({"ts": C.now(), "status": a.status, "notes": a.notes or ""})
    if a.critical_open is not None:
        row["critical_open"] = clean_critical(a.critical_open)
    if a.clear_critical:
        row["critical_open"] = ""
    if a.status in ("rejected", "superseded", "withdrawn", "not_reproduced"):
        row["review_path"] = ""            # the earlier review no longer counts
    if a.review:
        row["review_path"] = os.path.abspath(os.path.expanduser(a.review))
    if a.review_model:
        row["review_model"] = a.review_model
    if a.doc:
        row["doc_path"] = a.doc
    if a.builds_on:
        row["builds_on"] = ";".join(dict.fromkeys(C_split(row.get("builds_on")) + C_split(a.builds_on)))
    if row["status"] == "critic_accepted" and not (row.get("source") and row.get("exp_ids")):
        row["status"] = "provisional"
        row["notes"] = (row["notes"] + " | no source or experiment: give both in a new result").strip(" |")
    if a.definition_id:
        if a.definition_id not in live_definitions():
            sys.exit(f"{a.definition_id} is not a definition the scientist confirmed (or it was replaced); nothing written")
        row["definition_id"] = a.definition_id
    if row["status"] in ("critic_accepted",) and "definition not confirmed" in " ".join(
            r.get("notes", "") for r in C.read_csv("results.csv") if r.get("result_id") == a.id) \
            and row.get("definition_id") not in live_definitions():
        row["status"] = "provisional"
        row["notes"] = (row["notes"] + " | definition still not confirmed by the scientist").strip(" |")
    if a.review_model:
        row["same_model_review"] = a.same_model or ""
    if row["status"] == "critic_accepted" and row.get("critical_open"):
        row["status"] = "provisional"
        row["notes"] = (row["notes"] + " | critical check still open").strip(" |")
    C.append_rows("results.csv", C.RESULT_FIELDS, [row])
    print(f"{a.id} {row['status']}")


def decision(a):
    fields = C.S.DECISIONS
    if a.effect not in C.DECISION_EFFECTS:
        sys.exit(f"unknown effect {a.effect}; use one of {sorted(C.DECISION_EFFECTS)}")
    day = C.now()[:10]
    if a.applies_to_match:
        # resolve across ALL projects without showing their findings: match words in claim / exp ids / source
        words = a.applies_to_match.lower().split()
        hits = []
        for r in C.latest(C.read_csv("results.csv"), "result_id").values():
            blob = " ".join([r.get("claim", ""), r.get("exp_ids", ""), r.get("source", ""), r.get("origin_id", "")]).lower()
            if all(w in blob for w in words):
                hits.append(r.get("origin_id") or r["result_id"])
        a.applies_to = ";".join(dict.fromkeys(([a.applies_to] if a.applies_to else []) + hits))
        projs = {h.split(":")[0] for h in hits if ":" in h}
        print(f"applies to {len(hits)} result(s)" + (f" in {len(projs)} other project(s)" if projs else ""), file=sys.stderr)
    refuse_unknown(a.applies_to, decisions=a.replaces)
    row = {"date": day, "decided_by": "PI", "quote": a.quote, "source_file": a.source_file or "chat",
        "scope": a.scope or C.project_of(os.getcwd()), "applies_to": a.applies_to or "", "affects_samples": a.affects_samples or "",
        "effect": a.effect, "still_holds": "yes",
        "notes": ((a.notes or "") + (f" | replaces {a.replaces}" if a.replaces else "")).strip(" |")}
    out = C.append_rows("decisions.csv", fields, [], make=lambda rows: [dict(row, decision_id=C.next_id(rows, "decision_id", f"D-{day}-", width=1))])
    print(out[0]["decision_id"])
    if a.effect in ("excluded", "withdrawn", "provisional", "not_reproduced") and not a.applies_to:
        print("No result is named, so no status changes. Name them with --applies-to or --applies-to-match in a new decision "
              f"(--replaces {out[0]['decision_id']}).", file=sys.stderr)


def experiment(a):
    fields = C.S.EXPERIMENTS
    more = {"validity": a.validity, "caveats": a.caveats, "sample_sheet_path": a.sample_sheet, "exclusion_decision": a.decision}
    refuse_unknown(decisions=a.decision)
    if a.id:
        old = C.latest(C.read_csv("experiments.csv"), "exp_id").get(a.id)
        if not old:
            sys.exit(f"no experiment {a.id}")
        more.update(title=a.title, raw_path=a.raw_path, sample_sheet_state=a.sample_sheet_state, notes=a.notes)
        if a.sample_sheet_state == "PI-confirmed":
            more["pi_confirmed_on"] = C.now()[:10]
        C.append_rows("experiments.csv", fields, [dict(old, **{k: v for k, v in more.items() if v})])
        print(a.id)
        return
    if not (a.title and a.raw_path):
        sys.exit("a new experiment needs --title and --raw-path")
    row = {"title": a.title, "raw_path": a.raw_path, "sample_sheet_state": a.sample_sheet_state or "none",
           **{k: v or "" for k, v in more.items()}, "validity": a.validity or "valid", "prov": "claude", "notes": ((a.notes or "") + f" | kind: {a.kind}").strip(" |")}
    if a.sample_sheet_state == "PI-confirmed":
        row["pi_confirmed_on"] = C.now()[:10]
    out = C.append_rows("experiments.csv", fields, [], make=lambda rows: [dict(row, exp_id=C.next_id(rows, "exp_id", "E", width=2))])
    print(out[0]["exp_id"])


def draft_review(a):
    """Why this draft does not count as reviewed, or ''. Only the last review counts, and only for the text that the critic read."""
    if not a.review:
        return "no review by the critic given" if a.status == "draft" else ""
    review, draft = os.path.expanduser(a.review), os.path.expanduser(a.file)
    try:
        with open(review, encoding="utf-8", errors="replace") as fh:
            last = {k: v.strip() for k, v in (l.split(":", 1) for l in fh.read().strip().splitlines()[-4:] if ":" in l)}
        if last.get("VERDICT") != "ACCEPT":
            return "the last review does not end with VERDICT: ACCEPT, so the critic has to read the corrected draft again"
        if clean_critical(last.get("CRITICAL_OPEN")):
            return "the critic named a check that is still open: " + clean_critical(last["CRITICAL_OPEN"])
        if os.path.getmtime(draft) > os.path.getmtime(review):
            return "the draft was changed after the review"
    except OSError as e:
        return f"{e.filename} cannot be read"
    return ""


def output(a):
    refuse_unknown(a.cites)
    old = [x.strip() for x in re.split(r"[;,]", a.replaces or "") if x.strip()]
    unknown = set(old) - {r["output_id"] for r in C.read_csv("outputs.csv")}
    if unknown:
        sys.exit(f"unknown output {', '.join(sorted(unknown))}. Nothing was written.")
    fields, open_ = C.S.OUTPUTS, draft_review(a)
    row = {"type": a.type, "title": a.title, "file": os.path.abspath(os.path.expanduser(a.file)),
                                           "date": C.now()[:10], "status": a.status, "cites_findings": a.cites or "",
           "extraction": "claude", "notes": " | ".join([f"replaces {x}" for x in old] + ([f"critic: {open_}"] if open_ else [f"critic accepted: {os.path.abspath(os.path.expanduser(a.review))}"] if a.review else []))}
    out = C.append_rows("outputs.csv", fields, [], make=lambda rows: [dict(row, output_id=C.next_id(rows, "output_id", "O", width=2))])
    print(out[0]["output_id"])
    if open_:
        print(f"NOT accepted by the critic: {open_}. Tell the scientist.", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("@relation")[0].rstrip(), formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("result")
    for f in ("--line", "--source", "--exp-ids", "--definition-id", "--script", "--figures", "--doc", "--builds-on",
              "--contradicts", "--critical-open", "--criterion", "--notes"):
        r.add_argument(f)
    r.add_argument("--project", required=True); r.add_argument("--claim", required=True)
    r.add_argument("--status", default="loose")
    r.add_argument("--grouping", action="store_true", help="the result uses a grouping or definition of the scientist's")
    s = sp.add_parser("status")
    s.add_argument("--id", required=True); s.add_argument("--status", required=True)
    s.add_argument("--critical-open"); s.add_argument("--clear-critical", action="store_true")
    s.add_argument("--review"); s.add_argument("--review-model"); s.add_argument("--doc"); s.add_argument("--notes")
    s.add_argument("--definition-id"); s.add_argument("--same-model", default="yes"); s.add_argument("--builds-on")
    d = sp.add_parser("decision")
    d.add_argument("--quote", required=True); d.add_argument("--effect", required=True)
    for f in ("--scope", "--applies-to", "--affects-samples", "--source-file", "--notes", "--replaces", "--applies-to-match"):
        d.add_argument(f)
    e = sp.add_parser("experiment")
    for f in ("--id", "--title", "--raw-path", "--sample-sheet", "--caveats", "--decision"):
        e.add_argument(f)
    e.add_argument("--validity", choices=["valid", "partially_void", "void"])
    e.add_argument("--sample-sheet-state"); e.add_argument("--kind", default="lab-generated")
    e.add_argument("--notes")
    o = sp.add_parser("output")
    o.add_argument("--type", required=True); o.add_argument("--title", required=True); o.add_argument("--file", required=True)
    o.add_argument("--cites"); o.add_argument("--review", help="the last review of this draft"); o.add_argument("--status", default="draft"); o.add_argument("--replaces", help="ids of older versions, which are then no longer watched")
    a = ap.parse_args()
    {"result": result, "status": status, "decision": decision, "experiment": experiment, "output": output}[a.cmd](a)


if __name__ == "__main__":
    main()
