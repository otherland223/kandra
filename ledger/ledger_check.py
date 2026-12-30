#!/usr/bin/env python3
"""Lab ledger check: the effective status of every result, from the registers. Read-only over the projects.

Effective status = worst of: the result's last own status; PI decisions naming it (by result id or origin id);
a void experiment in its exp_ids; a data file of its experiment that changed or is missing
(data_store.py check, -> provisional); a data file that was replaced after the result was registered (-> provisional); a replaced definition (-> provisional); an open critical check (-> provisional). Flags (shown, not a status):
broken link (script or input missing), contradiction, experiment partially void,
finding document missing or out of date.

Writes STALE.md, STALE_brief.txt, OVERVIEW.txt (<= 8 lines) and FINDINGS.md into the ledger.
  ledger_check.py [--project P]     also writes OVERVIEW_<P>.txt filtered to that project
  ledger_check.py --brief [--project P]   print the cached overview (for hooks), no recomputation


@relation(R-REG-2, R-REG-3, R-REG-4, R-REG-5, R-REG-8, R-REG-9, R-DATA-3, R-DATA-4, R-REV-4, scope=file)
"""
import argparse, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import schema as S
WORDS = S.WORDS
EFFECT = {"withdrawn": "withdrawn", "excluded": "withdrawn", "provisional": "provisional",
          "premise-open": "provisional", "not_reproduced": "not_reproduced"}
SECTIONS = ["In short", "Question", "Data", "Definitions and criteria", "Method", "Result", "Interpretation", "Critic review",
            "Limits and other explanations", "Builds on and used by", "How to confirm", "History"]


FID = re.compile(r"/([^/]+)/findings/(F-\d+)_[^/]*/")


def fid_of(r):
    """P:F-NNN for a result: its origin id (when it came from another register) or derived from its finding folder."""
    if r.get("origin_id"):
        return r["origin_id"]
    m = FID.search(r.get("doc_path") or "")
    return f"{m.group(1)}:{m.group(2)}" if m else ""


def split(s):
    return [x.strip() for x in re.split(r"[;,]", s or "") if x.strip()]


def replaced_ids(decisions):
    out = set()
    for d in decisions:
        out.update(re.findall(r"replaces\s+(D-[\d-]+)", d.get("notes", "")))
    return out


def doc_problem(path, status):
    if not path:
        return ""
    if not os.path.exists(path):
        return "finding document missing"
    text = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"^Status:\s*([^\s·]+)", text, re.M)
    if not m:
        return "finding document has no status line"
    shown = m.group(1).strip()
    if shown not in (status, WORDS.get(status, "?").split(" ")[0]) and shown != status:
        return f"finding document says '{shown}', register says '{status}'"
    missing = [s for s in SECTIONS if not re.search(rf"^##\s+{re.escape(s)}\b", text, re.M | re.I)]
    return f"finding document lacks {', '.join(missing[:3])}" if missing else ""


def data_problems(ledger):
    """exp_id -> what the last data_store.py check found wrong with its files."""
    try:
        with open(os.path.join(ledger, "data_state.json"), encoding="utf-8") as fh:
            bad = json.load(fh).get("problems", {})
    except (OSError, ValueError):
        return {}
    out = {}
    for p, r in C.latest(C.read_csv("CATALOGUE.csv", ledger), "path").items():
        for e in split(r.get("exp_id")) if p in bad else []:
            out.setdefault(e, []).append(f"data file {bad[p]}: {os.path.basename(p)} ({e})")
    return out


def data_replaced(ledger):
    """exp_id -> [(when, what)] for each file whose registered content was replaced."""
    last, out = {}, {}
    for r in C.read_csv("CATALOGUE.csv", ledger):
        old = last.get(r["path"])
        if old and old["sha256"] != r["sha256"]:
            for e in split(r.get("exp_id")):
                out.setdefault(e, []).append((r["added"], f"data file replaced on {r['added'][:10]} ({r['decision_id']}), computed with the old one: {os.path.basename(r['path'])}"))
        last[r["path"]] = r
    return out


def compute(home, ledger):
    data, newer = data_problems(ledger), data_replaced(ledger)
    first = {}
    for r in C.read_csv("results.csv", ledger):
        first.setdefault(r["result_id"], r.get("ts", ""))
    results = C.latest(C.read_csv("results.csv", ledger), "result_id")
    decisions = C.read_csv("decisions.csv", ledger)
    exps = {e["exp_id"]: e for e in C.read_csv("experiments.csv", ledger)}
    replaced = replaced_ids(decisions)
    by_target = {}
    for d in decisions:
        if d.get("decision_id") in replaced:
            continue                       # withdrawn or replaced by a later decision of the scientist's
        eff = EFFECT.get((d.get("effect") or "").strip())
        if not eff or (d.get("still_holds") or "").strip() not in ("yes", "open", "unconfirmed"):
            continue
        for t in set(split(d.get("affects_findings")) + split(d.get("applies_to"))):
            by_target.setdefault(t, []).append((eff, d["decision_id"], d.get("still_holds", "")))
    out = {}
    for rid, r in results.items():
        status, flags = r.get("status") or "loose", []
        if status not in S.ORDER:
            flags.append(f"unknown status '{status}' read as not reviewed"); status = "loose"
        worst = status
        targets = [t for t in (rid, fid_of(r)) if t]
        for t in targets:
            for eff, did, hold in by_target.get(t, []):
                flags.append(f"{WORDS[eff]} by the scientist's decision {did}" + (" (the scientist's confirmation pending)" if hold == "unconfirmed" else ""))
                worst = S.worse(eff, worst)
        for e in split(r.get("exp_ids")):
            v = (exps.get(e) or {}).get("validity", "")
            if v == "void":
                worst = S.worse("withdrawn", worst); flags.append(f"experiment {e} is void")
            elif v == "partially_void":
                flags.append(f"experiment {e} partly void: {(exps[e].get('exclusion_decision') or exps[e].get('excluded_samples') or '')[:60]}")
        for e in split(r.get("exp_ids")):
            for what in data.get(e, []) + [w for when, w in newer.get(e, []) if first[rid] <= when]:
                worst = S.worse("provisional", worst); flags.append(what)
        if r.get("critical_open"):
            worst = S.worse("provisional", worst); flags.append(f"critical check open: {r['critical_open'][:80]}")
        if r.get("definition_id") in replaced:
            worst = S.worse("provisional", worst)
            flags.append(f"computed with a replaced definition ({r['definition_id']})")
        if r.get("contradicts"):
            flags.append(f"contradicts {r['contradicts']}")
        if worst != "superseded":
            missing = [s.strip() for s in (r.get("script_path") or "").split(";") if s.strip().startswith("/") and not os.path.exists(s.strip())]
            if missing:
                worst = S.worse("broken-link", worst)
                flags.append("broken link: " + "; ".join(os.path.basename(m) for m in missing[:2]))
        dp = doc_problem(r.get("doc_path", ""), worst)
        if dp:
            flags.append(dp)
        out[rid] = dict(r, effective_status=worst, flags=flags)
    # a result built on a withdrawn / not reproduced / superseded / provisional one is at most provisional (one hop per
    # pass; repeated until stable so chains propagate)
    by_origin = {fid_of(r): k for k, r in out.items() if fid_of(r)}
    for k, r in out.items():
        for b in split(r.get("builds_on")):
            if b not in out and b not in by_origin:
                r["flags"].append(f"builds on {b}, which is not in the register (check the id)")
    for _ in out:                          # a chain is at most as long as the register
        changed = False
        for k, r in out.items():
            for b in split(r.get("builds_on")):
                up = out.get(b) or out.get(by_origin.get(b, ""))
                if up and S.rank(up["effective_status"]) <= S.rank("provisional") and S.rank(r["effective_status"]) > S.rank("provisional"):
                    r["effective_status"] = "provisional"
                    r["flags"].append(f"builds on {b}, which is {WORDS[up['effective_status']]}")
                    changed = True
        if not changed:
            break
    return out


CRIT_BY_RESULT = re.compile(r"\b(should|must|ought to|will)\s+(get|give|yield|show|find|return|leave)\b.{0,60}\b(only|exactly|just)\b"
                            r"", re.I)


def result_phrased(decisions):
    """Decisions whose wording fixes the outcome a criterion must produce, unless already marked expectation."""
    return [d for d in decisions if CRIT_BY_RESULT.search(d.get("quote", "")) and d.get("effect") != "expectation"]


def outputs_at_risk(ledger, eff):
    by_origin = {fid_of(r): r for r in eff.values() if fid_of(r)}
    risky, outputs = [], C.read_csv("outputs.csv", ledger)
    replaced = {x for o in outputs for x in re.findall(r"\breplaces (O\d+)", o.get("notes") or "")}
    for o in outputs:
        if o.get("output_id") in replaced:
            continue
        bad = []
        for c in split(o.get("cites_findings")):
            r = eff.get(c) or by_origin.get(c)
            if r and S.at_risk(r["effective_status"]):
                bad.append(f"{c} ({WORDS[r['effective_status']]})")
        if bad:
            bad.sort(key=lambda x: S.rank(next((k for k in S.ORDER if f"({WORDS[k]})" in x), "loose")))
            risky.append((o, bad))
    risky.sort(key=lambda ob: S.rank(next((k for k in S.ORDER if f"({WORDS[k]})" in ob[1][0]), "loose")))
    return risky


def overview(eff, risky, decisions, project=""):
    rs = [r for r in eff.values() if not project or r["project"] == project]
    lines = []
    fix_out = [f"{o.get('title', '')[:60]} cites {bad[0]}" for o, bad in risky
               if not project or project in (o.get("file") or "")]
    fix = []
    by_decision = [r for r in rs if r["effective_status"] in ("withdrawn", "provisional") and r["status"] not in
                   ("withdrawn", "provisional", "superseded", "rejected") and any("the scientist's decision" in f for f in r["flags"])]
    if by_decision:
        parts = []
        for st in ("withdrawn", "provisional"):
            grp = [r for r in by_decision if r["effective_status"] == st]
            if grp:
                ids = sorted({m.group(1) for r in grp for f in r["flags"] if f.startswith(WORDS[st])
                              for m in [re.search(r"decision (D-[\d-]+)", f)] if m})
                parts.append(f"{len(grp)} {st}" + (f" (your decision {ids[-1]})" if ids else ""))
        fix.append(" · ".join(parts) + " — check figures and texts that use them (STALE.md)")
    fix += fix_out
    stale_acc = [r for r in rs if r["status"] in ("critic_accepted",)
                 and r["effective_status"] in ("withdrawn", "provisional")]
    if stale_acc:
        fix.append(f"{len(stale_acc)} findings still read as accepted but are withdrawn or provisional (see STALE.md)")
    for i, item in enumerate(fix[:2]):
        more = f"  (+{len(fix)-2} more in STALE.md)" if i == 1 and len(fix) > 2 else ""
        lines.append(("To fix        " if i == 0 else "              ") + item + more)
    broken = sorted({f for r in rs for f in r["flags"] if f.startswith("data file ")})
    if broken:
        lines.append(f"Data          {broken[0]}" + (f"  (+{len(broken) - 1} more)" if len(broken) > 1 else ""))
    crit = [r for r in rs if r.get("critical_open")]
    if crit:
        lines.append(f"Open checks   {len(crit)} results wait for a critical check, e.g. {crit[0]['critical_open'][:60]}")
    rp = result_phrased(decisions)
    if rp and not project:
        lines.append(f"Criteria      {len(rp)} decision(s) phrase a criterion by its expected result, e.g. {rp[0]['decision_id']} — "
                     "criterion written from an expected result; check it with the scientist")
    unconf = [d for d in decisions if (d.get("still_holds") or "") == "unconfirmed"]
    if unconf and not project:
        lines.append(f"To confirm    {len(unconf)} notes taken from your messages wait for your yes/no (decisions.csv)")
    pub = [(o, bad) for o, bad in risky if (o.get("status") or "") in ("submitted", "presented")]
    if pub and not project:
        o, bad = pub[0]
        lines.append(f"Public        {o.get('title', '')[:50]} ({o.get('status')}) cites {bad[0]}")
    recent = {}
    for r in eff.values():
        if not r.get("origin_id"):
            recent[r["project"]] = max(recent.get(r["project"], ""), r.get("ts", ""))
    if recent:
        lines.append("Recent        " + " · ".join(f"{p} ({t[:10]})" for p, t in sorted(recent.items(), key=lambda x: x[1], reverse=True)[:3]))
    return lines[:8]


def findings_md(eff, ledger):
    lines = [f"# All findings — {time.strftime('%Y-%m-%d %H:%M')}",
             "Generated by ledger_check.py — open this file, not the CSVs. Status is the register's effective status; each line links to the finding document.", ""]
    order = list(reversed(S.ORDER))
    for proj in sorted({r["project"] for r in eff.values()}):
        lines.append(f"## {proj}")
        for st in order:
            rs = sorted((r for r in eff.values() if r["project"] == proj and r["effective_status"] == st),
                        key=lambda r: r.get("origin_id") or r["result_id"])
            if not rs:
                continue
            lines.append(f"### {WORDS[st]} ({len(rs)})")
            for r in rs:
                name = r.get("origin_id") or r["result_id"]
                link = f"[{name}](<{os.path.relpath(r['doc_path'], ledger)}>)" if r.get("doc_path") else name
                lines.append(f"- {link} — {r['claim'][:110]}" + (f"  ⚠ {r['flags'][0]}" if r["flags"] else ""))
        lines.append("")
    return "\n".join(lines)


def write(ledger, name, text):
    tmp = os.path.join(ledger, f"{name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, os.path.join(ledger, name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=C.HOME)
    ap.add_argument("--ledger", default=C.LEDGER)
    ap.add_argument("--project", default="")
    ap.add_argument("--brief", action="store_true")
    a = ap.parse_args()
    if a.brief:
        p = os.path.join(a.ledger, f"OVERVIEW_{a.project}.txt" if a.project else "OVERVIEW.txt")      # never the one of all projects instead
        if os.path.exists(p):
            sys.stdout.write(open(p, encoding="utf-8").read())
        return
    t0 = time.time()
    eff = compute(a.home, a.ledger)
    decisions = C.read_csv("decisions.csv", a.ledger)
    risky = outputs_at_risk(a.ledger, eff)
    write(a.ledger, "OVERVIEW.txt", "\n".join(overview(eff, risky, decisions)) + "\n")
    projects = {r["project"] for r in eff.values()}
    for p in projects | ({a.project} if a.project else set()):
        write(a.ledger, f"OVERVIEW_{p}.txt", "\n".join(overview(eff, risky, decisions, p)) + "\n")
    write(a.ledger, "FINDINGS.md", findings_md(eff, a.ledger))
    groups = {}
    for r in eff.values():
        if r["effective_status"] != r["status"] or [f for f in r["flags"] if not f.startswith("finding document")]:
            groups.setdefault(r["effective_status"], []).append(r)
    st = [f"# Stale list — {time.strftime('%Y-%m-%d %H:%M')}", f"{len(eff)} results in the register.", ""]
    for k in S.ORDER:
        if groups.get(k):
            st.append(f"## {WORDS[k]} ({len(groups[k])})")
            st += [f"- {r.get('origin_id') or r['result_id']} — {r['claim'][:90]} [{'; '.join(r['flags'][:2])}]" for r in groups[k]]
            st.append("")
    rp = result_phrased(decisions)
    if rp:
        st.append(f"## Criteria written from an expected result ({len(rp)})")
        st += [f"- {d['decision_id']} ({d.get('effect')}): {d.get('quote', '')[:120]}" for d in rp]
        st.append("")
    if risky:
        st.append(f"## Outputs citing results at risk ({len(risky)})")
        st += [f"- {o.get('title', '')[:80]} ({o.get('status', '')}): {', '.join(bad[:5])}" for o, bad in risky]
    write(a.ledger, "STALE.md", "\n".join(st) + "\n")
    write(a.ledger, "STALE_brief.txt", "\n".join(overview(eff, risky, decisions)) + "\n")
    counts = {}
    for r in eff.values():
        counts[r["effective_status"]] = counts.get(r["effective_status"], 0) + 1
    print(f"ok: {len(eff)} results; " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
          + f"; outputs at risk={len(risky)}; {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
