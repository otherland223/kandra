#!/usr/bin/env python3
"""Add or remove the lab system's hooks and permission rules in ~/.claude/settings.json.

  settings_merge.py add [--dry-run]     append our hook entries and allow rules; every other key is kept
  settings_merge.py remove [--dry-run]  remove exactly our entries (command path under ~/ledger/hooks/, our rules)

Before any write: a timestamped backup (never overwritten). Aborts without writing if the file is not valid
JSON or if disableAllHooks is true. Writes are atomic. Idempotent.


@relation(R-SET-2, R-SET-3, R-SET-4, scope=file)
"""
import json, os, shlex, shutil, sys, time

SETTINGS = os.path.realpath(os.path.join(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")), "settings.json"))      # may be a link
LEDGER = os.environ.get("LEDGER_DIR", os.path.expanduser("~/ledger"))
H = os.path.join(LEDGER, "hooks")


def cmd(script, timeout=10):
    # without the file, for example when ~/ledger was deleted, the hook does nothing. An error would block Claude Code
    p = shlex.quote(f"{H}/{script}")
    return {"type": "command", "command": f"[ ! -f {p} ] || python3 {p} || true", "timeout": timeout}


OURS = {
    "SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [cmd("session_card.py", 15)]}],
    "UserPromptSubmit": [{"hooks": [cmd("pi_prompt.py", 5)]}],
    "PostToolUse": [{"matcher": "Write|Edit|NotebookEdit|Bash", "hooks": [cmd("captured.py", 5)]}],
    "PreToolUse": [{"matcher": "Agent|Task", "hooks": [cmd("agent_guard.py", 5)]},
                   {"matcher": "Read|Grep|Glob|Bash", "hooks": [cmd("scope_guard.py", 5)]},
                   {"matcher": "Write|Edit|NotebookEdit|Bash", "hooks": [cmd("store_guard.py", 5)]}],
}
SCRIPTS = ["ledger_add.py", "ledger_query.py", "ledger_check.py", "finding_docs.py", "plan_card.py"]
# scope.py on/off is deliberately NOT allowed: the scientist's approval of the permission prompt is the consent
HOME_DIR = os.path.dirname(LEDGER.rstrip("/"))
ALLOW = ([f"Bash(python3 {p}/{s}:*)" for s in SCRIPTS for p in ("~/ledger", LEDGER)]
         + [f"Bash(python3 {p}/scope.py status)" for p in ("~/ledger", LEDGER)]
         + [f"Bash(python3 {p}/data_store.py {c}:*)" for c in ("find", "check", "status") for p in ("~/ledger", LEDGER)]
         # the lab data store is readable from every project folder without a prompt (read only)
         + [f"Read(/{HOME_DIR}/shared_data/**)", "Read(~/shared_data/**)",
            f"Bash(ls {HOME_DIR}/shared_data:*)", "Bash(ls ~/shared_data:*)"])


def ours(entry):
    return any(H in str(h.get("command", "")) for h in entry.get("hooks", []))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("add", "remove"):
        sys.exit(__doc__.split("@relation")[0].rstrip())
    mode, dry = sys.argv[1], "--dry-run" in sys.argv
    raw = open(SETTINGS, encoding="utf-8").read() if os.path.exists(SETTINGS) else "{}"
    try:
        d = json.loads(raw or "{}")
    except json.JSONDecodeError as e:
        sys.exit(f"ABORT: {SETTINGS} is not valid JSON ({e}); nothing was changed.")
    if not isinstance(d, dict):
        sys.exit(f"ABORT: {SETTINGS} is not a JSON object; nothing was changed.")
    if mode == "add" and d.get("disableAllHooks"):
        sys.exit("ABORT: disableAllHooks is true in settings.json; the lab hooks would not run. Nothing was changed.")
    hooks = d.setdefault("hooks", {})
    perms = d.setdefault("permissions", {})
    allow = perms.setdefault("allow", [])
    for ev in OURS:
        hooks[ev] = [e for e in hooks.get(ev, []) if not ours(e)]
    allow[:] = [r for r in allow if r not in ALLOW]
    if mode == "add":
        for ev, entries in OURS.items():
            hooks[ev] = hooks.get(ev, []) + entries
        allow += ALLOW
    for ev in list(hooks):
        if not hooks[ev]:
            del hooks[ev]
    if not hooks:
        d.pop("hooks")
    if not allow:
        perms.pop("allow")
    if not perms:
        d.pop("permissions")
    new = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    if mode == "remove":
        # if the result equals a backup we made, restore that file's exact bytes (the scientist's original formatting)
        bdir = os.path.join(LEDGER, "backup")
        for b in sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []:
            if b.startswith("settings.json."):
                try:
                    braw = open(os.path.join(bdir, b), encoding="utf-8").read()
                    if json.loads(braw) == d:
                        new = braw
                        break
                except Exception:
                    pass
    if dry:
        print(f"[dry-run] would write {SETTINGS}:\n{new}")
        return
    if new == raw:
        print("settings.json already up to date")
        return
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    if os.path.exists(SETTINGS):
        name = f"settings.json.{time.strftime('%Y%m%d-%H%M%S')}"
        bak = os.path.join(LEDGER, "backup", name) if os.path.isdir(LEDGER) else SETTINGS + ".before-kandra-was-removed"
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        if not os.path.exists(bak):
            shutil.copy2(SETTINGS, bak)
            print(f"backup: {bak}")
    tmp = SETTINGS + ".lab-tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(new)
    json.load(open(tmp, encoding="utf-8"))
    os.replace(tmp, SETTINGS)
    print(f"settings.json: lab hooks {'added' if mode == 'add' else 'removed'}")


if __name__ == "__main__":
    main()
