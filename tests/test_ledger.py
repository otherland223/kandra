"""Unit tests for the lab ledger (run: python3 -m unittest tests/test_ledger.py from the repository folder)."""
import csv, json, os, re, shutil, subprocess, sys, tempfile, unittest

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LED = os.path.join(SYS, "ledger")


def run(args, ledger, env_extra=None, stdin=None):
    env = dict(os.environ, LEDGER_DIR=ledger, **(env_extra or {}))
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=env, input=stdin, cwd=LED)


class Ledger(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        shutil.copy(os.path.join(LED, "config.json"), self.d)
        self.add("experiment", "--title", "pots", "--raw-path", "raw")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def rows(self, name):
        return list(csv.DictReader(open(os.path.join(self.d, name), encoding="utf-8")))

    def add(self, *a):
        if "critic_accepted" in a:
            p = os.path.join(self.d, "review.md")
            open(p, "w").write("VERDICT: ACCEPT\nCRITICAL_OPEN: none\n")
            a += ("--review", p)
        return run(["ledger_add.py"] + list(a), self.d)

    def test_no_source_and_status_copy(self):
        """@relation(R-REG-1, scope=function)"""
        self.assertIn("no-source", self.add("result", "--project", "P", "--claim", "x").stdout)
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f.csv", "--exp-ids", "E01", "--script", "/s.py").stdout.split()[0]
        out = self.add("status", "--id", rid, "--status", "critic_accepted", "--critical-open", "batch check").stdout
        self.assertIn("provisional", out)
        last = [r for r in self.rows("results.csv") if r["result_id"] == rid][-1]
        self.assertEqual((last["script_path"], last["exp_ids"]), ("/s.py", "E01"))   # status rows copy columns

    def test_grouping_gate(self):
        """@relation(R-REG-5, scope=function)"""
        rid = self.add("result", "--project", "P", "--claim", "g", "--source", "f", "--exp-ids", "E01", "--grouping").stdout
        self.assertIn("R-", rid)
        self.assertEqual(self.rows("results.csv")[-1]["status"], "provisional")
        did = self.add("decision", "--quote", "groups are north and south only", "--effect", "definition").stdout.strip()
        self.add("result", "--project", "P", "--claim", "g2", "--source", "f", "--exp-ids", "E01", "--grouping", "--definition-id", did)
        self.assertEqual(self.rows("results.csv")[-1]["status"], "loose")

    def test_reviewed_needs_a_review(self):
        """@relation(R-REV-1, scope=function)"""
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        p = os.path.join(self.d, "r.md")
        s = lambda *a: run(["ledger_add.py", "status", "--id", rid, "--status", "critic_accepted", *a], self.d)
        self.assertIn("needs --review", s().stderr); self.assertIn("cannot be read", s("--review", p).stderr)
        for text, ok in (("VERDICT: REJECT\nCRITICAL_OPEN: none", 0), ("VERDICT: ACCEPT\n" + "more\n" * 9, 0), ("TEXT_ONLY: no\nVERDICT: REVISE\nCRITICAL_OPEN: none", 0), ("VERDICT: ACCEPT\nround 2:\nVERDICT: REJECT", 0),
                         ("TEXT_ONLY: yes\nVERDICT: REVISE\nCRITICAL_OPEN: none", 1), ("VERDICT: ACCEPT\nCRITICAL_OPEN: none\n", 1)):
            open(p, "w").write(text)
            self.assertEqual(s("--review", p).returncode == 0, bool(ok), text)
        self.assertEqual(s().returncode, 0)                                     # known from then on
        self.assertEqual(self.rows("results.csv")[-1]["review_path"], p)

    def test_what_the_review_says_counts(self):
        """@relation(R-REV-1, R-REV-2, scope=function)"""
        p = os.path.join(self.d, "r.md"); w = lambda t: open(p, "w").write(t)
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        s = lambda st, *a: run(["ledger_add.py", "status", "--id", rid, "--status", st, "--review", p, *a], self.d)
        w("VERDICT: ACCEPT\nCRITICAL_OPEN: again without bench 2\n"); self.assertIn("provisional", s("critic_accepted").stdout)
        self.assertEqual(self.rows("results.csv")[-1]["critical_open"], "again without bench 2")
        self.assertNotEqual(s("rejected").returncode, 0)
        w("VERDICT: REJECT\nCRITICAL_OPEN: none\n"); self.assertEqual(s("rejected").returncode, 0)
        r = run(["ledger_add.py", "status", "--id", rid, "--status", "critic_accepted"], self.d); self.assertNotEqual(r.returncode, 0, "the stored review is a rejection")

    def test_no_source_stays_no_source(self):
        """@relation(R-REG-1, scope=function)"""
        for more in ([], ["--source", "f"], ["--exp-ids", "E01"], ["--status", "provisional"]):
            rid = self.add("result", "--project", "P", "--claim", "x", *more).stdout.split()[0]
            for _ in range(2):                             # the second time is not a way around it
                self.assertIn("provisional", self.add("status", "--id", rid, "--status", "critic_accepted").stdout, more)

    def test_a_cleared_check_stays_cleared(self):
        """@relation(R-REV-2, scope=function)"""
        p = os.path.join(self.d, "r.md")
        with open(p, "w") as fh:
            fh.write("VERDICT: ACCEPT\nCRITICAL_OPEN: again without bench 2\n")
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        s = lambda *a: run(["ledger_add.py", "status", "--id", rid, "--status", "critic_accepted", *a], self.d).stdout
        self.assertIn("provisional", s("--review", p)); self.assertIn("provisional", s("--doc", "x.md"))
        self.assertIn("critic_accepted", s("--clear-critical")); self.assertIn("critic_accepted", s("--doc", "x.md"))

    def test_definition_and_review_in_one_step(self):
        """@relation(R-REG-5, scope=function)"""
        did = self.add("decision", "--quote", "tall is over 20", "--effect", "definition").stdout.strip()
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01", "--grouping").stdout.split()[0]
        self.assertIn("critic_accepted", self.add("status", "--id", rid, "--status", "critic_accepted", "--definition-id", did).stdout)

    def test_unknown_links_are_refused(self):
        """@relation(R-REG-6, scope=function)"""
        base = ["result", "--project", "P", "--claim", "y", "--source", "f"]
        for a in ([*base, "--exp-ids", "E99"], [*base, "--exp-ids", "E01", "--builds-on", "R-9999"], [*base, "--exp-ids", "E01", "--contradicts", "P:F-9"],
                  [*base, "--exp-ids", "E01", "--criterion", "D-no"], ["output", "--type", "talk", "--title", "t", "--file", "f", "--cites", "R-7777"]):
            r = self.add(*a); self.assertNotEqual(r.returncode, 0, a); self.assertIn("Nothing was written", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "results.csv")) or os.path.exists(os.path.join(self.d, "outputs.csv")))

    def test_change_an_experiment(self):
        """@relation(R-REG-6, scope=function)"""
        with open(os.path.join(self.d, "experiments.csv")) as fh:
            self.assertEqual(len(fh.readlines()), 2)
        self.add("experiment", "--id", "E01", "--title", "new", "--notes", "important", "--sample-sheet-state", "PI-confirmed")
        r = self.rows("experiments.csv")[-1]
        self.assertEqual((r["title"], r["notes"], r["sample_sheet_state"], r["raw_path"], r["validity"]), ("new", "important", "PI-confirmed", "raw", "valid"))
        self.assertNotEqual(self.add("experiment", "--id", "E01", "--validity", "void", "--decision", "D-no").returncode, 0)

    def test_no_way_around_the_review(self):
        """@relation(R-REV-1, scope=function)"""
        r = run(["ledger_add.py", "result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01", "--status", "critic_accepted"], self.d)
        self.assertNotEqual(r.returncode, 0)
        rid = self.result(); self.add("status", "--id", rid, "--status", "rejected")
        r = run(["ledger_add.py", "status", "--id", rid, "--status", "critic_accepted"], self.d)
        self.assertIn("needs --review", r.stderr)

    def status_of(self, rid):
        sys.path.insert(0, LED)
        import ledger_check as K
        return K.compute(self.d, self.d)[rid]["effective_status"]

    def result(self, *a):
        rid = self.add("result", "--project", "P", "--claim", "y", "--source", "f", "--exp-ids", "E01", *a).stdout.split()[0]
        self.add("status", "--id", rid, "--status", "critic_accepted")
        return rid

    def test_replaced_definition_makes_provisional(self):
        """@relation(R-REG-5, scope=function)"""
        d = self.add("decision", "--quote", "north and south", "--effect", "definition").stdout.strip()
        rid = self.result("--grouping", "--definition-id", d)
        self.assertEqual(self.status_of(rid), "critic_accepted")
        self.add("decision", "--quote", "north, south, east", "--effect", "definition", "--replaces", d)
        self.assertEqual(self.status_of(rid), "provisional")

    def test_long_chain_in_any_order(self):
        """@relation(R-REG-3, scope=function)"""
        ids = [self.result() for _ in range(10)]
        for a, b in zip(ids, ids[1:]):
            self.add("status", "--id", a, "--status", "critic_accepted", "--builds-on", b)
        self.add("decision", "--quote", "out", "--effect", "withdrawn", "--applies-to", ids[-1])
        self.assertEqual({self.status_of(i) for i in ids[:-1]}, {"provisional"})

    def test_void_experiment_and_empty_decision(self):
        """@relation(R-REG-4, scope=function)"""
        self.add("experiment", "--id", "E01", "--caveats", "lamp"); rid = self.result()
        self.assertEqual(self.add("experiment", "--id", "E01", "--validity", "void").returncode, 0)
        self.assertEqual(self.status_of(rid), "withdrawn"); self.assertEqual(self.rows("experiments.csv")[-1]["caveats"], "lamp")
        self.assertIn("no status changes", self.add("decision", "--quote", "x", "--effect", "excluded", "--affects-samples", "s1").stderr)

    def test_unknown_ids_are_refused(self):
        """@relation(R-REG-6, scope=function)"""
        for a in (("--applies-to", "R-9999"), ("--replaces", "D-1")):
            r = self.add("decision", "--quote", "x", "--effect", "withdrawn", *a)
            self.assertNotEqual(r.returncode, 0); self.assertIn("not in the register", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "decisions.csv")))

    def test_comma_in_a_script_name(self):
        """@relation(R-REG-4, scope=function)"""
        p = os.path.join(self.d, "fit, v2.py"); open(p, "w").close()
        self.assertEqual(self.status_of(self.result("--script", p)), "critic_accepted")

    def test_excel_damaged_header_aborts(self):
        """@relation(R-REG-7, scope=function)"""
        self.add("decision", "--quote", "first", "--effect", "info")
        p = os.path.join(self.d, "decisions.csv")
        txt = open(p, encoding="utf-8").read().replace(",", ";")
        open(p, "w", encoding="utf-8").write(txt)
        r = self.add("decision", "--quote", "q", "--effect", "info")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Excel", r.stderr + r.stdout)
        self.assertEqual(open(p, encoding="utf-8").read(), txt)            # nothing written

    def test_status_order_and_decisions(self):
        """@relation(R-REG-2, R-REG-4, scope=function)"""
        sys.path.insert(0, LED)
        import schema as S
        self.assertEqual(S.worse("provisional", "withdrawn"), "withdrawn")
        self.assertEqual(S.worse("critic_accepted", "broken-link"), "broken-link")
        self.assertTrue(S.at_risk("provisional")); self.assertFalse(S.at_risk("critic_accepted"))
        rid = self.add("result", "--project", "P", "--claim", "batch 3 thing", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        self.add("decision", "--quote", "batch 3 is not valid", "--effect", "excluded", "--applies-to", rid)
        run(["ledger_check.py", "--ledger", self.d, "--home", self.d], self.d)
        stale = open(os.path.join(self.d, "STALE.md"), encoding="utf-8").read()
        self.assertRegex(stale, r"## withdrawn \(1\)[\s\S]*batch 3 thing")
        self.assertLessEqual(len(open(os.path.join(self.d, "OVERVIEW.txt")).read().splitlines()), 8)

    def test_replaced_decision_and_definition_gate(self):
        """@relation(R-REG-2, R-REG-5, scope=function)"""
        rid = self.add("result", "--project", "P", "--claim", "c", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        did = self.add("decision", "--quote", "exclude it", "--effect", "excluded", "--applies-to", rid).stdout.strip()
        self.add("decision", "--quote", "no, keep it", "--effect", "info", "--replaces", did)
        run(["ledger_check.py", "--ledger", self.d, "--home", self.d], self.d)
        self.assertNotIn("## withdrawn", open(os.path.join(self.d, "STALE.md"), encoding="utf-8").read())
        r = self.add("status", "--id", rid, "--status", "critic_accepted", "--definition-id", "D-bogus")
        self.assertNotEqual(r.returncode, 0)
        d1 = self.add("decision", "--quote", "north vs south strict list || the scientist's reply: yes", "--effect", "definition").stdout.strip()
        self.add("result", "--project", "P", "--claim", "g", "--source", "f", "--exp-ids", "E01", "--grouping", "--definition-id", d1)
        self.assertEqual(self.rows("results.csv")[-1]["status"], "loose")
        self.add("decision", "--quote", "new groups", "--effect", "definition", "--replaces", d1)
        self.add("result", "--project", "P", "--claim", "g2", "--source", "f", "--exp-ids", "E01", "--grouping", "--definition-id", d1)
        self.assertEqual(self.rows("results.csv")[-1]["status"], "provisional")

    def test_query_hides_expectations_and_lists_dependents(self):
        """@relation(R-REV-4, R-REG-10, scope=function)"""
        self.add("decision", "--quote", "zz-test expectation: only group K wins", "--effect", "expectation")
        q = lambda *x: run(["ledger_query.py"] + list(x), self.d).stdout
        self.assertNotIn("zz-test expectation", q("--decisions", "--project", ""))
        self.assertIn("zz-test expectation", q("--decisions", "--with-expectations"))
        a = self.add("result", "--project", "P", "--claim", "A", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        self.add("result", "--project", "P", "--claim", "B", "--source", "f", "--exp-ids", "E01", "--builds-on", a)
        out = run(["ledger_query.py", "--project", "P", "--builds-on", a], self.d, {"LEDGER_HOME_ROOT": self.d}).stdout
        self.assertIn("| B", out.replace("not reviewed | B", "| B"))

    def test_new_finding_ids_resolve_and_rejected_propagates(self):
        """@relation(R-REG-2, R-REG-3, scope=function)"""
        home = os.path.join(self.d, "home")
        doc = os.path.join(home, "P", "findings", "F-007_x", "F-007.md")
        a = self.add("result", "--project", "P", "--claim", "A", "--source", "f", "--exp-ids", "E01", "--doc", doc).stdout.split()[0]
        b = self.add("result", "--project", "P", "--claim", "B", "--source", "f", "--exp-ids", "E01", "--builds-on", "P:F-007").stdout.split()[0]
        c = self.add("result", "--project", "P", "--claim", "C", "--source", "f", "--exp-ids", "E01", "--builds-on", "P:F-007").stdout.split()[0]
        p = os.path.join(self.d, "results.csv")            # as in a register that was written before ids were checked
        with open(p, newline="", encoding="utf-8") as fh:
            lines = fh.read().split("\r\n")
        with open(p, "w", newline="", encoding="utf-8") as fh:
            fh.write("\r\n".join(l.replace("P:F-007", "P:F-999") if l.startswith(c) else l for l in lines))
        self.add("decision", "--quote", "F-007 is wrong", "--effect", "withdrawn", "--applies-to", "P:F-007")
        sys.path.insert(0, LED)
        os.environ["LEDGER_DIR"] = self.d
        import importlib, ledger_check as K
        importlib.reload(K)
        eff = K.compute(home, self.d)
        self.assertEqual(eff[a]["effective_status"], "withdrawn")
        self.assertEqual(eff[b]["effective_status"], "provisional")
        self.assertTrue(any("not in the register" in f for f in eff[c]["flags"]))
        d = self.add("result", "--project", "P", "--claim", "D", "--source", "f", "--exp-ids", "E01").stdout.split()[0]
        e = self.add("result", "--project", "P", "--claim", "E", "--source", "f", "--exp-ids", "E01", "--builds-on", d).stdout.split()[0]
        self.add("status", "--id", d, "--status", "rejected")
        eff = K.compute(home, self.d)
        self.assertEqual(eff[e]["effective_status"], "provisional")
        self.assertTrue(self.rows("decisions.csv")[-1].get("scope") is not None)

    def test_criterion_phrased_by_result_flagged(self):
        """@relation(R-REV-4, scope=function)"""
        sys.path.insert(0, LED)
        import ledger_check as K
        ds = [{"decision_id": "D-1", "quote": "the cut-off should give only the tall pots", "effect": "info"},
              {"decision_id": "D-2", "quote": "the filter should give only X", "effect": "expectation"},
              {"decision_id": "D-3", "quote": "use p < 0.05 after BH", "effect": "definition"}]
        self.assertEqual([d["decision_id"] for d in K.result_phrased(ds)], ["D-1"])

    def test_allow_rules_never_unhide(self):
        """@relation(R-SEE-2, scope=function)"""
        sys.path.insert(0, LED)
        import settings_merge as M
        self.assertFalse([r for r in M.ALLOW if "scope.py:*" in r or "scope.py on" in r])

    def test_settings_merge_aborts_on_bad_input(self):
        """@relation(R-SET-1, R-SET-2, scope=function)"""
        cfg = tempfile.mkdtemp(dir=self.d)
        open(os.path.join(cfg, "settings.json"), "w").write("{not json")
        r = run(["settings_merge.py", "add"], self.d, {"CLAUDE_CONFIG_DIR": cfg})
        self.assertNotEqual(r.returncode, 0); self.assertIn("not valid JSON", r.stderr + r.stdout)
        open(os.path.join(cfg, "settings.json"), "w").write('{"disableAllHooks": true}')
        r = run(["settings_merge.py", "add"], self.d, {"CLAUDE_CONFIG_DIR": cfg})
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(json.load(open(os.path.join(cfg, "settings.json"))), {"disableAllHooks": True})


class Lint(unittest.TestCase):
    def test_every_agent_reads_the_subject_and_the_standards(self):
        """@relation(R-AI-6, scope=function)"""
        d = os.path.join(SYS, "claude", "agents"); self.assertEqual(len(os.listdir(d)), 6)
        for f in os.listdir(d):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                t = fh.read()
            self.assertIn("FIELD.md", t, f); self.assertIn("STANDARDS.md", t, f)

    def test_agents_and_skills(self):
        """@relation(R-AI-5, scope=function)"""
        for f in [x for x in os.listdir(os.path.join(SYS, "claude", "agents")) if x.startswith("lab-")]:
            t = open(os.path.join(SYS, "claude", "agents", f), encoding="utf-8").read()
            fm = t.split("---")[1]
            self.assertIn(f"name: {f[:-3]}\n", fm, f)
            self.assertRegex(fm, r"model: (opus|sonnet|haiku|inherit)\n", f)
            self.assertNotIn("Agent", fm, f"{f} must not start other agents")
        for sk in ("research-question", "focused-question", "write-up"):
            t = open(os.path.join(SYS, "claude", "skills", sk, "SKILL.md"), encoding="utf-8").read()
            self.assertIn(f"name: {sk}\n", t)
            body = re.sub(r"lab-\w+", "", t.split("---", 2)[2])
            self.assertFalse(re.search(r"\b(subagent_type|agent)\s+(analyst|critic|documenter)\b", body), sk)
        block = open(os.path.join(SYS, "claude", "CLAUDE-block.md"), encoding="utf-8").read()
        self.assertTrue(block.startswith("<!-- KANDRA BEGIN -->") and block.strip().endswith("<!-- KANDRA END -->"))


if __name__ == "__main__":
    unittest.main()
