"""What exists: files in the work folders and results in the register. Existence, dates and review state only —
no claims and no numbers, so it is safe in a clean start. Read-only. Used by plan_card.py and handover.py.

@relation(R-PLAN-1, R-PLAN-3, R-PLAN-4, scope=file)
"""
import functools, os, re, sys, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import ledger_check as K
import scope

SOURCE = (".py", ".r", ".sh", ".smk", ".nf", ".ipynb", ".rmd", ".jl")
RESULT = (".csv", ".tsv", ".txt", ".json", ".xlsx", ".png", ".svg", ".pdf", ".html", ".parquet", ".rds", ".npz", ".pkl", ".h5", ".feather", ".gz")
NOT_RESULT = re.compile(r"(^plan\.json|_null_hypothesis\.json|_meta\.json|^requirements.*\.txt|log\.txt)$", re.I)
STOP = set("vs versus and or the of in on for with against between compare compared comparison to".split())


# ---------------------------------------------------------------- names

def tokens(s):
    s = unicodedata.normalize("NFKD", str(s)).lower()
    return re.findall(r"[^\W_]+", "".join(c for c in s if not unicodedata.combining(c)))


class Text:
    """A text prepared for matching: 'group A' is found in group_a, groupA and 'Group A'."""
    def __init__(self, s):
        t = tokens(s)
        self.words, self.joined = set(t), "".join(t)

    def has(self, p):
        return p in self.words or (len(p) > 2 and re.search(
            ("(?<![0-9])" if p[0].isdigit() else "") + re.escape(p) + ("(?![0-9])" if p[-1].isdigit() else ""), self.joined) is not None)

    def share(self, ps):
        return sum(self.has(p) for p in ps) / len(ps) if ps else 0


def phrases(s):
    out, glue = [], False
    for t in tokens(s):
        if t in STOP:
            glue = False
        elif glue and (len(t) == 1 or t.isdigit()):
            out[-1] += t                                # "group A", "feature 1": one name
        else:
            out.append(t); glue = True
    return list(dict.fromkeys(out))


def named(rid, path):
    """The row id stands as a word of its own in a path or note (A1 in A1_screen.csv, not in A12 or PA1)."""
    return bool(re.search(r"[A-Za-z]", rid) and len(rid) > 1
                and re.search(r"(?<![A-Za-z0-9])" + re.escape(rid) + r"(?![A-Za-z0-9])", path, re.I))


# ---------------------------------------------------------------- files

def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))


class Folder:
    def __init__(self, path, project):
        self.path, self.project = path, project
        self.name = os.path.relpath(path, os.path.realpath(os.path.join(C.lab_root(), project)))
        # names of finding folders often state the finding: show the id only
        self.label = re.sub(r"^(findings/[^_/]+)_.*", r"\1_…", self.name)
        self.files, self.scripts, self.reviews, self.unread = [], [], [], 0        # files: (relative path, date)

        def fail(_):
            self.unread += 1
        for dp, dirs, names in os.walk(path, onerror=fail):
            dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in C.SKIP_DIRS and not x.startswith(C.SKIP_DIR_PREFIXES))
            for n in sorted(names):
                low, p = n.lower(), os.path.join(dp, n)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                item = (os.path.relpath(p, path), iso(st.st_mtime))
                if low.endswith(SOURCE):
                    self.scripts.append(item)
                elif low.endswith("critic_review.md"):
                    self.reviews.append(item)
                elif st.st_size and low.endswith(RESULT) and not NOT_RESULT.search(n):
                    self.files.append(item)

    @functools.cached_property
    def texts(self):
        return [(f, Text(os.path.join(self.name, f[0]))) for f in self.files]

    @functools.cached_property
    def results(self):
        fam = scope.family(self.project)                # a moved folder's results may be registered to the earlier project
        return [r for r in register()[0] if r["project"] in fam and inside(r, self)]


@functools.lru_cache(None)
def folder(path, project):
    return Folder(os.path.realpath(path), project)


def subdirs(p):
    try:
        return sorted(e.path for e in os.scandir(p) if e.is_dir() and not e.name.startswith("."))
    except OSError:
        return []


@functools.lru_cache(None)
def work_folders(project):
    """Every folder that can hold work: analysis/*, findings/*, and any other folder of the project except data/."""
    root, out = os.path.join(C.lab_root(), project), []
    for d in subdirs(root):
        n = os.path.basename(d)
        if n in ("analysis", "findings"):
            out += subdirs(d)
        elif n != "data" and n not in C.SKIP_DIRS and not n.startswith(C.SKIP_DIR_PREFIXES):
            out.append(d)
    return [folder(d, project) for d in out]


# ---------------------------------------------------------------- register

@functools.lru_cache(None)
def register():
    """(results with effective status and 'first' = date registered, problem in plain words or '')."""
    h = C.header("results.csv")
    if h is None:
        return [], ""
    if "result_id" not in h:
        return [], "the results register cannot be read (probably re-saved by a spreadsheet): results may exist that are not listed here"
    first, problem = {}, ""
    raw = C.read_csv("results.csv", check=False)
    for r in raw:
        first.setdefault(r.get("result_id"), r.get("ts") or "")
    try:
        rows = K.compute(C.HOME, C.LEDGER).values()
    except (Exception, SystemExit) as e:                # e.g. a damaged decisions.csv: the result rows still count
        rows = [dict(r, effective_status=r.get("status") or "loose") for r in C.latest(raw, "result_id").values()]
        problem = f"a register cannot be read, so a withdrawn result can look valid here. {str(e)[:200]}"
    return [dict(r, first=first.get(r["result_id"], ""), project=r.get("project") or "") for r in rows if r["result_id"]], problem


def inside(r, f):
    root = os.path.realpath(C.lab_root())
    ps = K.split(r.get("source")) + K.split(r.get("doc_path")) or K.split(r.get("script_path")) + K.split(r.get("figure_paths"))
    base = os.path.basename(f.path)
    for p in ps:
        p = re.sub(r"^~(?=/)", root, p)
        for full in (p, os.path.join(root, p), os.path.join(root, r["project"], p)):
            if full.startswith(f.path + os.sep) or full == f.path:
                return True
        if re.match(r"\d{8}_", base) and base in p.split("/"):          # the folder was moved to another project
            return True
        if not os.path.isabs(p) and os.path.exists(os.path.join(f.path, p)):
            return True
    return False


def review(r):
    """'not reviewed' | 'reviewed' | 'rejected' (or withdrawn, not reproduced) | 'superseded'"""
    own, eff = r.get("status") or "loose", r["effective_status"]
    if "superseded" in (own, eff):
        return "superseded"
    if eff in ("rejected", "withdrawn", "not_reproduced"):
        return "rejected"
    if own in ("critic_accepted", "bench_confirmed"):
        return "reviewed"
    if own == "provisional" and (r.get("critical_open") or re.search("critic", r.get("notes") or "", re.I)):
        return "reviewed"                               # critic accepted it with a check still open
    return "not reviewed"


def plural(n, w):
    return f"{n} {w}" + ("" if n == 1 else "s")


def describe(results, files):
    """'4 results registered since 2025-03-04 (4 not reviewed), 12 files since 2025-03-04'"""
    out = []
    if results:
        n = {}
        for r in results:
            n[review(r)] = n.get(review(r), 0) + 1
        out.append(f"{plural(len(results), 'result')} registered since {min(r['first'] for r in results)[:10] or 'unknown date'} ("
                   + ", ".join(f"{n[k]} {k}" for k in ("not reviewed", "reviewed", "rejected", "superseded") if k in n) + ")")
    if files:
        out.append(f"{plural(len(files), 'file')} since {min(d for _, d in files)[:10]}")
    return ", ".join(out)


# ---------------------------------------------------------------- look-up

def find(queries, projects, skip=()):
    """Folders and results whose names match one of the queries. Returns (hits, exact): exact False = only similar names."""
    qs = [p for p in (phrases(q) for q in queries) if p]
    if not qs:
        return [], True

    def score(t):
        return max(t.share(q) for q in qs)
    best = {1: [], 0.5: []}
    for proj in projects:
        rest = {r["result_id"]: r for r in register()[0] if r["project"] == proj}
        scored = {i: score(Text(" ".join(str(r.get(k) or "") for k in ("claim", "line", "source", "script_path", "figure_paths", "doc_path", "notes"))))
                  for i, r in rest.items()}
        for f in work_folders(proj):
            mine = f.results
            for r in mine:
                rest.pop(r["result_id"], None)
            if f.path in skip:
                continue
            fs = [(x, score(t)) for x, t in f.texts]
            rs = [(r, scored.get(r["result_id"], 0)) for r in mine]
            lines = [(n, score(Text(l))) for n, l in plan_lines(f)]
            for lim in best:
                a, b, c = ([x for x, s in z if s >= lim] for z in (fs, rs, lines))
                if a or b or c:
                    best[lim].append((f, b, a, c))
        for lim in best:
            b = [r for i, r in rest.items() if scored[i] >= lim]
            if b:
                best[lim].append((None, b, [], []))
    return (best[1], True) if best[1] else (best[0.5], False)


def plan_lines(f):
    try:
        with open(os.path.join(f.path, "plan.md"), encoding="utf-8", errors="replace") as fh:
            return [(n, l) for n, l in enumerate(fh, 1) if l.strip()]
    except OSError:
        return []


def hit_line(h):
    f, rs, fs, lines = h
    what = describe(rs, fs)
    if not f:
        return f"register only: {what}"
    if not what:
        what = "named in its plan.md (line " + ", ".join(map(str, lines[:3])) + "); this folder holds " + (describe(f.results, f.files) or "no result files")
    return f"{f.project}/{f.label}: {what}"
