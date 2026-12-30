#!/usr/bin/env python3
"""SessionStart (startup|resume|clear|compact): fix this session's project and print the start card for the AI (≤ 15 lines)
and a greeting that the scientist sees.

@relation(R-SES-1, R-SES-5, R-REG-11, scope=file)
"""
import glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C
import scope

RULES = [
    "KANDRA: rules for this session (details in ~/.claude/CLAUDE.md, block KANDRA):",
    "- Use the lab-* agents (lab-analyst, lab-critic, …) for data work.",
    "- No result to the scientist before lab-critic has reviewed it. No number without a named source.",
    "- The scientist's definitions: show the scientist's words, rule, n per group, values; wait for the scientist's yes.",
    "- If the scientist disputes a reviewed result: say what the register says and why; change only with new data or a new review.",
]


def main():
    d = _safe.payload()
    sid, cwd = d.get("session_id", ""), d.get("cwd") or os.getcwd()
    s = scope.record_session(sid, cwd) if sid else {"project": C.project_of(cwd)}
    envf = os.environ.get("CLAUDE_ENV_FILE")
    if envf and sid:
        with open(envf, "a", encoding="utf-8") as fh:
            fh.write(f"export LAB_SESSION_ID={sid}\n")
    proj = s.get("project", "")
    lines, clean, fam = list(RULES), bool(s.get("clean")), scope.family(proj)
    # safety lines first: the 15-line cut below must never reach them
    if clean:
        lines.append("CLEAN START is on: no earlier findings of any project (this one included) — data, the scientist's definitions and caveats only. "
                     "That earlier work EXISTS is not hidden: say so.")
    vis = scope.visible(proj, sid, cwd)
    lines.append(f"Scope: {'all projects visible' if vis else 'other projects’ findings hidden (scope.py on to show, after the scientist asks)'}."
                 " The scientist's lab-wide list for browsing: ~/ledger/FINDINGS.md (tell the scientist to open it, not the CSVs).")
    err = os.path.join(C.LEDGER, "hook_errors.log")
    if os.path.exists(err) and time.time() - os.path.getmtime(err) < 86400:
        lines.append("Note: a lab hook logged an error in the last day (~/ledger/hook_errors.log); guards may be off.")
    if proj:
        try:
            lines += work_lines(proj, fam, clean)
        except (Exception, SystemExit) as e:             # a broken plan or register must not cost the scientist the start card
            lines.append(f"Existing work could not be listed ({str(e)[:100]}): run plan_card.py status.")
        open_md = [pl for p in fam for pl in glob.glob(os.path.join(C.lab_root(), p, "analysis", "*", "plan.md"))
                   if "- [ ]" in open(pl, encoding="utf-8", errors="replace").read()]
        if open_md:
            lines.append(f"Unfinished work: {os.path.relpath(max(open_md, key=lambda x: os.path.basename(os.path.dirname(x))), C.lab_root())} — offer to resume it.")
    ov = os.path.join(C.LEDGER, f"OVERVIEW_{proj}.txt" if proj else "OVERVIEW.txt")
    body = [l for l in open(ov, encoding="utf-8").read().splitlines() if l.strip()] if os.path.exists(ov) and not clean else []
    if body:                                             # names claims: not in a clean start
        lines.append(f"Register ({proj or 'lab level'}):")
        lines += ["  " + l[:160] for l in body[:6]]
    elif not os.path.exists(ov) and len(fam) < 2:
        lines.append(f"Register ({proj}): no results registered yet.")
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines[:15])}}
    if d.get("source") != "compact" and C.config().get("greeting", True):
        try:
            out["systemMessage"] = greeting(proj, fam, clean, vis)
        except (Exception, SystemExit):                  # the card for the AI is more important
            _safe.log_error()
    print(json.dumps(out, ensure_ascii=False))


def greeting(proj, fam, clean, vis):
    """What the scientist sees: what exists, what the AI can see, and how to change it in normal words."""
    import evidence as E
    if not proj:
        return "kandra is on. For your research start Claude in a project folder, for example ~/plants_light."
    rows, problem = E.register()
    rows = [r for r in rows if r["project"] in fam]
    new = sum(E.review(r) == "not reviewed" for r in rows)
    bad = sum(r["effective_status"] in ("withdrawn", "provisional", "not_reproduced", "broken-link") for r in rows)
    have = f"{E.plural(len(rows), 'result')} so far" + (f", {new} not reviewed" if new else "") + (f", {bad} provisional or no longer valid" if bad else "") if rows else "No results yet"
    out = [f"kandra, project {proj}. {have}. The list: ~/ledger/FINDINGS.md"]
    if problem:
        out.append("Attention: a register file is damaged, so the statuses can be wrong. Ask for help before you go on.")
    if clean:
        out += ["The AI sees: data, your decisions and earlier methods. All earlier results are hidden (clean start).", 'To change it, say: "end the clean start".']
    elif vis:
        out += ["The AI sees: this project, the data, your decisions, and the findings of all other projects.", 'To change it, say: "hide the other projects" or "start fresh, without earlier results".']
    else:
        out += ["The AI sees: this project, the data and your decisions. Findings of other projects are hidden.", 'To change it, say: "show the other projects" (for 60 minutes) or "start fresh, without earlier results".']
    return "\n".join(out)


def work_lines(proj, fam, clean):
    import evidence as E
    import plan_card as P
    out = []
    if len(fam) > 1:
        out.append(f"This folder continues {', '.join(fam[1:])}: its work counts as this folder's own" + (" (results hidden in this clean start)." if clean else "."))
    ho = os.path.join(C.LEDGER, "handover", f"{proj}.md")
    if os.path.exists(ho):
        out.append(f"Handover (draft of {time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(ho)))}): {ho}. If the scientist says continue: skill research-question, 'Continue'.")
    plans = P.open_plans(fam)
    out += [b[:400] for _, b in plans[:2]]
    if len(plans) > 2:
        out.append(f"{len(plans) - 2} more open plan(s): plan_card.py status")
    rs = [r for r in E.register()[0] if r["project"] in fam]
    todo = sum(E.review(r) == "not reviewed" for r in rs)
    if rs or E.register()[1]:
        out.append(f"Exists already: {E.plural(len(rs), 'registered result')}, {todo} NOT reviewed. " + (E.register()[1] or "Before you say 'not run' or design anything: plan_card.py find \"<comparison>\"."))
    return out


_safe.run(main)
