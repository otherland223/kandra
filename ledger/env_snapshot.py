#!/usr/bin/env python3
"""Writes which software was installed to ~/ledger/env/<date>_<time>.txt: Python packages of the system and of the folders
venv and .venv of each project, and the programs in "version_commands" of config.json, for example ["Rscript --version"].

@relation(R-REG-12, scope=file)
"""
import glob, os, shlex, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C

LIST = ("import sys, importlib.metadata as m; print(sys.version.split()[0]); "
        "print(*sorted({f\"{d.metadata['Name']}=={d.version}\" for d in m.distributions()}, key=str.lower), sep='\\n')")


def ask(cmd):
    try:
        cmd = shlex.split(cmd) if isinstance(cmd, str) else cmd
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (r.stdout.strip() or r.stderr.strip())[:200000]
    except (OSError, subprocess.SubprocessError, ValueError, IndexError, TypeError) as e:
        return f"not available: {type(e).__name__}"


def main():
    root = glob.escape(C.lab_root())
    pythons = [sys.executable] + sorted(p for pat in ("*/.venv*/bin/python", "*/venv/bin/python", "*/analysis/.venv*/bin/python") for p in glob.glob(os.path.join(root, pat)))
    out = os.path.join(C.LEDGER, "env", time.strftime("%Y-%m-%d_%H%M%S") + ".txt"); os.makedirs(os.path.dirname(out), exist_ok=True)
    more = C.config().get("version_commands") or []
    more = [more] if isinstance(more, str) else more
    parts = [f"== {p}\n{ask([p, '-c', LIST])}\n" for p in pythons] + [f"== {c}\n{ask(c)}\n" for c in more]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    print(out)


if __name__ == "__main__":
    main()
