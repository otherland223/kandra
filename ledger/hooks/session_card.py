#!/usr/bin/env python3
# Requirements: R-SES-1, R-REG-11
"""SessionStart (startup|resume|clear|compact): fix this session's project and print the start card (≤ 15 lines)."""
import glob, os, sys, time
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
    print("\n".join(lines[:15]))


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
