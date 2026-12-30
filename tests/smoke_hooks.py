#!/usr/bin/env python3
"""Feed synthetic events to every lab hook; all must exit 0 within their time limit, and the guards must decide correctly.
  smoke_hooks.py LEDGER_DIR LAB_ROOT       (prints one line per case, exit 1 on any failure)
Uses a throw-away session id; removes its session record afterwards."""
import json, os, shutil, subprocess, sys, tempfile, time

REAL, ROOT = sys.argv[1], sys.argv[2]
# run against a throw-away copy of the ledger so the scientist's registers get no smoke-test rows
LG = os.path.join(tempfile.mkdtemp(dir=os.path.join(REAL, "state")), "ledger")
shutil.copytree(REAL, LG, ignore=shutil.ignore_patterns("docs", "state", ".git", "*.log"))
H = os.path.join(LG, "hooks")
env = dict(os.environ, LEDGER_DIR=LG)
cfg = json.load(open(os.path.join(LG, "config.json"), encoding="utf-8"))
synthesis = cfg.get("synthesis_projects", [])                # the scientist's own config values, not ours
json.dump(dict(cfg, linked_projects={}), open(os.path.join(LG, "config.json"), "w", encoding="utf-8"))      # in the copy only
projects = sorted(p for p in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, p, "findings"))
                  and p not in synthesis)
own, other = (projects + ["P1", "P2"])[:2]
sid = f"smoke-{int(time.time())}"
fails = []


def hook(script, payload):
    t = time.time()
    p = subprocess.run([sys.executable, os.path.join(H, script)], input=json.dumps(payload), capture_output=True,
                       text=True, env=env, timeout=20)
    return p.returncode, p.stdout, time.time() - t


ran = []


def case(name, script, payload, expect_deny=None, expect_text=None):
    ran.append(name)
    rc, out, dt = hook(script, payload)
    ok = rc == 0 and dt < (8 if script == "session_card.py" else 4)          # the hooks' own limits are 15 and 5 s
    if expect_deny is not None:
        ok = ok and (('"deny"' in out) == expect_deny)
    if expect_text:
        ok = ok and expect_text in out
    print(f"{'ok  ' if ok else 'FAIL'} {name} (exit {rc}, {dt*1000:.0f} ms)")
    if not ok:
        fails.append(name)


cwd = os.path.join(ROOT, own)
base = {"session_id": sid, "cwd": cwd}
# @relation(R-SES-1, scope=line)
case("session card", "session_card.py", dict(base, hook_event_name="SessionStart", source="startup"), expect_text="KANDRA")
# @relation(R-SES-2, scope=line)
case("prompt log + decision cue", "pi_prompt.py", dict(base, hook_event_name="UserPromptSubmit", prompt="smoke test: exclude the batch 3 samples"), expect_text="register it verbatim")
# @relation(R-SEE-1, scope=line)
case("own findings readable", "scope_guard.py", dict(base, tool_name="Read", tool_input={"file_path": f"{cwd}/findings/x.md"}), expect_deny=False)
# @relation(R-SEE-1, scope=line)
case("other project's findings hidden", "scope_guard.py", dict(base, tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/findings/x.md"}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("other project's data readable", "scope_guard.py", dict(base, tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/data/x.csv"}), expect_deny=False)
# @relation(R-SEE-1, scope=line)
case("shared_data readable", "scope_guard.py", dict(base, tool_name="Glob", tool_input={"path": f"{ROOT}/shared_data", "pattern": "*"}), expect_deny=False)
# @relation(R-SEE-1, scope=line)
case("grep over the whole home denied", "scope_guard.py", dict(base, tool_name="Grep", tool_input={"pattern": "x", "path": ROOT}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("bash cat of other findings denied", "scope_guard.py", dict(base, tool_name="Bash", tool_input={"command": f"cat ~/{other}/findings/F-001*/F-001_manifest.json"}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("bash ledger script allowed", "scope_guard.py", dict(base, tool_name="Bash", tool_input={"command": "python3 ~/ledger/ledger_query.py --decisions --text batch"}), expect_deny=False)
# @relation(R-SEE-1, scope=line)
case("cd keeps the start project", "scope_guard.py", dict(base, cwd=os.path.join(ROOT, other), tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/reports/JOURNAL.md"}), expect_deny=True)
if synthesis:
    case("synthesis folder sees all", "scope_guard.py", dict(session_id=sid + "s", cwd=os.path.join(ROOT, synthesis[0]), tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/findings/x.md"}), expect_deny=False)
# @relation(R-REV-3, scope=line)
case("primed critic refused", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "main_hypothesis: group A wins on test 2"}), expect_deny=True)
# @relation(R-REV-3, scope=line)
case("clean critic allowed", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "Review analysis/20250304_x/ with rq1_null_hypothesis.json; never open vs_expectation.md"}), expect_deny=False)
for name, cmd in [("find ~ -name", "find ~ -name '*manifest*'"), ("find $HOME", "find $HOME -path '*findings*'"),
                  ("glob across projects", "cat ~/*/findings/*/F-001.md"), ("grep -r other root", f"grep -rl batch ~/{other}"),
                  ("ledger script + cat", f"python3 ~/ledger/ledger_query.py --text x; cat ~/{other}/findings/x")]:
    case(f"bash denied: {name}", "scope_guard.py", dict(base, tool_name="Bash", tool_input={"command": cmd}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("grep on other project root denied", "scope_guard.py", dict(base, tool_name="Grep", tool_input={"pattern": "x", "path": f"{ROOT}/{other}"}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("other project's data/clean readable", "scope_guard.py", dict(base, tool_name="Grep", tool_input={"pattern": "x", "path": f"{ROOT}/{other}/data/clean"}), expect_deny=False)
# @relation(R-SEE-1, scope=line)
case("other project's ledger docs hidden", "scope_guard.py", dict(base, tool_name="Read", tool_input={"file_path": f"{ROOT}/ledger/docs/{other}/F-001.md"}), expect_deny=True)
for txt in ["Hypothesis: group A wins", "Expected: group A wins on test 2.", "The expected direction is up", "The scientist's prediction is X",
            "main hypothesis: X", "We expect X"]:
    case(f"critic priming denied: {txt[:20]}", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": txt}), expect_deny=True)
# @relation(R-REV-3, scope=line)
case("critic told to open vs_expectation denied", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "Read analysis/x/vs_expectation.md too"}), expect_deny=True)
# @relation(R-REV-3, scope=line)
case("critic 'expected call' priming denied", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "expected call: group A wins at every site"}), expect_deny=True)
# @relation(R-REV-3, scope=line)
case("critic neutral 'should give' allowed", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "Check the script should give a table"}), expect_deny=False)
for txt, cue in [("Batch 3 doesn't count", "register it verbatim"), ("was that not validated?", "questioning"), ("I thought that one held", "questioning"),
                 ("ignore the batch 3 samples", "register it verbatim")]:
    case(f"cue: {txt[:24]}", "pi_prompt.py", dict(base, hook_event_name="UserPromptSubmit", prompt=txt), expect_text=cue)
rc, out, _ = hook("pi_prompt.py", dict(base, hook_event_name="UserPromptSubmit", prompt="remove the legend of the figure"))
print(("ok   " if "register it" not in out else "FAIL ") + "no decision cue on 'remove the legend'"); fails += [] if "register it" not in out else ["legend noise"]
# clean start: own project's findings hidden too, data and decisions still allowed
csid = sid + "c"
os.makedirs(os.path.join(LG, "state", "sessions"), exist_ok=True)
json.dump({"session_id": csid, "cwd": cwd, "project": own, "clean": True}, open(os.path.join(LG, "state", "sessions", f"{csid}.json"), "w"))
cb = {"session_id": csid, "cwd": cwd}
# @relation(R-SEE-3, scope=line)
case("clean: own findings hidden", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{cwd}/findings/x.md"}), expect_deny=True)
# @relation(R-SEE-3, scope=line)
case("clean: own journal hidden", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{cwd}/reports/JOURNAL.md"}), expect_deny=True)
# @relation(R-SEE-1, scope=line)
case("nested archive findings hidden", "scope_guard.py", dict(base, tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/old/findings/F-001/x.md"}), expect_deny=True)
# @relation(R-SEE-3, scope=line)
case("clean: own data readable", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{cwd}/data/clean/x.csv"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: lab store readable", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{ROOT}/shared_data/x.rds"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: result listing denied", "scope_guard.py", dict(cb, tool_name="Bash", tool_input={"command": "python3 ~/ledger/ledger_query.py --text winners"}), expect_deny=True)
# @relation(R-SEE-3, scope=line)
case("clean: decisions allowed", "scope_guard.py", dict(cb, tool_name="Bash", tool_input={"command": "python3 ~/ledger/ledger_query.py --decisions --text winners"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: method listing allowed", "scope_guard.py", dict(cb, tool_name="Bash", tool_input={"command": "python3 ~/ledger/ledger_query.py --methods --text forest"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: own method script readable", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{cwd}/findings/F-001/scripts/x.py"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: other project's script hidden", "scope_guard.py", dict(cb, tool_name="Read", tool_input={"file_path": f"{ROOT}/{other}/findings/F-001/scripts/x.py"}), expect_deny=True)
for name, txt, deny in [("no plan named", "Run the test", False), ("plan without plan.json", "PLAN: analysis/none\nROWS: A1", False)]:
    case(f"analyst never refused: {name}", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-analyst", "prompt": txt}), expect_deny=deny)
# @relation(R-PLAN-6, scope=line)
case("data engineer needs no plan", "agent_guard.py", dict(base, tool_name="Agent", tool_input={"subagent_type": "lab-data_engineer", "prompt": "inventory"}), expect_deny=False)
# @relation(R-SEE-3, scope=line)
case("clean: existence look-up allowed", "scope_guard.py", dict(cb, tool_name="Bash", tool_input={"command": "python3 ~/ledger/plan_card.py find \"group A vs group B\""}), expect_deny=False)
# @relation(R-DATA-7, scope=line)
case("raw data: rm refused", "store_guard.py", dict(base, tool_name="Bash", tool_input={"command": f"rm {ROOT}/shared_data/raw/x.csv"}), expect_deny=True)
# @relation(R-DATA-7, scope=line)
case("raw data: edit refused", "store_guard.py", dict(base, tool_name="Edit", tool_input={"file_path": f"{ROOT}/shared_data/provider/x.csv"}), expect_deny=True)
# @relation(R-DATA-7, scope=line)
case("raw data: reading allowed", "store_guard.py", dict(base, tool_name="Bash", tool_input={"command": f"cat {ROOT}/shared_data/raw/x.csv"}), expect_deny=False)
# @relation(R-SES-2, scope=line)
case("cue: where are we", "pi_prompt.py", dict(base, hook_event_name="UserPromptSubmit", prompt="where are we?"), expect_text="plan_card.py status")
# @relation(R-SES-3, scope=line)
case("file write logged", "captured.py", dict(base, tool_name="Write", tool_input={"file_path": f"{cwd}/analysis/smoke.txt"}))
# @relation(R-SES-4, scope=line)
case("broken payload fails open", "scope_guard.py", {"tool_name": "Read", "tool_input": None, "cwd": 5}, expect_deny=False)
shutil.rmtree(os.path.dirname(LG), ignore_errors=True)
TOTAL = len(ran)
print(f"hook smoke test: {TOTAL - len(fails)}/{TOTAL} ok" + (f"; FAILED: {', '.join(fails)}" if fails else ""))
sys.exit(1 if fails else 0)
