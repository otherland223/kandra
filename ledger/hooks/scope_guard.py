#!/usr/bin/env python3
"""PreToolUse (Read|Grep|Glob|Bash): hide other projects' findings by default.

Allowed always: this session's project, lab level (shared_data, lab, ledger scripts), synthesis projects,
the scientist's decisions / experiments / outputs registers, other projects' data/. Denied by default: other projects'
findings/, reports/, analysis/, PI_context*, JOURNAL*,
*_findings.md, and the ledger's results.csv / FINDINGS.md / STALE*. Bash is matched as text (best effort).
Any error: the call goes ahead and the error is logged (fail open).


@relation(R-SEE-1, R-SEE-3, R-SEE-4, scope=file)
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C
import scope

PICTX = ("The scientist's decisions from that file are already in the register: "
         "python3 ~/ledger/ledger_query.py --decisions --text {q}. ")
REASON = ("Hidden by default: findings and reports of another project ({q}). The scientist's decisions, definitions and "
          "dataset caveats stay visible (python3 ~/ledger/ledger_query.py --decisions / --experiments). "
          "If the scientist wants other projects' findings, ask the scientist, then run: python3 ~/ledger/scope.py on")


REGISTER = "the lab-wide findings register"
WHOLE = ("This file stays closed because it has the results of all projects, those of this project included. For the results of this project: "
         "python3 ~/ledger/ledger_query.py --text WORDS, and one result in full: --id R-0001")


SOURCE = (".py", ".r", ".sh", ".smk", ".nf")     # methods, not results: readable for the own project in a clean start


def hidden_path(p, project, root, cfg, search=False, clean=False):
    """Return the other project's name if path p is hidden for this project, else ''. A project it continues counts as its own.
    search=True: p is the root of a recursive search, so a parent of a hidden folder is hidden too."""
    p, own = os.path.normpath(p), scope.family(project)
    led = os.path.join(root, "ledger")
    if p == led and search:
        return REGISTER
    if p.startswith(led + os.sep):
        rel = os.path.relpath(p, led).split(os.sep)
        name = os.path.basename(p)
        if name in cfg["hidden_ledger_files"]:
            return REGISTER
        if rel[0] == "docs" and (len(rel) == 1 and search or len(rel) > 1 and (rel[1] not in own or clean)):
            return rel[1] if len(rel) > 1 else REGISTER
        if rel[0] == "handover" and len(rel) > 1 and os.path.splitext(name)[0] not in own:
            return os.path.splitext(name)[0]
        if name.startswith("OVERVIEW_") and (clean or name[9:-4] not in own):
            return name[9:-4]
        return ""
    if search and (p == root or root.startswith(p + os.sep)):
        return "all projects"
    if not p.startswith(root + os.sep):
        return ""
    parts = os.path.relpath(p, root).split(os.sep)
    q = parts[0]
    if (q in own and not clean) or q in cfg["lab_level"] or q.startswith("."):
        return ""
    if q in own and clean and not search and p.lower().endswith(SOURCE):
        return ""
    rest = "/".join(parts[1:])
    dirs = cfg["hidden_dirs"] + ([] if q in own else ["analysis"])      # its own work folders stay open in a clean start
    if any(rest == d or rest.startswith(d + "/") or ("/" + d + "/") in ("/" + rest + "/") for d in dirs):
        return q                                   # also nested, e.g. old/findings/
    if search and (rest == "" or any(d.startswith(rest + "/") for d in dirs)):
        return q
    if len(parts) > 1 and any(k in parts[-1] for k in cfg["hidden_name_patterns"]):
        return q + " (PI_context)" if "PI_context" in parts[-1] else q
    return ""


CLEAN = ("Clean start is on for this session: earlier findings, reports, journals and working results are hidden, "
         "including this project's own. Use raw data, the scientist's definitions (ledger_query.py --decisions) and dataset caveats "
         "(--experiments). That earlier work exists is not hidden: plan_card.py find / ledger_query.py --methods (scripts stay readable). To end the clean start, ask the scientist, then: python3 ~/ledger/scope.py clean off")


def reason(q):
    if q.endswith(" (PI_context)"):
        q = q[:-13]
        return PICTX.format(q=q) + REASON.format(q=q)
    return WHOLE if q == REGISTER and not REASON.startswith(CLEAN) else REASON.format(q=q)


def main():
    global REASON
    d = _safe.payload()
    sid, cwd = d.get("session_id", ""), d.get("cwd") or os.getcwd()
    s = scope.session(sid, cwd)
    project = s.get("project", "")
    clean = bool(s.get("clean"))
    if not clean and scope.visible(project, sid, cwd):
        return
    cfg = C.config()
    cfg.setdefault("hidden_dirs", ["findings", "reports", "analysis/working"])
    cfg.setdefault("hidden_name_patterns", ["PI_context", "JOURNAL", "_findings.md"])
    cfg.setdefault("hidden_ledger_files", ["results.csv", "FINDINGS.md", "STALE.md", "STALE_brief.txt"])
    cfg.setdefault("lab_level", ["shared_data", "ledger", ".claude"])
    root = os.path.realpath(C.lab_root())
    if clean:
        REASON = CLEAN + " ({q})"
    tool, ti = d.get("tool_name", ""), d.get("tool_input") or {}

    def absolute(p, here=cwd):
        p = os.path.expanduser(str(p))
        return os.path.realpath(p if os.path.isabs(p) else os.path.join(here, p))

    if tool in ("Read", "Grep", "Glob"):
        start = absolute(ti.get("file_path") or ti.get("path") or cwd)
        search = tool in ("Grep", "Glob")
        q = hidden_path(start, project, root, cfg, search=search, clean=clean)
        if not q and tool == "Glob" and ti.get("pattern"):
            pat = os.path.join(start, ti["pattern"])
            if re.search(r"[*?\[]", os.path.relpath(pat, root).split(os.sep)[0]) and pat.startswith(root):
                q = "all projects"
            else:
                q = hidden_path(absolute(pat.split("*")[0].rstrip("/") or start), project, root, cfg, search=True, clean=clean)
        if q:
            return _safe.deny((f"This search would cover other projects. Search inside {project} or "
                               f"{root}/shared_data instead. " if q == "all projects" else "") + reason(q))
        return
    if tool == "Bash":
        cmd = str(ti.get("command", ""))
        if re.match(r"^\s*python3\s+\S*/ledger/(ledger_(add|query|check)|finding_docs|scope|plan_card|data_store)\.py\b[^;&|`$<>]*$", cmd):
            if clean and re.search(r"ledger_query\.py(?![^;&|]*--(decisions|experiments|methods))", cmd):
                return _safe.deny(CLEAN)
            return
        homes = r"(~|\$HOME|\$\{HOME\}|" + re.escape(root) + r")"
        recursive = re.search(r"\b(grep|rg|find|tree|du)\b|\bls\s+-\w*R", cmd)
        if recursive and re.search(r"\s" + homes + r"/?(?=\s|$|[;|&)])", cmd):
            return _safe.deny("This command searches the whole home folder, which includes other projects. "
                              f"Search inside {project} or {root}/shared_data. " + REASON.format(q="all projects"))
        if re.search(homes + r"/[^/\s]*[*?\[]", cmd):
            return _safe.deny("Wildcards across project folders reach other projects. " + REASON.format(q="all projects"))
        text = re.sub(r"(~|\$HOME|\$\{HOME\})/", root + "/", cmd)
        for tok in re.findall(r"[\w./~$@+-]*(?:/[\w.@+-]+)+/?|\.\./[\w.@+-]+", re.sub(r"\b(cd|pushd)\s+[^\s;&|)]+", " ", text)):
            q = hidden_path(absolute(tok), project, root, cfg, search=bool(recursive), clean=clean)
            if q:
                return _safe.deny(reason(q) + " (Bash commands are checked as text; this is best effort.)")
        here = os.path.realpath(cwd)
        for part in re.split(r"&&|\|\||[;|\n()]", text):              # the same words after a cd
            words = [w.strip("'\"") for w in part.split()]
            if words[:1] in (["cd"], ["pushd"]) and len(words) > 1:
                here = absolute(words[1], here)
                q = hidden_path(here, project, root, cfg, clean=clean)
                if q:
                    return _safe.deny(reason(q) + " (Bash commands are checked as text; this is best effort.)")
                continue
            if here == os.path.realpath(cwd) or not words:
                continue
            deep = bool(re.search(r"\b(find|rg|tree|du)\b|\s-\w*[rR]", part))
            at = [w for w in words[1:] if not w.startswith("-") and ("/" in w or os.path.exists(os.path.join(here, w)))] or (["."] if deep else [])
            q = next((q for w in at for q in [hidden_path(absolute(w.split("*")[0] or ".", here), project, root, cfg, search=deep or "*" in w, clean=clean)] if q), "")
            if q:
                return _safe.deny(reason(q) + " (Bash commands are checked as text; this is best effort.)")


_safe.run(main)
