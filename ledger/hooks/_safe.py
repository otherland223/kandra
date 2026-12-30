"""Shared guard: hooks never block or confuse a session. Exit 0 always; errors go to hook_errors.log.

@relation(R-SES-4, scope=file)
"""
import json, os, sys, time, traceback
LEDGER = os.environ.get("LEDGER_DIR", os.path.expanduser("~/ledger"))
sys.path.insert(0, LEDGER)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def log_error():
    try:
        with open(os.path.join(LEDGER, "hook_errors.log"), "a", encoding="utf-8") as fh:
            fh.write(time.strftime("%F %T ") + os.path.basename(sys.argv[0]) + "\n" + traceback.format_exc() + "\n")
    except Exception:
        pass


def payload():
    raw = sys.stdin.read()
    return json.loads(raw) if raw.strip() else {}


def deny(reason, event="PreToolUse"):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def run(fn):
    try:
        fn()
    except BaseException:
        log_error()          # fail open: the tool call goes ahead, never exit non-zero
    sys.exit(0)
