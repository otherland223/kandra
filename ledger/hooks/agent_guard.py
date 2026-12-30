#!/usr/bin/env python3
"""PreToolUse (Agent|Task): never prime the critic with the expected answer.

- A lab-critic prompt that contains the expected result (main_hypothesis, "expected", or the text of one of the scientist's expectations in decisions.csv) is refused.
- A lab-analyst start is never refused: it gets a one-line reminder about the plan rows (additionalContext).
Any error: the call goes ahead and the error is logged.


@relation(R-REV-3, R-PLAN-6, scope=file)
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C
import scope

CUES = [r"main.?hypothesis", r"\bhypothes[ie]s\s*:", r"\bexpected\b(?!\s+(count|value|frequenc))",
        r"\b(he|she|they|the pi|pi|his|her|their|the scientist|scientist's|user)\s+(expects?|predicts?|prediction|expectation|thinks|hopes?|wants)", r"\bprediction\b",
        r"\bwe expect\b", r"(?<!never open )(?<!never read )(?<!not open )(?<!not read )(?<!not )(?<!never )vs_expectation"]


def plan_note(prompt, cwd):
    """One reminder for a lab-analyst start, or ''. Never refuses. Rows named in the prompt are noted as running."""
    import plan_card as P
    projects = [p for c in (C.project_of(cwd), scope.session(scope.current_sid(cwd), cwd).get("project", "")) for p in scope.family(c)]
    plans = P.plan_dirs(dict.fromkeys(projects))
    named = [d for d in plans if re.search(r"(?<![\w.-])" + re.escape(os.path.basename(d)) + r"(?![\w-])", prompt)]
    if not named:
        n = [b for _, b in P.open_plans(dict.fromkeys(projects))[:2]] if plans else []
        return "This analysis names no plan folder. If the scientist did not ask for it, it is side work: deliver the scientist's rows first. " + " | ".join(n) if n else ""
    try:
        p, out = P.Plan(named[0]), []
    except P.PlanError as e:
        return str(e)
    rows = [i for i in p.linked if P.E.named(i, prompt) or re.search(r"(?im)\brows?\b[^\n]*(?<![\w.-])" + re.escape(i) + r"(?![\w-])", prompt)]
    if rows:
        P.record(p.dir, "set", rows=rows, status="running", note="")
    else:
        out.append(f"no plan row named (rows: {', '.join(p.linked)}); start file names with the row id")
    for i in rows:
        if any(p.linked[i]):
            out.append(f"{i} already has files or results: {p.state(i)[1]}")
        if p.reply(i):
            out.append(f"{i}: {p.reply(i)} (ask the scientist; the other rows go on)")
    todo = [i for i in p.linked if i not in rows and p.state(i)[0] in ("computed", "reviewed", "negative")]
    if todo:
        out.append(f"computed but not shown to the scientist yet: {', '.join(todo)}. Review and report these before any follow-up")
    return "; ".join(out)


def main():
    d = _safe.payload()
    ti = d.get("tool_input") or {}
    kind = str(ti.get("subagent_type", "")).strip()
    if kind == "lab-analyst":
        note = plan_note(str(ti.get("prompt", "")), d.get("cwd") or os.getcwd())
        if note:                                        # context for Claude, no permission decision: the call goes on as usual
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "[lab] Plan reminder (nothing is blocked): " + note[:1500]}}))
        return
    if kind == "lab-critic":
        prompt = str(ti.get("prompt", ""))
        low = prompt.lower()
        for cue in CUES + ((C.config().get("cues") or {}).get("critic") or []):
            m = re.search(cue, low)
            if m:
                return _safe.deny("Do not tell the critic what result is expected (found: '" + m.group(0) + "'). "
                                  "Give it only the question, <task>_null_hypothesis.json, <task>_null_result.json, the method and the result files.")
        import ledger_check as K
        ds = C.read_csv("decisions.csv", check=False)
        rep = K.replaced_ids(ds)
        for r in ds:
            q = (r.get("quote") or "").strip().strip('"').lower()
            if r.get("decision_id") not in rep and r.get("effect") == "expectation" and len(q) > 15 and q in low:
                return _safe.deny("The critic prompt contains the scientist's stated expectation; remove it and keep only the "
                                  "pre-set criterion (<task>_null_hypothesis.json).")


_safe.run(main)
