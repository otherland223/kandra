"""Looking things up, showing other projects, lists for reading, switching off. Run: python3 tests/test_scripts.py"""
import ast, csv, glob, json, os, subprocess, sys, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_plan_card as T

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Scripts(T.Base):
    def setUp(self):
        super().setUp()
        self.hook("session_card.py", source="startup")

    def rows(self, name):
        with open(os.path.join(self.led, name), encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def text(self, *name):
        with open(os.path.join(*name), encoding="utf-8") as fh:
            return fh.read()

    def add(self, *a, **kw):
        return self.run_(*a, script="ledger_add.py", **kw)

    def query(self, *a):
        return self.run_(*a, script="ledger_query.py")

    def test_outputs_that_cite_a_withdrawn_result(self):
        """@relation(R-REG-8, scope=function)"""
        good, bad = self.result("f", claim="stays"), self.result("f", claim="goes")
        for title, rid in (("safe talk", good), ("old poster", bad)):
            self.assertRegex(self.add("output", "--type", "talk", "--title", title, "--file", "t.pdf", "--cites", rid, "--status", "presented"), r"^O\d\d")
        self.add("status", "--id", good, "--status", "critic_accepted")
        self.add("decision", "--quote", "that one is wrong", "--effect", "withdrawn", "--applies-to", bad)
        self.assertIn("outputs at risk=1", self.run_(script="ledger_check.py"))
        stale = self.text(self.led, "STALE.md")
        self.assertIn(f"old poster (presented): {bad} (withdrawn)", stale); self.assertNotIn("safe talk", stale)

    def test_lists_for_reading(self):
        """@relation(R-REG-9, scope=function)"""
        doc = self.file("findings/F-001_x/F-001.md", self.proj, text="# x\nStatus: loose\n")
        rid = self.result("f", claim="a | claim"); self.add("status", "--id", rid, "--status", "critic_accepted", "--doc", doc)
        self.run_(script="ledger_check.py")
        self.assertIn("critic-reviewed", self.text(self.led, "FINDINGS.md"))
        run = lambda: self.run_("--project", "P1", "--home", self.root, "--ledger", self.led, script="finding_docs.py")
        index = os.path.join(self.proj, "findings", "INDEX.md")
        self.assertIn("written: 1", run())
        self.assertRegex(self.text(index), r"\| \[F-001\]\(<F-001_x/F-001.md>\) \| critic-reviewed \| a / claim \|")
        self.add("status", "--id", rid, "--status", "withdrawn"); run(); self.assertIn("| withdrawn |", self.text(index))
        with open(index, "w") as fh:
            fh.write("# my own list\n")
        self.assertIn("left alone", run()); self.assertEqual(self.text(index), "# my own list\n")

    def test_finding_document_that_disagrees(self):
        """@relation(R-REG-9, scope=function)"""
        doc = self.file("findings/F-002_x/F-002.md", self.proj, text="# x\nStatus: critic-reviewed\n")
        rid = self.result("f"); self.add("status", "--id", rid, "--status", "withdrawn", "--doc", doc)
        self.run_(script="ledger_check.py")
        self.assertIn("finding document says 'critic-reviewed', register says 'withdrawn'", self.query("--text", rid))

    def test_look_up(self):
        """@relation(R-REG-10, scope=function)"""
        a, b = self.result("f", claim="tall pots"), self.result("f", claim="small pots"); self.add("status", "--id", b, "--status", "withdrawn")
        self.add("experiment", "--title", "bench 2", "--raw-path", "raw/x", "--caveats", "lamp broken")
        self.assertIn("lamp broken", self.query("--experiments", "--text", "bench")); self.assertEqual(self.query("--experiments", "--text", "zzz"), "")
        self.assertIn(b, self.query("--status", "withdrawn")); self.assertNotIn(a, self.query("--status", "withdrawn"))
        self.assertIn(a, self.query("--text", "TALL")); self.assertNotIn(b, self.query("--text", "TALL"))

    def test_a_decision_finds_results_in_other_projects(self):
        """@relation(R-REG-2, R-SEE-1, scope=function)"""
        rid = self.result("f", project="P3", claim="HIDDEN bench 2 result")
        out = self.add("decision", "--quote", "bench 2 was wrong", "--effect", "excluded", "--applies-to-match", "bench 2")
        self.assertIn("applies to 1 result(s)", out); self.assertNotIn("HIDDEN", out)
        self.assertEqual(self.rows("decisions.csv")[-1]["applies_to"], rid)

    def test_show_other_projects_for_an_hour(self):
        """@relation(R-SEE-1, R-SEE-2, scope=function)"""
        self.result("f", project="P3", claim="other claim")
        there = os.path.join(self.root, "P3", "findings", "x.md")
        hidden = lambda: '"deny"' in self.hook("scope_guard.py", tool_name="Read", tool_input={"file_path": there})
        scope = lambda *a, **kw: self.run_(*a, script="scope.py", **kw)
        self.assertTrue(hidden()); self.assertIn("hidden", self.query("--all-projects")); self.assertIn("hidden", self.query("--project", "P3"))
        self.assertIn("60 minutes", scope("on")); self.assertIn("more minutes", scope("status"))
        self.assertFalse(hidden()); self.assertIn("other claim", self.query("--all-projects"))
        p = os.path.join(self.led, "state", "sessions", "%s.json" % self.sid); d = json.loads(self.text(p)); d["visible_until"] = time.time() - 1
        with open(p, "w") as fh:
            json.dump(d, fh)
        self.assertTrue(hidden(), "an hour later it is hidden again"); self.assertIn("hidden", scope("status"))
        scope("on", "--always"); self.assertFalse(hidden()); scope("off", "--always"); self.assertTrue(hidden())
        scope("on"); scope("off"); self.assertTrue(hidden())
        self.sid = "unknown"; self.assertIn("no session record", scope("on", ok=False)); scope("wrong", ok=False)

    def test_clean_start_hides_own_results(self):
        """@relation(R-SEE-3, scope=function)"""
        self.result("f", claim="own claim"); self.assertIn("own claim", self.query())
        self.run_("clean", script="scope.py"); self.assertIn("CLEAN START", self.run_("status", script="scope.py"))
        self.assertNotIn("own claim", self.query())
        self.run_("clean", "off", script="scope.py"); self.assertIn("own claim", self.query())

    def test_a_message_that_names_a_result(self):
        """@relation(R-SES-2, scope=function)"""
        rid = self.result("f", claim="SECRET claim"); self.add("status", "--id", rid, "--status", "withdrawn")
        out = self.hook("pi_prompt.py", prompt=f"are you sure about {rid}?")
        self.assertIn(f"register: {rid} — withdrawn", out); self.assertIn("only with new data or a new", out)
        self.assertEqual(self.rows("pi_prompts.csv")[-1]["prompt"], f"are you sure about {rid}?")

    def test_an_expectation_is_no_criterion(self):
        """@relation(R-SES-2, scope=function)"""
        self.assertIn("NOT the filter or criterion", self.hook("pi_prompt.py", prompt="the cut-off should give only the tall pots"))

    def test_a_broken_hook_writes_a_log(self):
        """@relation(R-SES-4, scope=function)"""
        self.config(hidden_dirs=5)
        self.assertNotIn("deny", self.hook("scope_guard.py", clean_log=False, tool_name="Read", tool_input={"file_path": os.path.join(self.root, "P3", "x.md")}))
        self.assertIn("scope_guard.py", self.text(self.led, "hook_errors.log")); self.assertIn("logged an error", self.hook("session_card.py", clean_log=False, source="resume"))

    def check_draft(self, text):
        r = subprocess.run([sys.executable, os.path.join(self.led, "ledger_query.py"), "--cited-in", self.file("reports/d.md", self.proj, text=text)],
                           capture_output=True, text=True, env=self.env(), cwd=self.proj)
        self.assertEqual(r.stderr, ""); return r.returncode, r.stdout

    def test_a_draft_is_checked(self):
        """@relation(R-OUT-1, scope=function)"""
        good, new, bad = (self.result("f", claim=c) for c in ("SECRET a", "SECRET b", "SECRET c"))
        self.add("status", "--id", good, "--status", "critic_accepted"); self.add("status", "--id", bad, "--status", "withdrawn")
        code, out = self.check_draft(f"# T\n## Abstract\nTaller by 20 % [{good}].\n## 3. Results\n### 3.1 Height\nMore [{new}] and less [{bad}].\n\nIt was 14 cm.\nSee Figure 2.\n## Methods\n12 pots.\n")
        self.assertEqual(code, 1); self.assertNotIn("SECRET", out)
        self.assertRegex(out, rf"take out:\n  {bad}  withdrawn  \(line 6\)\nmark or review:\n  {new}  not reviewed  \(line 6\)\nfine:\n  {good}  critic-reviewed  \(line 3\)")
        self.assertIn("a number but no id, line 8\n", out)
        for text, code in ((f"## Results\nTaller [{good}].\n", 0), ("## Results\nTaller.\n", 1), ("## Results\nTaller [R-9999].\n", 1),
                           (f"## Results\nTaller [{good} to {good}].\n", 1), (f"## Changes from v1\nRemoved [{bad}].\n## Results\nTaller [{good}].\n", 0),
                           (f"## Results\n### Taller [{bad}]\nYes [{good}].\n", 1)):
            self.assertEqual(self.check_draft(text)[0], code, text)

    def test_numbers_without_an_id_are_found(self):
        """@relation(R-OUT-1, scope=function)"""
        g = self.result("f"); self.add("status", "--id", g, "--status", "critic_accepted"); end = f"\n\nTaller [{g}].\n"
        for text, line in ((f"## Results\nTaller by 20 % [{g}]. Also 35 % heavier.\n", 2), ("# Results\n## Height\nIt was 15 cm." + end, 3), ("# T\n### Results\nIt was 15 cm." + end, 3),
                           ("**Results**\n\nIt was 15 cm." + end, 3), ("Results\n=====\nIt was 15 cm." + end, 3), ("## **Abstract**\nIt was 15 cm." + end, 2), ("## III. Results\nIt was 15 cm." + end, 2),
                           ("## Key results\nIt was 15 cm." + end, 2), ("\\section{Results}\nIt was 15 cm." + end, 2), ("## Results\n### Plants grew 20 % taller" + end, 2), ("## Results\n- It was 15 cm." + end, 2)):
            self.assertIn(f"a number but no id, line {line}\n", self.check_draft(text)[1], text)
        for text in (f"## Results\nTaller by 20 %\nthan before [{g}].\n", f"## Results\nTaller by 20 %. [{g}]\n", "## Results\nSee Figures 2 and 3. See Fig. 2, 3." + end, "## Results\n![Figure 1](figs/fig1.png)" + end,
                     "## Results\n<!-- 14 -->" + end, "## Results\n```\n14\n```" + end, "## Results\nx" + end + "## Methods\n12 pots.\n"):
            self.assertNotIn("a number", self.check_draft(text)[1], text)
        self.assertIn("No section Abstract or Results", self.check_draft(end)[1])

    def test_one_result_in_full(self):
        """@relation(R-REG-10, R-SEE-1, scope=function)"""
        long = "Leaf area is larger. " * 9 + "THE END"
        rid = self.result("f", claim=long); self.add("status", "--id", rid, "--status", "provisional", "--notes", "hoped for")
        self.assertIn(f"cut, in full: --id {rid}", self.query("--text", "leaf")); self.assertNotIn("THE END", self.query("--text", "leaf"))
        full = self.query("--id", rid)
        self.assertIn("THE END", full); self.assertIn("status: provisional", full); self.assertIn("source: ", full); self.assertIn("notes: not shown", full); self.assertNotIn("hoped for", full)
        run = lambda *a: subprocess.run([sys.executable, os.path.join(self.led, "ledger_query.py"), *a], capture_output=True, text=True, env=self.env(), cwd=self.proj)
        other = self.add("result", "--project", "P2", "--claim", "SECRET of P2", "--source", "f", "--exp-ids", "E01").split()[0]
        r = run("--id", f"{rid},{other}")
        self.assertEqual(r.returncode, 1); self.assertIn("THE END", r.stdout); self.assertIn(other, r.stderr); self.assertNotIn("SECRET", r.stdout + r.stderr)
        self.assertEqual(run("--id", ",").returncode, 1); self.assertIn("THE END", run("--id", rid, "--decisions").stdout)
        self.assertEqual(run("--id", other, "--all-projects").returncode, 1)
        self.run_("clean", script="scope.py"); r = run("--id", rid); self.assertEqual(r.returncode, 1); self.assertNotIn("THE END", r.stdout + r.stderr)

    def test_a_decision_in_full_but_no_expectation(self):
        """@relation(R-REG-10, R-REV-4, scope=function)"""
        d = self.add("decision", "--quote", "dried at 70 degrees " * 12 + "THE END", "--effect", "info", "--notes", "SECRET").split()[0]
        hope = self.add("decision", "--quote", "SECRET high light wins", "--effect", "expectation").split()[0]
        self.assertIn(f"cut, in full: --id {d}", self.query("--decisions", "--text", "dried"))
        out = self.query("--id", f"{d},{hope},E01")
        self.assertIn("THE END", out); self.assertIn("not shown", out); self.assertIn("E01", out); self.assertNotIn("SECRET", out)
        self.assertIn("high light wins", self.query("--id", hope, "--with-expectations"))
        self.assertIn("THE END", self.query("--id", d)); self.run_("clean", script="scope.py"); self.assertIn("THE END", self.query("--id", d))

    def test_the_closed_register_names_the_way_to_look(self):
        """@relation(R-SEE-1, scope=function)"""
        out = self.hook("scope_guard.py", tool_name="Bash", tool_input={"command": f"grep R-0001 {self.led}/results.csv"})
        self.assertIn("deny", out); self.assertIn("--id R-0001", out); self.assertNotIn("another project", out)

    def test_a_corrected_draft_needs_the_critic_again(self):
        """@relation(R-OUT-2, scope=function)"""
        rid = self.result("f"); draft = self.file("draft_v1.md", self.proj, text="x"); review = self.file("draft_v1_critic_review.md", self.proj, text="VERDICT: REVISE\nCRITICAL_OPEN: none\n")
        def out(*more):
            r = subprocess.run([sys.executable, os.path.join(self.led, "ledger_add.py"), "output", "--type", "manuscript", "--title", "t", "--file", draft, "--cites", rid, *more],
                               capture_output=True, text=True, env=self.env(), cwd=self.proj)
            self.assertEqual(r.returncode, 0, r.stderr); return r.stderr + self.rows("outputs.csv")[-1]["notes"]
        os.utime(draft, (1000, 1000)); os.utime(review, (2000, 2000))
        self.assertIn("no review", out()); self.assertIn("read the corrected draft again", out("--review", review))
        self.file("draft_v1_critic_review.md", self.proj, text="TEXT_ONLY: yes\nVERDICT: REVISE\nCRITICAL_OPEN: none\n"); self.assertIn("NOT accepted", out("--review", review))
        self.file("draft_v1_critic_review.md", self.proj, text="VERDICT: ACCEPT\nCRITICAL_OPEN: none\n"); os.utime(review, (2000, 2000))
        good = out("--review", review); self.assertIn("critic accepted", good); self.assertNotIn("NOT", good)
        os.utime(draft, (3000, 3000)); self.assertIn("changed after the review", out("--review", review))
        self.assertNotIn("NOT", out("--status", "submitted"))
        with open(review, "wb") as fh:
            fh.write(b"\xff\nVERDICT: REVISE\nCRITICAL_OPEN: none\n")
        self.assertIn("NOT accepted", out("--status", "submitted", "--review", review))
        self.file("draft_v1_critic_review.md", self.proj, text="VERDICT: ACCEPT\nCRITICAL_OPEN: batch check\n", when=4000)
        self.assertIn("still open: batch check", out("--review", review))

    def test_a_new_version_replaces_the_old_one(self):
        """@relation(R-REG-8, scope=function)"""
        bad = self.result("f"); o = self.add("output", "--type", "manuscript", "--title", "my paper", "--file", "reports/m/draft_v1.md", "--cites", bad).split()[0]
        self.add("status", "--id", bad, "--status", "withdrawn"); self.run_(script="ledger_check.py")
        self.assertIn("my paper", self.text(self.led, "OVERVIEW_P1.txt"), "the start card names it, also after a path without the project")
        self.assertIn("unknown output O77", self.add("output", "--type", "manuscript", "--title", "v2", "--file", "x", "--replaces", "O77", ok=False))
        self.add("output", "--type", "manuscript", "--title", "v2", "--file", "reports/m/draft_v2.md", "--replaces", o)
        self.assertIn("outputs at risk=0", self.run_(script="ledger_check.py"))

    def test_installed_versions(self):
        """@relation(R-REG-12, scope=function)"""
        self.config(version_commands=["git --version", "no-such-program --version", "", 5, "a \"b"])
        t = self.text(self.run_(script="env_snapshot.py").strip())
        self.assertIn(sys.version.split()[0], t); self.assertIn("git version", t); self.assertIn("not available: FileNotFoundError", t)

        self.config(version_commands="git --version"); self.assertIn("git version", self.text(self.run_(script="env_snapshot.py").strip()))

    def test_the_scientist_is_greeted(self):
        """@relation(R-SES-5, scope=function)"""
        start = lambda **kw: (self.hook("session_card.py", **dict({"source": "startup"}, **kw)), self.greeting)[1]
        self.assertIn("project P1. No results yet", start()); self.assertIn("other projects are hidden", self.greeting)
        self.result("f", claim="SECRET"); rid = self.result("f", claim="SECRET"); self.add("status", "--id", rid, "--status", "withdrawn")
        self.assertIn("2 results so far, 1 not reviewed, 1 provisional or no longer valid", start()); self.assertNotIn("SECRET", self.greeting)
        self.assertLessEqual(len(self.greeting.splitlines()), 4)
        self.run_("on", script="scope.py"); self.assertIn("findings of all other projects", start(source="resume"))
        self.run_("clean", script="scope.py"); self.assertIn("All earlier results are hidden", start(source="resume"))
        self.assertEqual(start(source="compact"), "", "not in the middle of the work")
        self.assertIn("start Claude in a project folder", start(session_id="home", cwd=self.root))
        self.config(greeting=False); self.assertEqual(start(), "")

    def test_hidden_also_after_cd(self):
        """@relation(R-SEE-1, scope=function)"""
        self.file("findings/F-001/F-001.md", os.path.join(self.root, "P3")); self.file("data/x.csv", os.path.join(self.root, "P3")); self.file("own.csv", self.proj)
        deny = lambda c: '"deny"' in self.hook("scope_guard.py", tool_name="Bash", tool_input={"command": c.replace("~", self.root)})
        for c in ("cd ~/P3 && cat findings/F-001/F-001.md", "cd ../P3; cat findings/F-001/F-001.md", "cd ~ && cat P3/findings/F-001/F-001.md", "cd ~/P3 && ls findings", "cd ~/P3/findings", "cd ~/P3/findings && ls", "cd ~/P3 && grep -r x .", "cd ~/P3\ncat findings/*/*.md"):
            self.assertTrue(deny(c), c)
        for c in ("cd ~/P3 && cat data/x.csv", "cd ~/P3 && find data -name '*.csv'", "cd analysis && ls", "cd ~/P1 && cat own.csv", "cd ~/P1 && grep -r x .", "cd ~/shared_data && ls -R", "cd /tmp && ls"):
            self.assertFalse(deny(c), c)

    def test_words_of_another_language(self):
        """@relation(R-SES-2, scope=function)"""
        say = lambda: self.hook("pi_prompt.py", prompt="la maceta 3 no cuenta")
        self.assertEqual(say(), ""); self.config(cues={"decision": ["no cuenta"]}); self.assertIn("ledger_add.py decision", say())

    def test_notes_files_made_by_commands(self):
        """@relation(R-SES-3, scope=function)"""
        new, old = self.file("new.csv", when=time.time()), self.file("old.csv", when=time.time() - 4000)
        self.hook("captured.py", tool_name="Bash", tool_input={"command": f"python3 x.py {new} {old} {self.w}/not_there.csv"})
        self.assertEqual([r["path"] for r in self.rows("captured.csv")], [new])

    def test_find_data_and_status(self):
        """@relation(R-DATA-8, scope=function)"""
        d = lambda *a, **kw: self.run_(*a, script="data_store.py", **kw)
        self.config(lab_root=self.root)
        d("init"); one, two = self.file("pots.csv", self.proj), self.file("copy.csv", self.proj)
        d("add", one, "--tier", "2", "--origin", "seed company"); d("add", two, "--tier", "3", "--origin", "public list")
        self.assertIn("pots.csv", d("find", "SEED")); self.assertNotIn("copy.csv", d("find", "seed")); self.assertIn("copy.csv", d("find", "--tier", "3"))
        self.assertIn("does not mean that it does not exist", d("find", "zzz"))
        out = d("status")
        self.assertRegex(out, r"tier 2 provider\s+1 files"); self.assertIn("1 file(s) are a second copy", out); self.assertIn("last check: never", out)


class Files(unittest.TestCase):
    def test_switch_the_hooks_off_and_on(self):
        """@relation(R-SET-4, scope=function)"""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w") as fh:
                json.dump({"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}, fh)
            env = dict(os.environ, CLAUDE_CONFIG_DIR=d, LEDGER_DIR=os.path.join(d, "ledger")); os.makedirs(env["LEDGER_DIR"])
            seen = []
            for a in (["--on"], [], ["--on"]):
                subprocess.run([sys.executable, os.path.join(REPO, "ledger", "hooks_off.py"), *a], check=True, capture_output=True, env=env)
                with open(p) as fh:
                    s = json.load(fh)
                self.assertIn("echo mine", str(s)); self.assertEqual(s["model"], "opus"); seen.append("store_guard.py" in str(s))
            self.assertEqual(seen, [True, False, True])

    def test_only_the_standard_library(self):
        """@relation(R-QUA-4, scope=function)"""
        known = getattr(sys, "stdlib_module_names", None)
        if not known:
            self.skipTest("Python 3.9 has no list of its own modules")
        files = glob.glob(os.path.join(REPO, "ledger", "**", "*.py"), recursive=True) + glob.glob(os.path.join(REPO, "demo", "*.py"))
        own = {os.path.basename(f)[:-3] for f in files}; self.assertGreater(len(files), 15)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                for n in ast.walk(ast.parse(fh.read())):
                    for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) else []:
                        self.assertIn(m.split(".")[0], known | own, f)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
