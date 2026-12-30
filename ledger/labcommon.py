"""Shared settings for the lab ledger scripts (standard library only).

@relation(R-REG-7, R-REG-11, scope=file)
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
# installed: the scripts live in ~/ledger itself; in the source tree: fall back to ~/ledger
LEDGER = os.environ.get("LEDGER_DIR") or (_HERE if os.path.exists(os.path.join(_HERE, "config.json"))
                                         and os.path.basename(_HERE) == "ledger" and
                                         not os.path.exists(os.path.join(_HERE, "seed")) else os.path.expanduser("~/ledger"))
HOME = os.environ.get("LEDGER_HOME_ROOT") or os.path.dirname(LEDGER)

SKIP_TOP = {"ledger"}
SKIP_DIR_PREFIXES = (".venv", "venv", ".backup_", "__pycache__")
SKIP_DIRS = {"pylibs", "site-packages", "node_modules", ".git"}


def projects(home=HOME):
    """Real project folders in home: no symlinks, no dot folders, no tool folders."""
    out = []
    for e in sorted(os.scandir(home), key=lambda e: e.name):
        if e.name.startswith(".") or e.name in SKIP_TOP:
            continue
        if e.is_symlink() or not e.is_dir(follow_symlinks=False):
            continue
        out.append(e.name)
    return out


def walk(root):
    """os.walk without following links, pruning environments and backups."""
    for dirpath, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs
                   if d not in SKIP_DIRS and not d.startswith(SKIP_DIR_PREFIXES)
                   and not os.path.islink(os.path.join(dirpath, d))]
        yield dirpath, dirs, files


# ---------------------------------------------------------------- registers

import csv
import fcntl
import re
import time

import schema as S

RESULT_FIELDS = S.RESULTS
RESULT_STATUS = S.RESULT_STATUS
DECISION_EFFECTS = S.DECISION_EFFECTS


def path(name, ledger=None):
    return os.path.join(ledger or LEDGER, name)


REGISTERS = {"results.csv": S.RESULTS, "decisions.csv": S.DECISIONS, "experiments.csv": S.EXPERIMENTS, "outputs.csv": S.OUTPUTS, "CATALOGUE.csv": S.CATALOGUE}


def read_csv(name, ledger=None, check=True):
    """The rows. A damaged register stops the program: read as empty, a withdrawn result would count again."""
    p = path(name, ledger)
    if not os.path.exists(p):
        return []
    if check and name in REGISTERS:
        check_header(name, REGISTERS[name], ledger)
    with open(p, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


class CorruptRegister(SystemExit):
    pass


def check_header(name, fields, ledger=None):
    """Stop loudly if a register was re-saved by a spreadsheet (other separator, lost columns)."""
    h = header(name, ledger)
    if h is None:
        return
    if len(h) == 1 and (";" in h[0] or "\t" in h[0]):
        raise CorruptRegister(f"{name}: the header uses ';' or tabs — it was probably saved by Excel. Nothing was "
                              f"written. Do not restore from git (that loses entries made since); re-save it as "
                              f"'CSV UTF-8 (comma)' or ask for help.")
    missing = [f for f in fields if f not in h]
    if missing:
        raise CorruptRegister(f"{name}: columns missing {missing}; nothing was written. Do not restore from git "
                              f"(that loses entries made since); ask for help.")


def append_rows(name, fields, rows, ledger=None, make=None):
    """Append rows under an exclusive lock; writes the header when the file is new. If `make` is given it is
    called inside the lock with the current rows and returns the rows to write (for id allocation)."""
    check_header(name, fields, ledger)
    p = path(name, ledger)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a+", newline="", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            if make is not None:
                rows = make(read_csv(name, ledger))
            fh.seek(0, os.SEEK_END)
            if fh.tell() > 0:
                with open(p, "rb") as rb:
                    rb.seek(-1, os.SEEK_END)
                    if rb.read(1) not in (b"\n", b"\r"):
                        fh.write("\r\n")
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            if fh.tell() == 0:
                w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in fields})
            fh.flush()
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
    return rows


def header(name, ledger=None):
    p = path(name, ledger)
    if not os.path.exists(p):
        return None
    with open(p, newline="", encoding="utf-8-sig") as fh:
        return next(csv.reader(fh), None)


def latest(rows, key):
    """Last row wins per key (append-only registers)."""
    out = {}
    for r in rows:
        out[r.get(key, "")] = r
    return out


def next_id(rows, key, prefix, width=4):
    n = 0
    for r in rows:
        m = re.match(re.escape(prefix) + r"(\d+)$", r.get(key, ""))
        if m:
            n = max(n, int(m.group(1)))
    return f"{prefix}{n + 1:0{width}d}"


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def config():
    import json
    p = path("config.json")
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def lab_root():
    return config().get("lab_root") or HOME


def project_of(cwd, home=None):
    """First path component under home, or '' for home itself / the ledger (lab level)."""
    cwd = os.path.realpath(cwd or "")
    home = os.path.realpath(home or lab_root())
    if not cwd.startswith(home + os.sep):
        return ""
    first = os.path.relpath(cwd, home).split(os.sep)[0]
    return "" if first in ("ledger", ".claude", ".", "shared_data") else first
