"""Plan card as a delivery tracker (run: python3 tests/test_plan_card.py). Everything in a throw-away lab root; neutral data only."""
import csv, json, os, re, shutil, subprocess, sys, tempfile, time, unittest
from concurrent.futures import ThreadPoolExecutor

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD_DAY = time.mktime((2025, 3, 4, 9, 0, 0, 0, 0, -1))
PLAN = {"question": "do the pots differ between the groups?", "asked_on": "2025-03-04",
        "rows": [{"id": "A1", "comparison": "group A vs group B", "data": "d1", "method": "linear model", "output": "table with names"},
                 {"id": "A2", "comparison": "group A vs group C", "data": "d2", "method": "linear model", "output": "bar chart"}],
        "left_out": [{"what": "group D", "why": "later"}], "limits": ["few names"], "existing_methods": [{"what": "screen.py", "reused": "yes"}]}


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.led = os.path.join(self.root, "ledger")
        shutil.copytree(os.path.join(SYS, "ledger"), self.led, ignore=shutil.ignore_patterns("__pycache__"))
        self.config(lab_root=self.root)
        self.sid, self.proj = "s1", os.path.join(self.root, "P1")
        self.w = self.folder("P1", "20250304_x")
        self.hook("session_card.py", source="startup")
        self.plan(PLAN)
        self.run_("experiment", "--title", "pots", "--raw-path", "raw", script="ledger_add.py")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    # ---- helpers
    def config(self, **kw):
        p = os.path.join(self.led, "config.json")
        d = dict(json.load(open(p)), **kw)
        json.dump(d, open(p, "w"))

    def folder(self, proj, name):
        d = os.path.join(self.root, proj, "analysis", name)
        os.makedirs(d, exist_ok=True)
        return d

    def plan(self, p, d=None):
        json.dump(p, open(os.path.join(d or self.w, "plan.json"), "w"))

    def edit(self, **kw):
        p = json.loads(json.dumps(PLAN)); p["rows"][1].update(kw); self.plan(p)

    def env(self):
        return dict({k: v for k, v in os.environ.items() if "SESSION_ID" not in k}, LEDGER_DIR=self.led, LAB_SESSION_ID=self.sid)

    def run_(self, *a, ok=True, script="plan_card.py"):
        if "critic_accepted" in a and script == "ledger_add.py":
            a += ("--review", self.file("review.md", self.root, text="VERDICT: ACCEPT\nCRITICAL_OPEN: none\n"))
        r = subprocess.run([sys.executable, os.path.join(self.led, script), *a], capture_output=True, text=True, env=self.env(), cwd=self.proj)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def hook(self, script, clean_log=True, **kw):
        r = subprocess.run([sys.executable, os.path.join(self.led, "hooks", script)], capture_output=True, text=True, env=self.env(),
                           input=json.dumps(dict({"session_id": self.sid, "cwd": self.proj}, **kw)))
        self.assertEqual(r.returncode, 0)
        if clean_log:
            e = os.path.join(self.led, "hook_errors.log")
            self.assertFalse(os.path.exists(e), os.path.exists(e) and open(e).read())
        if script == "session_card.py" and r.stdout:
            d = json.loads(r.stdout); self.greeting = d.get("systemMessage", "")
            return d["hookSpecificOutput"]["additionalContext"]
        return r.stdout

    def says(self, text):
        self.hook("pi_prompt.py", prompt=text)

    def tick(self):                                      # the message log has whole seconds
        time.sleep(1.05)

    def analyst(self, prompt):
        return self.hook("agent_guard.py", tool_name="Agent", tool_input={"subagent_type": "lab-analyst", "prompt": prompt})

    def file(self, name, d=None, when=OLD_DAY, text="x\n"):
        p = os.path.join(d or self.w, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(text); os.utime(p, (when, when))
        return p

    def result(self, source, project="P1", claim="SECRET claim 0.91"):
        return self.run_("result", "--project", project, "--claim", claim, "--source", source, "--exp-ids", "E01", script="ledger_add.py").split()[0]

    def backdate(self, name="results.csv"):
        p = os.path.join(self.led, name)
        s = open(p, encoding="utf-8", newline="").read()
        open(p, "w", encoding="utf-8", newline="").write(re.sub(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d", "2025-03-04T09:00:00", s))

    def row(self, rid, text=None):
        return next(l for l in (text or self.run_("status", self.w)).splitlines() if l.startswith(f"| {rid} |"))


class Undelivered(Base):
    def test_finds_unreported_results(self):
        """The card finds results of an older folder although no row was updated.

        @relation(R-PLAN-1, R-PLAN-4, R-SES-1, scope=function)
        """
        self.run_("show", self.w); self.says("yes"); self.run_("approve", self.w, "--rows", "A1,A2")
        self.assertNotIn("deny", self.analyst(f"Work in {self.w}, rows A1 and A2"))
        for r in ("A1", "A2"):
            for n in range(2):
                self.result(self.file(f"{r}_screen{n}.csv"))
        self.run_("set", self.w, "--row", "A2", "--status", "blocked", "--note", "interpretation stopped by an error")
        self.backdate(); self.backdate("plan_log.jsonl")
        # a new folder that continues P1; new session; clean start
        self.config(linked_projects={"P1_2": ["P1"]})
        self.proj, self.sid = os.path.join(self.root, "P1_2"), "s2"
        os.makedirs(self.proj)
        self.hook("session_card.py", source="startup")
        self.run_("clean", script="scope.py")
        self.assertIn("plan_card.py status", self.hook("pi_prompt.py", prompt="where are we?"))
        start = self.hook("session_card.py", source="resume")
        self.assertIn("CLEAN START is on", start)
        self.assertIn("results or files exist for 2/2 rows; shown to the scientist 0/2; NOT reviewed A1, A2; blocked A2", start)
        self.assertIn("4 registered results, 4 NOT reviewed", start)
        card = self.run_("status")
        self.assertIn("computed, NOT reviewed, not shown to you: 2 results registered since 2025-03-04 (2 not reviewed), 2 files since 2025-03-04", self.row("A1", card))
        self.assertIn("BLOCKED since 2025-03-04: interpretation stopped by an error. Exists: 2 results", self.row("A2", card))
        look = self.run_("find", "Group A vs. group B")
        self.assertIn("P1/analysis/20250304_x", look); self.assertIn("4 results registered", look)
        self.assertIn("row A2 of plan P1/analysis/20250304_x: BLOCKED", self.run_("find", "group A vs group C"))
        # the same rows designed again in the new folder: the earlier work is on the card
        w2 = self.folder("P1_2", "20250311_y"); self.plan(PLAN, w2)
        new = self.run_("show", w2)
        self.assertIn("EARLIER WORK EXISTS", self.row("A1", new))
        self.assertIn("row A1 of plan P1/analysis/20250304_x: computed, NOT reviewed", new)
        for text in (start, card, look, new):
            self.assertNotIn("SECRET", text); self.assertNotIn("0.91", text)
            self.assertNotIn("never run", text.replace("never 'it was never run'", ""))

    def test_old_folder_without_plan_json(self):
        """An older folder has only plan.md, and file names that do not carry a row id.

        @relation(R-PLAN-1, scope=function)
        """
        os.remove(os.path.join(self.w, "plan.json"))
        self.file("plan.md", text="# plan\n- [ ] screen_1 — group A vs group B\n")
        self.file("out/screen_1.csv"); self.result("analysis/20250304_x/out/screen_1.csv")
        w2 = self.folder("P1", "20250311_y"); self.plan(PLAN, w2)
        self.assertIn("EARLIER WORK EXISTS", self.row("A1", self.run_("show", w2)))
        self.assertIn("named in its plan.md (line 2); this folder holds 1 result registered", self.run_("find", w2, "--row", "A1"))
        self.file("findings/F-009_group_A_wins/t.csv", self.proj)
        self.assertNotIn("wins", self.run_("find", "group A"))                             # a finding folder's name can state the finding
        out = self.run_("find", "something else entirely")
        self.assertIn("No files found", out); self.assertIn("P1/analysis/20250304_x: 1 result registered", out)


class Card(Base):
    def test_a_first_look_is_named_before_the_yes(self):
        """@relation(R-PLAN-7, scope=function)"""
        self.assertNotIn("first look", self.run_("show", self.w))
        look = self.folder("P1", "20250301_look"); self.file("exploration.md", look, text="SECRET")
        card = self.run_("show", self.w)
        self.assertIn("A first look came before this plan", card); self.assertIn("20250301_look/exploration.md", card); self.assertNotIn("SECRET", card)
        for said, there in (("same data", True), ("other data:", True), ("other data: harvest of May", False)):
            self.plan(dict(PLAN, first_look=said), self.w)
            self.assertEqual("cannot confirm" in self.run_("show", self.w), there, said)
        self.assertIn("harvest of May", self.run_("show", self.w))
        self.plan(PLAN, self.w); self.run_("show", self.w); self.says("yes"); self.run_("approve", self.w, "--rows", "A1,A2")
        self.assertNotIn("(changed after your reply)", self.run_("show", self.w))
        self.plan(dict(PLAN, first_look="other data: harvest of May"), self.w); self.assertIn("(changed after your reply)", self.run_("show", self.w))

    def test_evidence_decides(self):
        """@relation(R-PLAN-1, scope=function)"""
        self.assertIn("not started: no files found in analysis/20250304_x", self.row("A1"))
        self.file("A1_null_hypothesis.json"); self.file("A12_other.csv")
        self.assertNotIn("computed", self.row("A1"))                           # a pre-registration or another id is not a result
        self.assertIn("no result linked to this row, but this folder holds results", self.row("A1"))
        rid = self.result("analysis/20250304_x/A1_screen.csv")                 # relative source, no file: still counts
        self.assertIn("computed, NOT reviewed, not shown to you: 1 result", self.row("A1"))
        st = lambda *a: self.run_("status", "--id", rid, "--status", *a, script="ledger_add.py")
        st("critic_accepted")
        self.assertIn("reviewed, NOT shown to you yet", self.row("A1"))
        self.run_("set", self.w, "--row", "A1", "--status", "negative")
        self.assertIn("negative or rejected", self.row("A1"))
        self.run_("set", self.w, "--row", "A1", "--status", "shown")
        self.assertIn("shown to you 20", self.row("A1"))
        st("rejected")
        self.run_("set", self.w, "--row", "A1", "--status", "not-started")
        self.assertIn("negative or rejected", self.row("A1"))                  # a note cannot hide what the register says

    def test_negative_is_not_told_before_review(self):
        """@relation(R-PLAN-3, scope=function)"""
        self.result("analysis/20250304_x/A1_screen.csv")
        self.assertIn("computed, NOT reviewed", self.run_("set", self.w, "--row", "A1", "--status", "negative"))

    def test_shown_but_unreviewed_stays_visible(self):
        """@relation(R-PLAN-3, scope=function)"""
        self.result("analysis/20250304_x/A1_screen.csv")
        self.assertIn("NOT reviewed: 1 result", self.run_("set", self.w, "--row", "A1", "--status", "shown"))
        self.assertIn("shown to the scientist 0/2", self.hook("session_card.py", source="resume"))

    def test_links_by_hand_and_by_name(self):
        """@relation(R-PLAN-1, scope=function)"""
        rid = self.result("elsewhere.csv"); f = self.file("out/table.csv")
        out = self.run_("set", self.w, "--row", "A2", "--results", f"{rid},R-9999", "--files", "out/table.csv;nope.csv")
        self.assertIn("1 result registered", out); self.assertIn("1 file", out)
        self.assertIn("not found, not linked: R-9999, nope.csv", out)
        p = json.loads(json.dumps(PLAN)); p["rows"][0]["names"] = ["ab_screen"]; self.plan(p)
        self.file("ab_screen_top.csv")
        self.assertIn("1 file", self.row("A1"))
        self.assertTrue(os.path.exists(f))

    def test_stalled_and_relaunched(self):
        """@relation(R-PLAN-3, scope=function)"""
        self.run_("set", self.w, "--rows", "A1,A2", "--status", "running")
        self.assertIn("running since", self.row("A1")); self.assertNotIn("STALLED", self.row("A1"))
        self.backdate("plan_log.jsonl")
        if time.time() - OLD_DAY > 86400:
            self.assertIn("POSSIBLY STALLED", self.row("A1"))
            self.assertIn("possibly stalled A1, A2", self.hook("session_card.py", source="resume"))
        self.run_("set", self.w, "--row", "A1", "--status", "blocked", ok=False)          # why?
        self.run_("set", self.w, "--row", "A1", "--status", "blocked", "--note", "no memory")
        self.analyst(f"{self.w} rows A1")
        self.assertNotIn("BLOCKED", self.row("A1")); self.assertIn("running since", self.row("A1"))
        self.run_("set", self.w, "--row", "A1", "--status", "done", ok=False)             # nobody can declare a row done

    def test_dropped_can_come_back(self):
        """@relation(R-PLAN-3, scope=function)"""
        self.assertIn("dropped", self.run_("set", self.w, "--row", "A2", "--status", "dropped", "--note", "not needed"))
        self.assertIn("1 row:", self.run_("status", self.w))
        self.run_("set", self.w, "--row", "A2", "--status", "not-started")
        self.assertNotIn("dropped", self.row("A2"))

    def test_bad_plans(self):
        """@relation(R-PLAN-6, scope=function)"""
        self.plan(dict(PLAN, limits=[], existing_methods="none"))
        self.assertIn("gaps: 'limits' is empty", self.run_("show", self.w))                # a gap is named, not refused
        for bad in ({"rows": []}, dict(PLAN, rows=PLAN["rows"] * 2), dict(PLAN, rows=[{"id": "a b"}]), [1], dict(PLAN, rows="x")):
            self.plan(bad); self.run_("show", self.w, ok=False)
        open(os.path.join(self.w, "plan.json"), "w").write("{broken")
        self.file("A1.csv")
        self.assertIn("cannot be read", self.run_("show", self.w, ok=False))
        self.assertIn("cannot be read", self.hook("session_card.py", source="resume"))
        self.assertIn("cannot be read", self.run_("status"))
        self.assertIn("cannot be read", self.analyst(f"{self.w} A1"))
        self.assertIn("1 file", self.run_("find", "group A vs group B"))

    def test_status_from_another_folder(self):
        """@relation(R-PLAN-1, scope=function)"""
        os.makedirs(os.path.join(self.root, "P9")); self.proj = os.path.join(self.root, "P9")
        self.assertIn("| A1 |", self.run_("status"))                                       # the session belongs to P1
        self.sid = "s9"; self.hook("session_card.py", source="startup")
        out = self.run_("status")
        self.assertIn("P1/analysis/20250304_x", out); self.assertIn("does not mean nothing was run", out)


class Reply(Base):
    def test_partial_yes_approve_first(self):
        """@relation(R-PLAN-2, scope=function)"""
        self.run_("show", self.w); self.says("yes but change row 2")
        self.run_("approve", self.w, "--rows", "A1")
        self.tick(); self.edit(method="simple test"); self.run_("show", self.w)
        self.assertNotIn("**", self.row("A1")); self.assertIn("CHANGED (method), waits for your reply", self.row("A2"))

    def test_partial_yes_show_first(self):
        """@relation(R-PLAN-2, scope=function)"""
        self.run_("show", self.w); self.says("yes but change row 2")
        self.tick(); self.edit(method="simple test"); self.run_("show", self.w); self.run_("show", self.w)
        out = self.run_("approve", self.w, "--rows", "A1")
        self.assertIn('"yes but change row 2"', out)
        self.assertNotIn("**", self.row("A1")); self.assertIn("CHANGED (method), waits for your reply", self.row("A2"))
        self.assertIn("CHANGED after your reply (method)", self.run_("approve", self.w, "--rows", "A1,A2"))   # the scientist had not seen the new row 2
        self.tick(); self.says("fine"); self.run_("approve", self.w, "--rows", "A2")
        self.assertNotIn("**", self.row("A2")); self.assertNotIn("**", self.row("A1"))

    def test_changes_after_the_yes_are_visible(self):
        """@relation(R-PLAN-2, scope=function)"""
        self.run_("show", self.w); self.says("ok"); self.run_("approve", self.w, "--rows", "A1 and A2")
        p = json.loads(json.dumps(PLAN)); p["left_out"].append({"what": "half the items", "why": "filter"}); p["limits"] = ["other"]; p["rows"].pop()
        self.plan(p)
        out = self.run_("status", self.w)
        self.assertIn("half the items: filter **(added after your reply)**", out)
        self.assertIn("other **(added after your reply)**", out); self.assertIn("few names **(taken out after your reply)**", out)
        self.assertIn("| A2 | | | | | **was on the card you saw, then taken out", out)
        self.assertIn("ask the scientist about A2", self.hook("session_card.py", source="resume"))

    def test_reply_is_a_record(self):
        """@relation(R-PLAN-2, scope=function)"""
        self.assertIn("NO message from the scientist", self.run_("approve", self.w, "--rows", "A1"))        # never shown: recorded, and said so
        self.assertIn("No message of yours was found", self.run_("status", self.w))
        self.run_("show", self.w); self.tick()
        self.sid = "another-session"
        self.says("agreed, please begin with the pots of group “A”")                    # curly apostrophes, typo, other session
        out = self.run_("approve", self.w, "--rows", "A1", "--words", "agreed")
        self.assertIn("agreed, please begin with the pots of group “A”", out); self.assertIn("not a check", out)
        self.assertNotIn("**", self.row("A1"))
        self.run_("approve", self.w, "--rows", "A1", "--undo")
        self.assertIn("waits for your reply", self.row("A1"))
        self.run_("approve", self.w, "--rows", "all", ok=False); self.run_("approve", self.w, ok=False)   # rows by name
        p = os.path.join(self.led, "pi_prompts.csv")
        s = open(p, encoding="utf-8").read().replace(",", ";"); open(p, "w", encoding="utf-8").write(s)
        self.assertIn("your wording", self.run_("approve", self.w, "--rows", "A1", "--words", "yes"))     # unreadable log

    def test_expectation_does_not_reach_the_critic(self):
        """@relation(R-REV-3, scope=function)"""
        self.run_("show", self.w); self.says("yes, it should show only group K as winner"); self.run_("approve", self.w, "--rows", "A1")
        self.assertNotIn("group K", self.run_("--decisions", script="ledger_query.py"))
        self.assertNotIn("group K", self.run_("status", self.w))
        self.assertNotIn("group K", open(os.path.join(self.w, "plan_card.md")).read())


class Hook(Base):
    def test_analyst_is_never_refused(self):
        """@relation(R-PLAN-6, scope=function)"""
        for d in (self.w, f'"{self.w}"', "P1/analysis/20250304_x", self.w + "/plan.json", "analysis/20250304_x (approved)"):
            for r in ("A1 and A2", "A1 (first comparison)", "A1.", "all", "[A1, A2]", ""):
                self.assertNotIn("permissionDecision", self.analyst(f"Plan: {d} Rows: {r}"))
        out = json.loads(self.analyst("MODE: focused\nOne follow-up"))["hookSpecificOutput"]
        self.assertEqual(set(out), {"hookEventName", "additionalContext"}); self.assertIn("side work", out["additionalContext"])
        self.assertEqual(self.hook("agent_guard.py", tool_name="Agent", tool_input={"subagent_type": "lab-data_engineer", "prompt": "inventory"}), "")
        os.remove(os.path.join(self.w, "plan.json"))
        self.assertEqual(self.analyst("Run it"), "")                                       # older folders without a card

    def test_reminder_names_undelivered_rows(self):
        """@relation(R-PLAN-6, scope=function)"""
        self.file("A1_screen.csv"); self.result(os.path.join(self.w, "A1_screen.csv"))
        self.assertIn("computed but not shown to the scientist yet: A1", self.analyst(f"{self.w}: follow-up on row A2"))
        self.assertIn("A1 already has files or results", self.analyst(f"{self.w}: A1"))

    def test_start_card_keeps_safety_lines(self):
        """@relation(R-SES-1, scope=function)"""
        open(os.path.join(self.led, "OVERVIEW_P1.txt"), "w").write("\n".join(f"line {i} claim" for i in range(8)))
        open(os.path.join(self.led, "hook_errors.log"), "w").write("x")
        self.file("plan.md", text="- [ ] todo\n")
        for i in range(3):                                                                 # finished plans, newer than the open one
            d = self.folder("P1", f"2025031{i}_done"); self.plan(PLAN, d)
            self.run_("set", d, "--rows", "A1,A2", "--status", "dropped", "--note", "n")
        self.plan(PLAN, self.folder("P1", "20250301_open")); self.plan(PLAN, self.folder("P1", "20250302_open"))
        self.run_("clean", script="scope.py")
        out = self.hook("session_card.py", clean_log=False, source="compact")
        self.assertLessEqual(len(out.splitlines()), 15)
        for s in ("CLEAN START", "Scope:", "guards may be off", "20250304_x", "20250302_open", "1 more open plan"):
            self.assertIn(s, out)
        self.assertNotIn("_done", out); self.assertNotIn("claim", out.replace("claims", ""))
        self.run_("clean", "off", script="scope.py")
        out = self.hook("session_card.py", clean_log=False, source="compact")
        for s in ("Scope:", "guards may be off", "20250304_x", "line 0"):
            self.assertIn(s, out)


class Robust(Base):
    def test_parallel_writers(self):
        """@relation(R-REG-7, scope=function)"""
        self.run_("show", self.w)
        p = json.loads(json.dumps(PLAN)); p["rows"] = [dict(PLAN["rows"][0], id=f"B{i}") for i in range(15)]; self.plan(p)
        jobs = [lambda i=i: self.analyst(f"{self.w} row B{i}") for i in range(15)] * 3 + [lambda: self.run_("show", self.w)] * 10
        with ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda f: f(), jobs))
        log = [json.loads(l) for l in open(os.path.join(self.led, "plan_log.jsonl"))]
        self.assertEqual(sum(e["event"] == "set" for e in log), 45); self.assertEqual(sum(e["event"] == "shown" for e in log), 11)
        self.assertFalse([f for f in os.listdir(self.w) + os.listdir(self.led) if f.endswith(".tmp") or "damaged" in f])

    def test_truncated_log(self):
        """@relation(R-REG-7, scope=function)"""
        self.run_("show", self.w); self.says("ok"); self.run_("approve", self.w, "--rows", "A1,A2"); self.result("analysis/20250304_x/A1.csv")
        p = os.path.join(self.led, "plan_log.jsonl")
        raw = open(p, "rb").read(); open(p, "wb").write(raw[:-40])                          # the last line (the scientist's reply) is cut
        out = self.run_("status", self.w)
        self.assertIn("plan history was unreadable", out); self.assertIn("waits for your reply", self.row("A1", out))
        self.assertIn("computed, NOT reviewed", self.row("A1", out))                       # evidence does not depend on the log
        aside = [f for f in os.listdir(self.led) if "damaged" in f]
        self.assertEqual(len(aside), 1); self.assertEqual(open(os.path.join(self.led, aside[0]), "rb").read(), raw[:-40])
        self.run_("approve", self.w, "--rows", "A1"); self.assertNotIn("**", self.row("A1"))
        open(p, "wb").write(b"\x00\xff garbage"); self.run_("status", self.w)
        self.run_("set", self.w, "--row", "A1", "--status", "blocked", "--note", "again"); self.assertIn("BLOCKED", self.row("A1"))

    def test_damaged_register_is_reported(self):
        """@relation(R-REG-7, scope=function)"""
        self.result("analysis/20250304_x/A1.csv")
        p = os.path.join(self.led, "results.csv")
        s = open(p, encoding="utf-8").read().replace(",", ";"); open(p, "w", encoding="utf-8").write(s)
        for out in (self.run_("status", self.w), self.run_("find", "group A vs group B"), self.hook("session_card.py", source="resume"),
                    self.run_("--methods", script="ledger_query.py")):
            self.assertIn("register cannot be read", out)

    def test_damaged_decisions_do_not_revive_a_result(self):
        """@relation(R-REG-7, scope=function)"""
        rid = self.result("f"); add = lambda *a: self.run_(*a, script="ledger_add.py")
        add("status", "--id", rid, "--status", "critic_accepted"); add("decision", "--quote", "wrong", "--effect", "withdrawn", "--applies-to", rid)
        self.assertIn("withdrawn=1", self.run_(script="ledger_check.py"))
        for name in ("decisions.csv", "experiments.csv", "results.csv"):
            p = os.path.join(self.led, name)
            with open(p, encoding="utf-8") as fh:
                good = fh.read()
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(good.replace(",", ";"))
            for script in ("ledger_check.py", "ledger_query.py"):
                self.assertIn(f"{name}: the header", self.run_(script=script, ok=False))
            with open(os.path.join(self.led, "STALE.md"), encoding="utf-8") as fh:
                self.assertIn("withdrawn (1)", fh.read(), "the last good list stays")
            self.assertIn("cannot be read", self.hook("session_card.py", source="resume"))
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(good)

    def test_large_register(self):
        """About 7 MB: 9000 rows, the latest row per result wins, every command within the hook limits.

        @relation(R-REG-11, scope=function)
        """
        p = os.path.join(self.led, "results.csv")
        self.result("analysis/20250304_x/A1.csv")
        fields = next(csv.reader(open(p, encoding="utf-8")))
        with open(p, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            for status in ("loose", "critic_accepted"):
                for i in range(2, 4502):
                    w.writerow({"result_id": f"R-{i:04d}", "ts": f"2025-03-{4 if status == 'loose' else 5:02d}T10:00:00", "project": "P1", "claim": "c " * 250, "status": status,
                                "source": f"analysis/20250304_x/{'A1' if i % 2 else 'A2'}_{i}.csv", "exp_ids": "E01", "script_path": "/s/a.py", "notes": "n " * 60})
        self.assertGreater(os.path.getsize(p), 6e6)
        t = time.time(); out = self.run_("status", self.w); t1 = time.time() - t
        self.assertIn("2250 results registered since 2025-03-04 (2250 reviewed)", self.row("A2", out))
        self.assertIn("1 not reviewed, 2250 reviewed", self.row("A1", out))
        t = time.time(); self.hook("session_card.py", source="resume"); t2 = time.time() - t
        t = time.time(); self.analyst(f"{self.w} A1"); t3 = time.time() - t
        t = time.time(); self.run_("handover", "P1"); t4 = time.time() - t
        print(f"\nlarge register: status {t1:.1f} s, start card {t2:.1f} s (limit 15), analyst hook {t3:.1f} s (limit 5), handover {t4:.1f} s", file=sys.stderr)
        self.assertLess(t2, 7); self.assertLess(t3, 3)


class Linked(Base):
    def read(self, path, tool="Read"):
        return '"deny"' in self.hook("scope_guard.py", tool_name=tool, tool_input={"file_path": path, "path": path, "pattern": "x"})

    def test_linked_project_is_readable(self):
        """@relation(R-SEE-4, scope=function)"""
        self.result("f", claim="linked claim"); old = self.file("findings/F-001_x/notes.md", self.proj)
        self.proj, self.sid = os.path.join(self.root, "P1_2"), "s2"; os.makedirs(self.proj)
        self.hook("session_card.py", source="startup")
        q = lambda *a: self.run_(*a, script="ledger_query.py")
        self.assertTrue(self.read(old)); self.assertNotIn("linked claim", q())                # default: none
        self.config(linked_projects={"P1_2": "P1", "P1": ["P1_2"]})                            # text or list; a loop does no harm
        self.assertFalse(self.read(old)); self.assertFalse(self.read(os.path.join(self.root, "P1"), "Grep"))
        self.assertIn("linked claim", q()); self.assertIn("linked claim", q("--project", "P1"))
        self.assertTrue(self.read(os.path.join(self.root, "P3", "findings", "x.md")))
        self.run_("clean", script="scope.py")
        self.assertTrue(self.read(old)); self.assertFalse(self.read(os.path.join(self.root, "P1", "findings", "F-001_x", "s.py")))

    def test_methods(self):
        """@relation(R-SEE-3, scope=function)"""
        doc = self.file("findings/F-003_x/F-003.md", self.proj, text="# SECRET\n## Method\nLinear model, `scripts/a.py`. The score was 0.91. group K highest\n## Result\nSECRET\n")
        self.file("findings/F-004_x/F-004.md", self.proj, text="# SECRET\n## Method\nsee scripts/b.py\n")
        rid = self.result("f", claim="SECRET"); self.run_("status", "--id", rid, "--status", "withdrawn", "--doc", doc, script="ledger_add.py")
        self.run_("result", "--project", "P1", "--claim", "SECRET", "--source", "f", "--exp-ids", "E01", "--script", os.path.join(self.w, "scripts/p.py"), script="ledger_add.py")
        self.file("scripts/p.py")
        self.run_("clean", script="scope.py")
        out = self.run_("--methods", script="ledger_query.py")
        self.assertRegex(out, r"P1:F-003 \| withdrawn \| Method section: \S+F-003.md \| scripts: scripts/a.py")
        self.assertRegex(out, r"P1:F-004 \| not in the register \| .*scripts/b.py"); self.assertRegex(out, r"not reviewed \| Method section: no \| scripts: \S+/p.py\n")
        for s in ("SECRET", "0.91", "highest"):
            self.assertNotIn(s, out)
        self.assertFalse(self.read(os.path.join(self.w, "scripts/p.py"))); self.assertTrue(self.read(doc))
        self.assertIn("without --text", self.run_("--methods", "--text", "zzz", script="ledger_query.py"))

    def test_handover(self):
        """@relation(R-PLAN-5, scope=function)"""
        self.config(linked_projects={"P1_2": ["P1", "GONE"]})
        self.file("plan.md", text="- [ ] A1_screen — lab-analyst — todo\n- [x] lost_piece — x — done\n" + "filler SECRETTEXT\n" * 30000 + "## Open questions\n- SECRET\n")
        self.assertGreater(os.path.getsize(os.path.join(self.w, "plan.md")), 500000)
        self.file("A1_screen.csv"); self.file("A1_critic_review.md", text="SECRET\nVERDICT: REVISE\nCRITICAL_OPEN: none\n")
        rid = self.result(os.path.join(self.w, "A1_screen.csv")); self.run_("status", "--id", rid, "--status", "critic_accepted", script="ledger_add.py"); self.result(os.path.join(self.w, "A1_screen.csv"))
        self.file("t.csv", self.folder("P1", "naïve | odd\nname")); os.makedirs(os.path.join(self.root, "P1_2"))
        term = self.run_("handover", "P1_2")
        doc = open(os.path.join(self.led, "handover", "P1_2.md"), encoding="utf-8").read()
        self.assertIn("2 registered results: 1 not reviewed, 1 reviewed", term)
        for s in ("screen", "20250304_x", "SECRET", "odd"):
            self.assertNotIn(s, term)
        for s in ("DRAFT", "Planned piece 'group A vs group B': 2 results", "1 REVISE", "No folder found at", "naïve / odd name", "line 30003", "needs the scientist's check", "| H1 |"):
            self.assertIn(s, doc)
        self.assertIn("No files found under these names in analysis/20250304_x", doc); self.assertIn("lost_piece", doc)
        self.assertNotIn("SECRET", doc); self.assertNotRegex(doc.replace("does not mean 'never run'", ""), "never run")
        self.proj, self.sid = os.path.join(self.root, "P1_2"), "s2"
        self.assertIn("Handover (draft of", self.hook("session_card.py", source="startup"))
        self.run_("handover", "NOPE", ok=False)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
