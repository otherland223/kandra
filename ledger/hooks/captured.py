#!/usr/bin/env python3
"""PostToolUse (Write|Edit|NotebookEdit): log every written file with its project.

@relation(R-SES-3, scope=file)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C


def main():
    d = _safe.payload()
    ti = d.get("tool_input") or {}
    cwd = d.get("cwd", "")
    paths = [ti.get("file_path") or ti.get("notebook_path") or ""]
    if d.get("tool_name") == "Bash":
        # best effort: files named in the command that exist and were written in the last 10 minutes
        import re, time
        cmd = str(ti.get("command", ""))
        paths = re.findall(r"[\w./~-]+\.(?:png|svg|pdf|csv|tsv|json|md|txt|py|R|xlsx|parquet|html)\b", cmd)
        paths = [os.path.expanduser(x) for x in paths]
        paths = [x for x in paths if os.path.exists(x if os.path.isabs(x) else os.path.join(cwd, x)) and
                 time.time() - os.path.getmtime(x if os.path.isabs(x) else os.path.join(cwd, x)) < 600]
    rows = []
    for p in dict.fromkeys(x for x in paths if x):
        p = p if os.path.isabs(p) else os.path.join(cwd, p)
        if ("/ledger/" in p and p.endswith(".csv")) or not C.project_of(p):
            continue                                  # register writes and files outside the scientist's projects are not logged
        rows.append({"ts": C.now(), "session": d.get("session_id", ""), "cwd": cwd, "project": C.project_of(p),
                     "tool": d.get("tool_name", ""), "path": p})
    if rows:
        C.append_rows("captured.csv", C.S.CAPTURED, rows)


_safe.run(main)
