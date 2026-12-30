#!/usr/bin/env python3
"""UserPromptSubmit: log the scientist's message verbatim; add short reminders when it states a decision or disputes a result.

@relation(R-SES-2, scope=file)
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C

DECISION = (r"\b(exclude|not valid|invalid|unreliable|can.?t rely|withdraw|forget (the|about)|"
            r"ignore (the |all )?([\w-]+ ){0,3}(samples?|replicates?|conditions?|data)|doesn.?t count|do not use|don.?t use|definition is)")
PUSHBACK = r"(i thought|are you sure|(validated|reviewed)\s*\?|but (the|my) (abstract|poster|paper))"
EXPECT = r"\b(should|must|ought to|will)\s+(get|give|yield|show|find|return|leave)\b.{0,60}\b(only|exactly|just)\b|\bi expect\b"
YES = r"^\s*(yes|ok|okay|perfect|go ahead)\b"
WHERE = (r"(where (are|were) we|what.?s (running|the status)|status\s*\?|^\s*(please )?continue\b|"
         r"(did|have) you (run|do|done|finish)|not (run|started|done))")


def says(kind, pattern, text):
    """The English words above, and the words for other languages in config.json: {"cues": {"decision": ["regex", ...]}}."""
    more = (C.config().get("cues") or {}).get(kind) or []
    return any(re.search(p, text, re.I) for p in [pattern, *more])


NOT_HUMAN = r"^\s*(<(agent-message|task-notification|system-reminder|local-command|command-)|Another Claude session sent a message)"


def register_line(text, cwd):
    import scope, ledger_check as K
    ids = set(re.findall(r"\bR-\d{4}\b", text))
    fids = set(re.findall(r"\bF-\d{3}\b", text))
    if not ids and not fids:
        return []
    sid = scope.current_sid(cwd)
    proj = scope.session(sid, cwd).get("project", C.project_of(cwd)) if sid else C.project_of(cwd)
    out, fam = [], scope.family(proj)
    for r in K.compute(C.HOME, C.LEDGER).values():
        o = r.get("origin_id", "")
        if r["result_id"] in ids or (o.split(":")[0] in fam and o.split(":")[-1] in fids):
            out.append(f"[lab] register: {o or r['result_id']} — {C.S.WORDS[r['effective_status']]}"
                       + (f"; critical check open: {r['critical_open']}" if r.get("critical_open") else "")
                       + (f"; {r['flags'][0]}" if r["flags"] else ""))
    return out[:4]


def main():
    d = _safe.payload()
    text = d.get("prompt") or ""
    if re.match(NOT_HUMAN, text):
        return                                   # agent hand-backs and notifications are not the scientist's messages
    C.append_rows("pi_prompts.csv", C.S.PROMPTS, [{"ts": C.now(), "session": d.get("session_id", ""),
                                                   "cwd": d.get("cwd", ""), "prompt": text}])
    out = []
    low = text.lower()
    if says("decision", DECISION, low):
        out.append("[lab] If this message states a decision, exclusion or definition, register it verbatim now "
                   "(python3 ~/ledger/ledger_add.py decision --quote \"…\" --effect … --applies-to <R-ids or Project:F-ids>; "
                   "if unsure which, ask the scientist with the default 'all results that use these samples') and name the id in your close.")
    if says("expect", EXPECT, low):
        out.append("[lab] This names the result the scientist expects. Register it as --effect expectation; it is NOT the filter or "
                   "criterion. Ask for or propose the criterion itself (thresholds/tests that do not name which items should "
                   "pass), apply it, and report whatever comes out (rule 5).")
    if len(text) <= 40 and says("yes", YES, low):
        out.append("[lab] If the scientist just approved a definition you showed, register it: ledger_add.py decision --effect "
                   "definition --quote \"<rule as shown> || the scientist's reply: <the scientist's words>\"; use that D-id as --definition-id. If the scientist answered a plan card: "
                   "plan_card.py approve <work folder> --rows <only the rows the scientist agreed to>.")
    if says("where", WHERE, low):
        out.append("[lab] First: python3 ~/ledger/plan_card.py status (every row the scientist asked for, what exists). Never say 'not run' before "
                   "plan_card.py find \"<comparison>\".")
    out += register_line(text, d.get("cwd", ""))
    if says("pushback", PUSHBACK, low):
        out.append("[lab] The scientist may be questioning a result. First state what the register says and why "
                   "(python3 ~/ledger/ledger_query.py --text …). Change a reviewed conclusion only with new data or a new "
                   "lab-critic review, and report that verdict. An abstract or poster is not evidence.")
    if out:
        print("\n".join(out))


_safe.run(main)
