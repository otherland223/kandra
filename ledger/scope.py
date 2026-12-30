#!/usr/bin/env python3
"""Cross-project visibility. Other projects' findings are hidden by default; the scientist's decisions,
definitions, dataset caveats and the data store are never hidden.

  scope.py on [--always]     show other projects' findings (this session, for 60 minutes; --always: this folder from now on)
  scope.py off [--always]
  scope.py clean [off]        clean start for this session: hide ALL earlier findings, reports, journals and working
                             results, including this project's own; only data, the scientist's definitions/decisions and dataset
                             caveats stay visible, and earlier METHODS (ledger_query.py --methods)
  scope.py status

The scientist can say it in normal words, or type the command after a '!' in Claude Code. Run 'on' only after the scientist asked for it. The session is identified by CLAUDE_CODE_SESSION_ID (set by Claude Code in Bash),
LAB_SESSION_ID, or else the most recent session started in this folder. 'on'/'off' ask the scientist's permission.


@relation(R-SEE-1, R-SEE-2, R-SEE-3, R-SEE-4, scope=file)
"""
import glob, json, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C

STATE = os.path.join(C.LEDGER, "state")
ON_MINUTES = 60          # a session-level 'on' switches itself off after this; the scientist asked for one look-up, not for good


def session_file(sid):
    return os.path.join(STATE, "sessions", f"{sid}.json")


def load(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def write_text(p, text):
    """Atomic, with a temp name of its own: two writers never share one."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, p)
    except BaseException:
        os.unlink(tmp)
        raise


def save(p, d):
    write_text(p, json.dumps(d))


def family(project):
    """The project and the projects it continues (config.json "linked_projects": {"NEW": ["OLD"]}); their work is its own."""
    links, out = C.config().get("linked_projects") or {}, [project] if project else []
    for p in out:                                        # grows while it runs: a continued project may continue another
        more = links.get(p) or []
        out += [x for x in ([more] if isinstance(more, str) else more) if x not in out]
    return out


def record_session(sid, cwd):
    """Called by the SessionStart hook: fix the project of this session (kept on resume/compact)."""
    p = session_file(sid)
    d = load(p)
    if not d:
        d = {"session_id": sid, "cwd": cwd, "project": C.project_of(cwd), "started": C.now(), "visible": False}
        save(p, d)
    return d


def session(sid, cwd=None):
    d = load(session_file(sid)) if sid else {}
    if d:
        return d
    return {"session_id": sid, "cwd": cwd or os.getcwd(), "project": C.project_of(cwd or os.getcwd()), "visible": False}


def clean(sid="", cwd=None):
    """True if this session runs a clean start (no earlier findings at all, own project included)."""
    return bool(session(sid, cwd).get("clean")) if sid else False


def visible(project, sid="", cwd=None):
    """True if other projects' findings are visible for this session/project."""
    if not project:
        return True                                      # lab level
    if project in C.config().get("synthesis_projects", []):
        return True
    if load(os.path.join(STATE, "scope", f"{project}.json")).get("visible"):
        return True
    if not sid:
        return False
    d = session(sid, cwd)
    return bool(d.get("visible")) and d.get("visible_until", 0) > time.time()   # no expiry recorded = off


def current_sid(cwd=None):
    """This session's id: Claude Code's env var (Bash tool), our own export, or the newest session in this folder."""
    for k in ("CLAUDE_CODE_SESSION_ID", "LAB_SESSION_ID", "CLAUDE_SESSION_ID"):
        if os.environ.get(k):
            return os.environ[k]
    return (latest_session_here(cwd or os.getcwd()) or {}).get("session_id", "")


def latest_session_here(cwd):
    proj = C.project_of(cwd)
    best = None
    for p in glob.glob(os.path.join(STATE, "sessions", "*.json")):
        d = load(p)
        if d.get("project") == proj and (best is None or d.get("started", "") > best.get("started", "")):
            best = d
    return best


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("on", "off", "status", "clean"):
        sys.exit(__doc__.split("@relation")[0].rstrip())
    cwd = os.getcwd()
    proj = C.project_of(cwd)
    sid = current_sid(cwd)
    proj = session(sid, cwd).get("project", proj) if sid else proj
    if args[0] == "status":
        if clean(sid, cwd):
            print(f"project {proj or '(lab level)'}: CLEAN START — no earlier findings visible (own project included); "
                  "data, the scientist's definitions/decisions and dataset caveats stay visible")
            return
        left = int((session(sid, cwd).get("visible_until", 0) - time.time()) // 60) if sid else 0
        print(f"project {proj or '(lab level)'}: other projects' findings "
              + (("visible" + (f" for {left} more minutes" if 0 < left <= ON_MINUTES else ""))
                 if visible(proj, sid, cwd) else "hidden (the scientist's decisions and dataset caveats stay visible)"))
        return
    if args[0] == "clean":
        d = load(session_file(sid)) if sid else None
        if not d:
            sys.exit("no session record found for this folder; start Claude here first")
        d["clean"] = not (len(args) > 1 and args[1] == "off")
        if d["clean"]:
            d["visible"] = False
        save(session_file(d["session_id"]), d)
        print(f"{proj}: clean start {'ON — earlier findings of every project, including this one, are hidden' if d['clean'] else 'off'}")
        return
    on = args[0] == "on"
    if "--always" in args:
        save(os.path.join(STATE, "scope", f"{proj}.json"), {"visible": on, "set": C.now()})
        print(f"{proj}: other projects' findings {'visible' if on else 'hidden'} from now on")
        return
    d = load(session_file(sid)) if sid else None
    if not d:
        sys.exit("no session record found for this folder; start Claude here first")
    d["visible"] = on
    d["visible_until"] = time.time() + ON_MINUTES * 60 if on else 0
    save(session_file(d["session_id"]), d)
    print(f"{proj}: other projects' findings " + (f"visible for the next {ON_MINUTES} minutes, then hidden again" if on else "hidden"))


if __name__ == "__main__":
    main()
