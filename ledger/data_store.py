#!/usr/bin/env python3
"""The lab's data files: where they are, where they came from, and whether they are still the same.

Four tiers. The tier says how bad it is to lose a file:
  1 raw        made in this lab, exists nowhere else      ~/shared_data/raw/
  2 provider   from a company or collaborator, who may     ~/shared_data/provider/
               or may not still have it
  3 external   public, can be downloaded again             ~/shared_data/external/
  4 derived    computed by scripts, can be made again      stays in the project, not catalogued

  data_store.py init
  data_store.py add PATH --tier 1|2|3 --origin TEXT [--set NAME] [--exp-id E01] [--in-place | --move] [--decision D-...]
        copies a file or folder into the store (links are left out and named), compares the copy with the original and makes it read-only.
        --in-place  only registers it where it is (for large data)
        --move      deletes the original after the copy was checked (tier 3 only, for downloads)
        --decision  replaces a file that is registered with other content. It names a decision with the effect 'corrected'.
                    The old file is kept in ~/shared_data/replaced/
        A second add of the same file adds the experiment and keeps the earlier ones.
  data_store.py find [TEXT] [--tier N] [--exp-id E01]
  data_store.py check [--quick]      compares every file with its checksum (--quick: only size and time),
                                     then brings the results up to date (ledger_check.py)
  data_store.py backup FOLDER [--tiers 1,2]   copies files and registers and checks the copies. Deletes nothing there
  data_store.py status

A file that changed or is missing makes every result of its experiment provisional (ledger_check.py).


@relation(R-DATA-1, R-DATA-2, R-DATA-3, R-DATA-4, R-DATA-5, R-DATA-6, R-DATA-8, scope=file)
"""
import argparse, contextlib, fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import schema as S

TIERS = {"1": "raw", "2": "provider", "3": "external"}
CATALOGUE, STATE = "CATALOGUE.csv", "data_state.json"


def root():
    return os.path.realpath(C.lab_root())


def store():
    return os.path.realpath(os.path.join(root(), "shared_data"))           # may be a link to another disk


def rel(p):
    """The name of a file in the catalogue: its path below the home folder, also when the store is on another disk."""
    if (p + os.sep).startswith(store() + os.sep):
        return os.path.normpath(os.path.join("shared_data", os.path.relpath(p, store())))
    return os.path.relpath(p, root())


@contextlib.contextmanager
def alone():
    """One add or backup at a time."""
    with open(C.path(".data_store.lock"), "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def catalogue():
    return C.latest(C.read_csv(CATALOGUE), "path")


def state(**new):
    try:
        with open(C.path(STATE), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    if new:
        d.update(new)
        tmp = C.path(f"{STATE}.{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        os.replace(tmp, C.path(STATE))
    return d


def files_in(p):
    """(file, name below p). Links are left out: a link is not the data."""
    if os.path.isfile(p):
        return [(p, os.path.basename(p))]
    return [(os.path.join(d, f), os.path.relpath(os.path.join(d, f), p)) for d, _, fs in os.walk(p) for f in sorted(fs)
            if os.path.isfile(os.path.join(d, f)) and not os.path.islink(os.path.join(d, f))]


def copy_checked(src, dst, want):
    """Copies to a temporary name first, so that a stopped copy never looks like a finished one."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for old in glob.glob(glob.escape(dst) + ".*.copying"):       # left by a stopped run
        os.remove(old)
    tmp = f"{dst}.{os.getpid()}.copying"
    try:
        shutil.copyfile(src, tmp)
        if sha256(tmp) != want:
            sys.exit(f"The copy of {src} is not the same as the original. Nothing was registered.")
        with contextlib.suppress(OSError):       # some disks keep no times or rights
            shutil.copystat(src, tmp)
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def init(a):
    for t in TIERS.values():
        os.makedirs(os.path.join(store(), t), exist_ok=True)
    print(f"{store()}: " + ", ".join(f"{t}/ (tier {n})" for n, t in TIERS.items()))


def add(a):
    src = os.path.realpath(os.path.expanduser(a.path))
    if not os.path.exists(src):
        sys.exit(f"{src} does not exist")
    if a.move and a.tier != "3":
        sys.exit("--move is only for tier 3: an original that cannot be downloaded again is never deleted")
    if a.exp_id and a.exp_id not in {e["exp_id"] for e in C.read_csv("experiments.csv")}:
        sys.exit(f"{a.exp_id} is not in the register. Add it first: ledger_add.py experiment")
    if a.decision:
        import ledger_check as K
        ds = C.read_csv("decisions.csv")
        if a.decision not in {d["decision_id"] for d in ds if d.get("effect") == "corrected"} - K.replaced_ids(ds):
            sys.exit(f"{a.decision} is not a valid decision with the effect 'corrected'. Nothing was changed.")
    if a.in_place and not src.startswith((root() + os.sep, store() + os.sep)):
        sys.exit(f"--in-place needs a path below {root()}")
    if not a.in_place and src.startswith(store() + os.sep):
        sys.exit("This is in the store already. Register it with --in-place")
    name = re.sub(r"[^\w.-]+", "_", a.set or (os.path.basename(src) if os.path.isdir(src) else os.path.splitext(os.path.basename(src))[0])).strip("._") or "data"
    if a.tier == "3":
        name += "_" + time.strftime("%Y%m%d")
    known, plan = catalogue(), []
    precious = {r["sha256"] for r in known.values() if r["tier"] in ("1", "2")}
    for p, below in files_in(src):
        dst = p if a.in_place else os.path.join(store(), TIERS[a.tier], name, below)
        h, old = sha256(p), known.get(rel(dst))
        if a.move and (rel(p) in known or h in precious):
            sys.exit(f"{p} is registered already, or has the content of a tier 1 or 2 file. It is not deleted. Nothing was changed.")
        if old and old["sha256"] != h and not a.decision:
            sys.exit(f"{rel(dst)} is registered with other content. Nothing was changed. "
                     "Use another --set, or --decision D-... when the scientist decided to replace it.")
        if not old and not a.in_place and os.path.exists(dst) and sha256(dst) != h:
            sys.exit(f"{rel(dst)} exists with other content and is not registered. Nothing was changed.")
        plan.append((p, dst, h))
    if not plan:
        sys.exit(f"No files in {src}")
    rows = []
    for p, dst, h in plan:
        if not a.in_place:
            if os.path.exists(dst) and sha256(dst) != h:
                kept = os.path.join(store(), "replaced", os.path.relpath(dst, store()) + time.strftime(".%Y%m%d-%H%M%S"))
                os.makedirs(os.path.dirname(kept), exist_ok=True)
                if os.path.exists(kept):
                    sys.exit(f"{kept} exists. Nothing was changed.")
                copy_checked(dst, kept, sha256(dst))
            if not os.path.exists(dst) or sha256(dst) != h:
                copy_checked(p, dst, h)
            with contextlib.suppress(OSError):
                os.chmod(dst, 0o444)
        st = os.stat(dst)
        exps = ";".join(dict.fromkeys(e for e in (known.get(rel(dst), {}).get("exp_id", "") + ";" + a.exp_id).split(";") if e))
        rows.append({"path": rel(dst), "tier": a.tier, "exp_id": exps, "origin": a.origin, "bytes": st.st_size, "mtime": int(st.st_mtime),
                     "sha256": h, "added": C.now(), "decision_id": a.decision, "notes": a.notes})
    C.append_rows(CATALOGUE, S.CATALOGUE, rows)
    if a.move:
        for p, _, _ in plan:
            os.remove(p)
    print(f"{len(rows)} file(s) registered, tier {a.tier} ({TIERS[a.tier]}): "
          + rel(os.path.commonpath([d for _, d, _ in plan]) if len(plan) > 1 else plan[0][1]))
    links = [os.path.join(d, x) for d, ds, fs in os.walk(src) for x in ds + fs if os.path.islink(os.path.join(d, x))]
    if links:
        print(f"  left out, because they are links and not data: {', '.join(links[:5])}" + (f" and {len(links) - 5} more" if len(links) > 5 else ""))


def find(a):
    hits = [r for r in catalogue().values() if (not a.tier or r["tier"] == a.tier) and (not a.exp_id or a.exp_id in r["exp_id"].split(";"))
            and all(w in " ".join(r.values()).lower() for w in a.text.lower().split())]
    for r in hits[:50]:
        print(" | ".join([r["path"], f"tier {r['tier']}", r["exp_id"] or "no experiment", r["origin"], size(int(r["bytes"]))]))
    print(f"{len(hits)} file(s)" + (", the first 50 are shown" if len(hits) > 50 else "")
          + ("" if hits else ". Not in the catalogue does not mean that it does not exist: look in the project folders too."))


def size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1000 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000


def check(a):
    cat, problems = catalogue(), {}
    for path, r in cat.items():
        p = os.path.join(root(), path)
        try:
            st = os.stat(p)
            same = st.st_size == int(r["bytes"]) and (int(st.st_mtime) == int(r["mtime"]) if a.quick else sha256(p) == r["sha256"])
            if not same:
                problems[path] = "changed"
        except FileNotFoundError:
            problems[path] = "missing"
        except OSError:
            problems[path] = "not readable"
    if a.quick:                                    # it cannot see a change that kept size and time, so a full check decides
        for path, (what, content) in state().get("found", {}).items():
            if path not in problems and cat.get(path, {}).get("sha256") == content:
                problems[path] = what
    else:
        before = state().get("found", {})                # a file that is away now was not proven to be right again
        old = {p: before[p] for p in problems if before.get(p, ["", ""])[1] == cat[p]["sha256"]}
        state(found={p: old.get(p) if p in old and what == "missing" else [what, cat[p]["sha256"]] for p, what in problems.items() if what != "missing" or p in old})
    loose = [rel(p) for t in TIERS.values() for p, _ in files_in(os.path.join(store(), t)) if rel(p) not in cat]
    state(problems=problems, checked=C.now(), quick=a.quick)
    print(f"{len(cat) - len(problems)} of {len(cat)} files are as registered" + (" (size and time only)" if a.quick else ""))
    for path, what in problems.items():
        print(f"  {what}: {path}" + (f" ({cat[path]['exp_id']})" if cat[path]["exp_id"] else ""))
    for path in loose[:20]:
        print(f"  not registered: {path}")
    if len(loose) > 20:
        print(f"  and {len(loose) - 20} more not registered")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger_check.py")], stdout=subprocess.DEVNULL)
    sys.exit(1 if problems else 0)


def backup(a):
    dest = os.path.realpath(os.path.expanduser(a.folder))
    if not os.path.isdir(dest):
        sys.exit(f"{dest} is not there. Is the disk connected? If it is, make the folder first. Nothing was copied.")
    if (dest + os.sep).startswith(store() + os.sep) or (dest + os.sep).startswith(os.path.realpath(C.LEDGER) + os.sep):
        sys.exit("A backup inside the store or the register protects nothing. Choose another disk.")
    tiers, copied, there, bad = [t.strip() for t in a.tiers.split(",")], 0, 0, []
    if not set(tiers) <= set(TIERS):
        sys.exit(f"--tiers takes 1, 2 and 3 with commas, not {a.tiers}. Nothing was copied.")
    reg = os.path.join(dest, "register", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(reg, exist_ok=True)
    for f in sorted(os.listdir(C.LEDGER)):
        if f.endswith(".csv") and f not in ("pi_prompts.csv", "captured.csv") or f in ("FIELD.md", "config.json"):
            shutil.copyfile(C.path(f), os.path.join(reg, f))
    for path, r in catalogue().items():
        if r["tier"] not in tiers:
            continue
        src, dst = os.path.join(root(), path), os.path.join(dest, "files", path)
        if os.path.exists(dst) and sha256(dst) == r["sha256"]:
            there += 1
        elif not os.path.exists(src) or sha256(src) != r["sha256"]:
            bad.append(path)                       # a damaged file must not replace a good copy
        else:
            if os.path.exists(dst):                # an older, replaced version: keep it beside the new one
                os.replace(dst, f"{dst}.before-{time.strftime('%Y%m%d-%H%M%S')}")
            copy_checked(src, dst, r["sha256"])
            copied += 1
    same_disk = os.stat(dest).st_dev == os.stat(root()).st_dev
    print(f"{copied} file(s) copied and checked, {there} already there, register saved in {reg}")
    for path in bad:
        print(f"  NOT copied, changed or missing: {path}")
    if same_disk:
        print("  Warning: this folder is on the same disk as the data. It does not help when the disk fails.")
    if bad:
        sys.exit(1)
    state(backup=C.now(), backup_folder=dest, backup_tiers=",".join(sorted(tiers)), backup_same_disk=same_disk)


def status(a):
    cat, s = catalogue(), state()
    for n, t in TIERS.items():
        rows = [r for r in cat.values() if r["tier"] == n]
        print(f"tier {n} {t:<9} {len(rows):>6} files  {size(sum(int(r['bytes']) for r in rows)):>9}")
    seen = {}
    for r in cat.values():
        seen.setdefault(r["sha256"], []).append(r)
    extra = [r for g in seen.values() for r in g[1:]]
    if extra:
        print(f"{len(extra)} file(s) are a second copy of another one ({size(sum(int(r['bytes']) for r in extra))}). Nothing is deleted by itself.")
    print(f"last check: {s.get('checked', 'never')}" + (f", {len(s['problems'])} problem(s)" if s.get("problems") else ""))
    print(f"last backup without a problem: {s.get('backup', 'never')}" + (f", tiers {s['backup_tiers']}" if s.get("backup_tiers") else "") + (" (on the same disk)" if s.get("backup_same_disk") else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("@relation")[0].rstrip(), formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init")
    p = sp.add_parser("add")
    p.add_argument("path"); p.add_argument("--tier", required=True, choices=list(TIERS)); p.add_argument("--origin", required=True)
    p.add_argument("--set", default=""); p.add_argument("--exp-id", default=""); p.add_argument("--decision", default=""); p.add_argument("--notes", default="")
    how = p.add_mutually_exclusive_group(); how.add_argument("--in-place", action="store_true"); how.add_argument("--move", action="store_true")
    p = sp.add_parser("find"); p.add_argument("text", nargs="?", default=""); p.add_argument("--tier", default=""); p.add_argument("--exp-id", default="")
    p = sp.add_parser("check"); p.add_argument("--quick", action="store_true")
    p = sp.add_parser("backup"); p.add_argument("folder"); p.add_argument("--tiers", default="1,2")
    sp.add_parser("status")
    a = ap.parse_args()
    run = {"init": init, "add": add, "find": find, "check": check, "backup": backup, "status": status}[a.cmd]
    with alone() if a.cmd in ("add", "backup") else contextlib.nullcontext():
        run(a)


if __name__ == "__main__":
    main()
