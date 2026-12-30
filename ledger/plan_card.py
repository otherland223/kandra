#!/usr/bin/env python3
"""The plan card: what the scientist asked for, row by row, and what exists for each row. It warns; it never blocks.

  plan_card.py find "<comparison>" [--project P]     BEFORE saying something was not run, and before any new design:
  plan_card.py find DIR --row A1                     which files and registered results exist (no claims, no numbers)
  plan_card.py show DIR                              write and print the card, to show the scientist
  plan_card.py approve DIR --rows A1,A2 [--words T]  record the scientist's reply (taken from the message log) for the rows the scientist agreed to
  plan_card.py approve DIR --rows A1 --undo          recorded by mistake
  plan_card.py set DIR --row A1[,A2] [--status not-started|running|in-review|blocked|negative|shown|dropped] [--note WHY]
                       [--results R-1,R-2] [--files F,DIR]           link what exists to the row
  plan_card.py status [DIR]                          the card with the state of every row (no DIR: all open plans)
  plan_card.py handover [PROJECT]                    draft overview of all work of a project and the projects it continues

DIR/plan.json, written by the main thread:
  {"question": "<the scientist's words>", "asked_on": "YYYY-MM-DD",
   "rows": [{"id": "A1", "comparison": "…", "data": "…", "method": "…", "output": "what the scientist will get",
             "names": ["optional: words used for this row in file names"]}],
   "left_out": [{"what": "…", "why": "…"}], "limits": ["…"],
   "existing_methods": [{"what": "… or 'none found: where you looked'", "reused": "yes|no", "why": "…"}],
   "first_look": "only when an exploration.md exists and the plan uses other data: 'other data: which'"}
Files and register sources that carry the row id (A1_screen.csv) link themselves. The state of a row comes from files and
register; what was said and set is kept in ~/ledger/plan_log.jsonl (append-only).


@relation(R-PLAN-1, R-PLAN-2, R-PLAN-3, R-PLAN-4, R-PLAN-6, R-PLAN-7, scope=file)
"""
import argparse, contextlib, fcntl, glob, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labcommon as C
import evidence as E
import scope

ROW = ("comparison", "data", "method", "output")
STATES = ("not-started", "running", "in-review", "blocked", "negative", "shown", "dropped")
STALLED_H = 24


class PlanError(Exception):
    pass


def norm(s):
    return re.sub(r"\s+", " ", str(s if s is not None else "")).strip()


def cell(s):
    return norm(s).replace("|", "/")


def ids_in(s):
    return [x for x in re.split(r"[,;\s]+", s or "") if x]


# ---------------------------------------------------------------- log (append-only, one JSON object per line)

def log_file():
    return os.path.join(C.LEDGER, "plan_log.jsonl")


@contextlib.contextmanager
def locked():
    os.makedirs(os.path.join(C.LEDGER, "state"), exist_ok=True)
    with open(os.path.join(C.LEDGER, "state", "plan_log.lock"), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def append(ev):
    with open(log_file(), "ab+") as fh:
        if fh.tell():
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                fh.write(b"\n")
        fh.write((json.dumps(dict(ev, ts=C.now()), ensure_ascii=False) + "\n").encode())


def read_log():
    """All events. Unreadable lines are set aside in a copy and reported on the card; the readable ones stay in use."""
    with locked():
        try:
            with open(log_file(), encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except FileNotFoundError:
            return []
        good = []
        for l in lines:
            try:
                ev = json.loads(l)
                if not isinstance(ev, dict) or not {"ts", "event"} <= set(ev):
                    raise ValueError
                good.append(ev)
            except ValueError:
                pass
        if len(good) < len([l for l in lines if l.strip()]):
            aside = f"{log_file()}.damaged-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
            os.link(log_file(), aside)                  # the damaged file itself, under its new name
            scope.write_text(log_file(), "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in good))
            append({"event": "damaged", "file": aside})
            good.append({"event": "damaged", "file": aside, "ts": C.now()})
        return good


# ---------------------------------------------------------------- plan

def key(d):
    return os.path.relpath(os.path.realpath(d), os.path.realpath(C.lab_root()))


def entries(plan):
    """Everything on the card that is not a row, as text: a filter added here after the scientist's reply must be visible."""
    return {"left_out": [norm(x.get("what")) + ": " + (norm(x.get("why")) or "no reason given") for x in plan["left_out"]],
            "limits": [norm(x) for x in plan["limits"]],
            "first_look": [norm(plan["first_look"])] if plan.get("first_look") else []}


class Plan:
    def __init__(self, d, log=None):
        self.dir = os.path.realpath(d)
        p = os.path.join(d, "plan.json")
        try:
            with open(p, encoding="utf-8") as fh:
                plan = json.load(fh)
        except FileNotFoundError:
            raise PlanError(f"no plan.json in {d}")
        except (ValueError, OSError) as e:
            raise PlanError(f"{key(d)}/plan.json cannot be read ({str(e)[:60]}). Files and results are not affected: plan_card.py find")
        rows = plan.get("rows") if isinstance(plan, dict) else None
        ids = [r.get("id") if isinstance(r, dict) else None for r in rows] if isinstance(rows, list) else []
        if not ids or not all(isinstance(i, str) and re.fullmatch(r"[\w.-]+", i) for i in ids) or len(set(ids)) < len(ids):
            raise PlanError(f"{key(d)}/plan.json: 'rows' needs a list of rows, each with its own id (letters, digits, . _ -)")
        for k in ("left_out", "limits", "existing_methods"):
            v = plan.get(k) or []
            v = v if isinstance(v, list) else [v]
            plan[k] = [norm(x.get("what") if isinstance(x, dict) else x) for x in v] if k == "limits" else [x if isinstance(x, dict) else {"what": x} for x in v]
        self.plan, self.rows = plan, rows
        self.gaps = [f"'{k}' is empty" for k in ("question", "limits", "existing_methods") if not plan.get(k)]
        self.gaps += [f"row {r['id']}: '{k}' is empty" for r in rows for k in ROW if not norm(r.get(k))]
        if len(rows) > 15:
            self.gaps.append(f"{len(rows)} rows do not fit on one page: put several comparisons in one row")
        log = read_log() if log is None else log
        self.log = [e for e in log if e.get("plan") == key(self.dir)]
        self.damaged = [e for e in log if e["event"] == "damaged"]
        rel = key(self.dir).split(os.sep)
        self.folder = E.folder(self.dir, rel[0])
        self.linked = {i: self.evidence(r) for i, r in zip(ids, rows)}

    def events(self, kind, rid=None):
        return [e for e in self.log if e["event"] == kind and (rid is None or rid in e.get("rows", ()))]

    def last(self, rid):
        return next((e for e in reversed(self.events("set", rid)) if e.get("status")), {})

    def evidence(self, r):
        """(results, files) of a row: linked by hand, or carrying its id or one of its names. A plan with one row owns its folder."""
        rid, f = r["id"], self.folder
        sets = self.events("set", rid)
        hand = {x for e in sets for x in e.get("results", ())}
        qs = [E.phrases(n) for n in (r.get("names") or []) if E.phrases(n)] if isinstance(r.get("names"), list) else []

        def mine(text, t):
            return len(self.rows) == 1 or E.named(rid, text) or any(t.share(q) == 1 for q in qs)
        res = {x["result_id"]: x for x in E.register()[0] if x["result_id"] in hand}
        for x in f.results:
            text = " ".join(str(x.get(k) or "") for k in ("source", "script_path", "figure_paths", "line", "notes"))
            if mine(text, E.Text(text)):
                res[x["result_id"]] = x
        files = {os.path.join(f.path, n): d for (n, d), t in f.texts if mine(n, t)}
        for p in (x for e in sets for x in e.get("files", ())):
            p = os.path.join(os.path.realpath(C.lab_root()), p)
            if os.path.isdir(p):
                files.update({os.path.join(p, n): d for n, d in E.folder(p, self.folder.project).files})
            elif os.path.isfile(p):
                files[p] = E.iso(os.path.getmtime(p))
        return list(res.values()), list(files.items())

    def unlinked(self):
        res = {x["result_id"] for rs, _ in self.linked.values() for x in rs}
        fs = {p for _, files in self.linked.values() for p, _ in files}
        return ([x for x in self.folder.results if x["result_id"] not in res],
                [x for x in self.folder.files if os.path.join(self.folder.path, x[0]) not in fs])

    def state(self, rid):
        """(state word, text for the card). Files and register decide; what Claude noted only adds to them."""
        results, files = self.linked[rid]
        live = [r for r in results if E.review(r) != "superseded"]
        n = {k: sum(E.review(r) == k for r in live) for k in ("not reviewed", "reviewed", "rejected")}
        e = self.last(rid)
        st, since, note = e.get("status", ""), e.get("ts", ""), norm(e.get("note"))
        have, day = E.describe(results, files), since[:10]
        why, tail = (f": {note}" if note else ""), (f". Exists: {have}" if have else "")
        hours = (time.time() - time.mktime(time.strptime(since, "%Y-%m-%dT%H:%M:%S"))) / 3600 if since else 0
        newer = [r for r in live if r["ts"] >= since]
        if st == "dropped":
            return "dropped", f"dropped {day}{why}{tail}"
        if st == "blocked":
            return "blocked", f"BLOCKED since {day}{why}{tail or '. No files found in this folder'}"
        if st == "shown":
            open_ = [r for r in live if E.review(r) == "not reviewed"]
            return ("computed" if open_ else "shown"), f"shown to you {day}{why}" + (f"; since then or still NOT reviewed: {E.plural(len(open_), 'result')}" if open_ else "") + tail
        if st in ("running", "in-review") and not newer and (hours < STALLED_H or not have or max(d for _, d in files or [("", "")]) < since):
            age = f"{hours:.0f} h" if hours < 48 else f"{hours / 24:.0f} days"
            return ("stalled" if hours >= STALLED_H else st), (
                {"running": "running", "in-review": "being reviewed"}[st] + f" since {since[:16].replace('T', ' ')} ({age})"
                + (", POSSIBLY STALLED" if hours >= STALLED_H else "") + why + tail)
        if not have:
            if any(self.unlinked()):
                return "unclear", "no result linked to this row, but this folder holds results (see below)"
            return "not started", f"not started: no files found in {self.folder.name}" + why
        if n["not reviewed"] or not live:
            word = "computed, NOT reviewed" if not n["reviewed"] + n["rejected"] else "partly reviewed"
            return "computed", f"{word}, not shown to you: {have}"
        if st == "negative" or not n["reviewed"]:
            return "negative", f"negative or rejected, not shown to you yet: {have}"
        return "reviewed", f"reviewed, NOT shown to you yet: {have}"

    def reply(self, rid):
        """What is open about the scientist's reply to this row, for the card ('' = the scientist agreed to the row as it stands)."""
        e = next(iter(reversed(self.events("reply", rid))), None)
        row = next(r for r in self.rows if r["id"] == rid)

        def changed(old):
            return ", ".join(k for k in ROW if norm(row.get(k)) != norm(old.get(k)))
        if not e or e.get("undo"):
            was = [c for c in (changed(x["seen"][rid]) for x in self.events("shown") if rid in x["seen"]) if c]
            return f"CHANGED ({was[0]}), waits for your reply" if was else "waits for your reply"
        seen = (e.get("seen") or {}).get(rid)
        if not seen:
            return "added or changed after your message: is it right?"
        return f"CHANGED after your reply ({changed(seen)}): is it right?" if changed(seen) else ""

    def asks(self, rid):
        return "" if self.last(rid).get("status") in ("dropped", "shown") else self.reply(rid)

    def gone(self):
        """Rows the scientist was shown that are no longer in plan.json."""
        ids = {r["id"] for r in self.rows}
        return list(dict.fromkeys(i for e in self.events("shown") for i in e["seen"] if i not in ids and self.last(i).get("status") != "dropped"))

    # ------------------------------------------------------------ card

    def earlier(self):
        """[(row ids, text)]: other folders and plans of this project (and the projects it continues) that may answer a row."""
        out, projects, log = [], scope.family(self.folder.project), read_log()
        skip = {r["id"]: [self.dir] for r in self.rows}
        mine = {r["id"]: E.phrases(r.get("comparison")) for r in self.rows}
        for d in plan_dirs(projects):
            if d == self.dir:
                continue
            try:
                other = Plan(d, log)
            except PlanError:
                continue
            for r in other.rows:
                q, t = E.phrases(r.get("comparison")), E.Text(norm(r.get("comparison")))
                same = [i for i, p in mine.items() if p and q and t.share(p) == 1 and E.Text(" ".join(p)).share(q) >= 0.5]
                if same:
                    out.append((same, f"row {r['id']} of plan {key(d)}: {other.state(r['id'])[1]}"))
                    for i in same:
                        skip[i].append(d)
        for r in self.rows:
            hits, exact = E.find(r.get("names") if isinstance(r.get("names"), list) and r["names"] else [norm(r.get("comparison"))], projects, skip=skip[r["id"]])
            if exact:
                out += [([r["id"]], E.hit_line(h)) for h in hits[:3]]
        return out

    def first_look(self):
        """The warning that a scan of this project came before the plan. Files decide, so it does not depend on anybody's memory."""
        looks = [os.path.join(d, "exploration.md") for p in scope.family(self.folder.project)
                 for d in [self.dir] + sorted(glob.glob(os.path.join(glob.escape(os.path.join(C.lab_root(), p)), "analysis", "*")))]
        looks = list(dict.fromkeys(key(f) for f in looks if os.path.isfile(f)))
        said = norm(self.plan.get("first_look"))
        if not looks:
            return ""
        if re.match(r"(?i)other data: *\S", said):
            return f"**First look:** {', '.join(looks)}. This plan uses {said}."
        return (f"**A first look came before this plan** ({', '.join(looks)}). A test on the same data cannot confirm what that look showed. "
                "Only new data can.")

    def counts(self):
        ids = [r["id"] for r in self.rows if self.last(r["id"]).get("status") != "dropped"]
        have = [i for i in ids if any(self.linked[i])]
        st = {i: self.state(i)[0] for i in ids}
        return ids, have, st

    def render(self):
        p, old = self.plan, self.earlier()
        done_before = {i for ids, _ in old for i in ids}
        replies = [e for e in self.events("reply") if any(e is self.events("reply", i)[-1] for i in e["rows"]) and not e.get("undo")]
        before = {k: set(v) for k, v in (replies[-1].get("entries") or {}).items()} if replies else None
        out = ["# Plan", "", f"**Your question** ({p.get('asked_on') or 'date not noted'}): \"{norm(p.get('question'))}\"", ""] + ([self.first_look() + (" **(changed after your reply)**" if before is not None and set(entries(p)["first_look"]) != before.get("first_look", set()) else ""), ""] if self.first_look() else []) + [
               "| Row | Comparison | Data | Method | What you get | State |", "|---|---|---|---|---|---|"]
        for r in self.rows:
            ask, (st, text) = self.asks(r["id"]), self.state(r["id"])
            if r["id"] in done_before and st in ("not started", "unclear"):
                text += ". EARLIER WORK EXISTS: see below"
            out.append("| " + " | ".join([r["id"]] + [cell(r.get(k)) or "(missing)" for k in ROW]
                                         + [cell(text) + (f". **{ask}**" if ask else "")]) + " |")
        out += [f"| {i} | | | | | **was on the card you saw, then taken out: is that right?** |" for i in self.gone()]
        ids, have, st = self.counts()
        out += ["", f"{E.plural(len(ids), 'row')}: results or files exist for {len(have)}, reviewed {sum(s in ('reviewed', 'negative', 'shown') for s in st.values())}, "
                f"shown to you {sum(s == 'shown' for s in st.values())}."]
        rs, fs = self.unlinked()
        if rs or fs:
            out.append(f"Also in this folder, not linked to a row: {E.describe(rs, fs)}.")
        if self.folder.unread:
            out.append(f"{E.plural(self.folder.unread, 'subfolder')} could not be read.")
        if old:
            out += ["", "**Earlier work that may already answer a row**"] + [f"- {', '.join(ids)}: {cell(x)}" for ids, x in old[:10]] + ([f"- and {len(old) - 10} more"] if len(old) > 10 else [])
        for k, title in (("left_out", "Not included"), ("limits", "Known limits")):
            now = entries(p)[k]
            out += ["", f"**{title}**"] + ([f"- {x}" + (" **(added after your reply)**" if before is not None and x not in before.get(k, ()) else "") for x in now] or ["- nothing noted"])
            out += [f"- {x} **(taken out after your reply)**" for x in sorted((before or {}).get(k, set()) - set(now))]
        out += ["", "**Existing methods**"] + ([f"- {norm(x.get('what'))}" + (f" (reused: {norm(x['reused'])})" if x.get("reused") else "")
                                                + (f": {norm(x['why'])}" if x.get("why") else "") for x in p["existing_methods"]] or ["- nothing noted"])
        if replies:
            e = replies[-1]
            out += ["", f"Claude recorded your reply on {e['ts'][:10]} (rows {', '.join(e['rows'])})."
                    + ("" if e.get("words") else " No message of yours was found for it: please check.")]
        if E.register()[1]:
            out += ["", f"Warning: {E.register()[1]}."]
        if self.damaged:
            e = self.damaged[-1]
            out += ["", f"Warning: part of the plan history was unreadable on {e['ts'][:10]} and was set aside ({os.path.basename(e['file'])}). Replies and notes may be missing; files and results were checked again."]
        return "\n".join(out) + "\n"

    def brief(self):
        """Lines for the session start card; '' when every row was shown or dropped."""
        ids, have, st = self.counts()
        left = [i for i in ids if st[i] != "shown"]
        asks = [i for i in ids if self.asks(i)] + self.gone()
        if not left and not asks:
            return ""

        def some(*k):
            return [i for i in left if st[i] in k]
        raw = [i for i in have if any(E.review(r) == "not reviewed" for r in self.linked[i][0]) or not self.linked[i][0]]
        rs, fs = self.unlinked()
        parts = [f"results or files exist for {len(have)}/{len(ids)} rows", f"shown to the scientist {len(ids) - len(left)}/{len(ids)}"]
        for word, rows in (("NOT reviewed", raw), ("reviewed, not shown", some("reviewed", "negative")), ("blocked", some("blocked")),
                           ("possibly stalled", some("stalled")), ("running", some("running", "in-review")), ("not linked to a row: " + E.describe(rs, fs), ["see card"] if rs or fs else []),
                           ("ask the scientist about", asks)):
            if rows:
                parts.append(f"{word} {', '.join(rows[:6])}" + (" …" if len(rows) > 6 else ""))
        return f"Plan {key(self.dir)}: " + "; ".join(parts)


def plan_dirs(projects):
    return [os.path.realpath(os.path.dirname(p)) for proj in projects
            for p in sorted(glob.glob(os.path.join(glob.escape(os.path.join(C.lab_root(), proj)), "analysis", "*", "plan.json")))]


def open_plans(projects):
    """(directory, one line) for each plan that is not finished, newest first; a broken plan is listed, not hidden."""
    out, log = [], read_log()
    for d in sorted(plan_dirs(projects), key=os.path.basename, reverse=True):
        try:
            b = Plan(d, log).brief()
        except PlanError as e:
            b = f"Plan {key(d)}: {str(e)[:120]}"
        if b:
            out.append((d, b))
    return out


def here():
    """Projects of this session: where it was started, where it is now, and the projects they continue."""
    sid = scope.current_sid()
    out = []
    for p in (C.project_of(os.getcwd()), scope.session(sid).get("project", "") if sid else ""):
        out += [x for x in scope.family(p) if x not in out]
    return out


# ---------------------------------------------------------------- commands

def record(d, event, **kw):
    with locked():
        append(dict({"plan": key(d), "event": event}, **kw))


def card(d):
    p = Plan(d)
    txt = p.render()
    try:
        scope.write_text(os.path.join(p.dir, "plan_card.md"), txt)
    except OSError as e:
        print(f"[lab] plan_card.md not written: {e}", file=sys.stderr)
    return p, txt


def show(a):
    p, txt = card(a.dir)
    record(a.dir, "shown", seen={r["id"]: {k: norm(r.get(k)) for k in ROW} for r in p.rows}, entries=entries(p.plan))
    print(txt)
    if p.gaps:
        print("[lab] The card has gaps: " + "; ".join(p.gaps))
    print(f"[lab] Show the scientist this card, in the scientist's language. After the scientist's reply: plan_card.py approve {a.dir} --rows <the rows the scientist agreed to>")


def status(a):
    dirs = [a.dir] if a.dir else [d for d, _ in open_plans(here())]
    if not dirs:
        others = [key(d) for d in plan_dirs(C.projects(C.lab_root())) if d not in plan_dirs(here())]
        print(f"No open plan card in {', '.join(here()) or 'this folder'}. That does not mean nothing was run: plan_card.py find \"<comparison>\"."
              + (f" Plans in other projects: {', '.join(others[:8])}" if others else ""))
    for d in dirs:
        print(f"## {d}")
        try:
            p, txt = card(d)
        except PlanError as e:
            if a.dir:
                raise
            print(e)
            continue
        print(txt)
        for r in p.rows:
            rs, _ = p.linked[r["id"]]
            if rs:
                print(f"[lab] {r['id']}: {', '.join(x['result_id'] for x in rs[:12])}" + (f" and {len(rs) - 12} more" if len(rs) > 12 else ""))


def scientist_messages(since, project):
    try:
        rows = [r for r in C.read_csv("pi_prompts.csv") if (r.get("ts") or "") >= since and norm(r.get("prompt"))]
    except Exception:
        return []
    fam = scope.family(project)
    return ([r for r in rows if C.project_of(r.get("cwd")) in fam] or rows)


def approve(a):
    p = Plan(a.dir)
    ids = [i for i in ids_in(a.rows) if i in p.linked]
    if not ids:
        raise PlanError(f"name the rows the scientist agreed to: --rows {','.join(p.linked)}")
    if a.undo:
        record(a.dir, "reply", rows=ids, undo=True)
        return print(f"{', '.join(ids)}: waits for the scientist's reply again")
    shown, before = p.events("shown"), p.events("reply")
    # what the scientist wrote since the last recorded reply, or else the scientist's latest message; showing the card again does not cancel it
    msgs = scientist_messages(shown[0]["ts"], p.folder.project) if shown else []
    msgs = [m for m in msgs if not before or m["ts"] > before[-1]["ts"]][-5:] or msgs[-1:]
    words = [norm(m["prompt"])[:1000] for m in msgs] or ([norm(a.words)] if a.words else [])
    saw = [e for e in shown if not msgs or e["ts"] <= msgs[-1]["ts"]]             # the last card the scientist had before that message
    record(a.dir, "reply", rows=ids, words=words, from_log=bool(msgs), seen={i: saw[-1]["seen"].get(i) for i in ids} if saw else {},
           entries=saw[-1].get("entries") if saw else {})
    p, _ = card(a.dir)
    print(f"Claude recorded the scientist's reply for {', '.join(ids)}: " + (" / ".join(f'"{w}"' for w in words) or "NO message from the scientist was found after the card was shown")
          + ("" if msgs or not words else " (not in the message log; your wording)"))
    print("This is a note, not a check. If these words do not agree to these rows: approve --undo, and ask the scientist.")
    for i in ids:
        if p.reply(i):
            print(f"{i}: {p.reply(i)} Ask the scientist about this row only; the other rows go on.")
    unknown = [i for i in ids_in(a.rows) if i not in p.linked]
    if unknown:
        print(f"not in plan.json, ignored: {' '.join(unknown)}")


def set_(a):
    p = Plan(a.dir)
    known = set(p.linked) | set(p.gone())
    ids = [i for i in ids_in(a.row) if i in known]
    if not ids:
        raise PlanError(f"no such row; rows: {', '.join(sorted(known))}")
    if a.status and a.status not in STATES:
        raise PlanError(f"status must be one of {', '.join(STATES)}. Computed and reviewed are read from files and register: link them with --results / --files")
    if a.status in ("blocked", "dropped") and not a.note:
        raise PlanError("say why, in words the scientist understands: --note")
    reg = {r["result_id"] for r in E.register()[0]}
    res = [x for x in ids_in(a.results) if x in reg]
    files, bad = [], [x for x in ids_in(a.results) if x not in reg]
    for f in (x.strip() for x in re.split(r"[,;]", a.files or "") if x.strip()):
        full = next((q for q in (os.path.join(a.dir, f), os.path.join(C.lab_root(), f), os.path.abspath(os.path.expanduser(f))) if os.path.exists(q)), "")
        files, bad = (files + [key(full)], bad) if full else (files, bad + [f])
    if not (a.status or res or files):
        raise PlanError("nothing to set" + (f"; not found: {', '.join(bad)}" if bad else ""))
    record(a.dir, "set", rows=ids, status=a.status or "", note=norm(a.note), results=res, files=files)
    p, _ = card(a.dir)
    for i in ids:
        print(f"{i}: " + (p.state(i)[1] if i in p.linked else a.status))
    if bad:
        print(f"not found, not linked: {', '.join(bad)}")


def find(a):
    if a.row:
        p = Plan(a.what)
        projects, rows = scope.family(p.folder.project), [r for r in p.rows if r["id"] in ids_in(a.row)]
        if not rows:
            raise PlanError(f"no row {a.row}")
        for r in rows:
            print(f"{r['id']} in {key(p.dir)}: {p.state(r['id'])[1]}")
        queries = [q for r in rows for q in (r.get("names") or [norm(r.get("comparison"))])]
    else:
        projects, queries = scope.family(a.project) if a.project else here(), [a.what]
    projects = [x for x in projects if os.path.isdir(os.path.join(C.lab_root(), x))]
    hits, exact = E.find(queries, projects)
    planned, log = [], read_log()
    for d in plan_dirs(projects) if not a.row else []:
        try:
            p = Plan(d, log)
        except PlanError as e:
            planned.append(str(e))
            continue
        planned += [f"row {r['id']} of plan {key(d)}: {p.state(r['id'])[1]}" for r in p.rows
                    if any(q and E.Text(norm(r.get("comparison"))).share(q) == 1 for q in map(E.phrases, queries))]
    print(f"Looked in {', '.join(projects) or 'no project folder'} for: {' / '.join(queries)}")
    for x in planned[:15]:
        print("- " + x)
    if hits and not exact:
        print("No exact match. Similar names, please check:")
    for h in sorted(hits, key=lambda h: -len(h[1]) - len(h[2]))[:15]:
        print("- " + E.hit_line(h))
        if h[1]:
            print("    results: " + ", ".join(r["result_id"] for r in h[1][:10]) + (" …" if len(h[1]) > 10 else ""))
        if h[2] and h[0].label == h[0].name:
            print("    files: " + ", ".join(n for n, _ in h[2][:4]) + (" …" if len(h[2]) > 4 else ""))
    if not hits:
        print("No files found and no registered result with these names. Files may carry other names: look at the folders below. "
              "Say 'no files found in …', never 'it was never run'.")
    fs = [f for p in projects for f in E.work_folders(p) if f.files or f.results]
    print(f"All work folders with results ({len(fs)}):")
    for f in sorted(fs, key=lambda f: max([d for _, d in f.files] or [""]), reverse=True)[:20]:
        print(f"- {f.project}/{f.label}: {E.describe(f.results, f.files)}")
    if len(fs) > 20:
        print(f"- and {len(fs) - 20} older")
    if E.register()[1]:
        print("WARNING: " + E.register()[1])


def handover(a):
    import handover as H
    H.main(a.project or next(iter(here()), ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("@relation")[0].rstrip(), formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("find"); p.add_argument("what"); p.add_argument("--row"); p.add_argument("--project")
    p = sp.add_parser("show"); p.add_argument("dir")
    p = sp.add_parser("status"); p.add_argument("dir", nargs="?")
    p = sp.add_parser("approve"); p.add_argument("dir"); p.add_argument("--rows", required=True); p.add_argument("--words", "--quote"); p.add_argument("--undo", action="store_true")
    p = sp.add_parser("set"); p.add_argument("dir"); p.add_argument("--row", "--rows", required=True)
    for o in ("--status", "--note", "--results", "--files"):
        p.add_argument(o)
    p = sp.add_parser("handover"); p.add_argument("project", nargs="?")
    a = ap.parse_args()
    try:
        {"find": find, "show": show, "status": status, "approve": approve, "set": set_, "handover": handover}[a.cmd](a)
    except PlanError as e:
        sys.exit(f"Not done: {e}")


if __name__ == "__main__":
    import plan_card                                    # one module, also for handover.py
    plan_card.main()
