"""The data store and its guard, in a temporary home folder. Run: python3 tests/test_data_store.py"""
import csv, json, os, shutil, subprocess, sys, tempfile, unittest

LED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ledger")


class Store(unittest.TestCase):
    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp())
        self.ledger = os.path.join(self.home, "ledger")
        os.makedirs(self.ledger); os.makedirs(os.path.join(self.home, "plants/data"))
        with open(os.path.join(self.ledger, "config.json"), "w") as fh:
            json.dump({"lab_root": self.home}, fh)
        self.raw = self.write("plants/data/pots.csv", "pot,area\n1,20\n")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def write(self, name, text):
        p = os.path.join(self.home, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(text)
        return p

    def run_(self, script, *a, stdin=None):
        return subprocess.run([sys.executable, os.path.join(LED, script), *a], capture_output=True, text=True, input=stdin, cwd=self.home,
                              env=dict(os.environ, LEDGER_DIR=self.ledger, HOME=self.home))

    def ok(self, script, *a):
        r = self.run_(script, *a)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def add(self, *a):
        return self.run_("data_store.py", "add", self.raw, "--origin", "bench 1", *a)

    def catalogue(self):
        p = os.path.join(self.ledger, "CATALOGUE.csv")
        return list(csv.DictReader(open(p))) if os.path.exists(p) else []

    def result(self):
        self.ok("ledger_add.py", "experiment", "--title", "pots", "--raw-path", "x")
        rid = self.ok("ledger_add.py", "result", "--project", "plants", "--claim", "larger", "--source", self.raw, "--exp-ids", "E01").split()[0]
        self.ok("ledger_add.py", "status", "--id", rid, "--status", "critic_accepted", "--review", self.write("review.md", "VERDICT: ACCEPT\nCRITICAL_OPEN: none\n"))
        return rid

    def damage(self, p):
        os.chmod(p, 0o644)
        with open(p, "a") as fh:
            fh.write("2,99\n")

    def test_copy_is_read_only_and_original_stays(self):
        """@relation(R-DATA-1, R-DATA-2, scope=function)"""
        self.assertEqual(self.add("--tier", "1").returncode, 0)
        p = os.path.join(self.home, "shared_data/raw/pots/pots.csv")
        self.assertEqual(open(p).read(), open(self.raw).read())
        self.assertEqual(os.stat(p).st_mode & 0o222, 0)

    def test_a_changed_file_reaches_the_results(self):
        """@relation(R-DATA-3, scope=function)"""
        self.result()
        self.add("--tier", "2", "--exp-id", "E01")
        self.ok("data_store.py", "check"); self.ok("ledger_check.py")
        self.assertIn("critic-reviewed", self.ok("ledger_query.py"))
        p = os.path.join(self.home, "shared_data/provider/pots/pots.csv")
        self.damage(p)
        self.assertEqual(self.run_("data_store.py", "check").returncode, 1)
        self.ok("ledger_check.py")
        out = self.ok("ledger_query.py")
        self.assertIn("provisional", out); self.assertIn("data file changed: pots.csv", out)
        self.assertIn("data file changed", self.ok("ledger_check.py", "--brief"))
        shutil.copyfile(self.raw, p)                     # repaired: the results count again
        self.ok("data_store.py", "check"); self.ok("ledger_check.py")
        self.assertIn("critic-reviewed", self.ok("ledger_query.py"))
        os.remove(p)
        self.assertIn("missing", self.run_("data_store.py", "check", "--quick").stdout)

    def test_quick_check_keeps_what_a_full_check_found(self):
        """@relation(R-DATA-3, scope=function)"""
        self.add("--tier", "1")
        p = os.path.join(self.home, "shared_data/raw/pots/pots.csv"); t = os.stat(p).st_mtime
        os.chmod(p, 0o644)
        with open(p, "w") as fh:
            fh.write("pot,area\n1,99\n")                 # same size, same time
        os.utime(p, (t, t))
        self.ok("data_store.py", "check", "--quick")
        self.assertEqual(self.run_("data_store.py", "check").returncode, 1)
        self.assertEqual(self.run_("data_store.py", "check", "--quick").returncode, 1)
        os.rename(p, p + "x"); self.assertIn("missing", self.run_("data_store.py", "check", "--quick").stdout); os.rename(p + "x", p)      # a disk was away
        self.assertIn("changed", self.run_("data_store.py", "check", "--quick").stdout)
        os.rename(p, p + "x"); self.assertIn("missing", self.run_("data_store.py", "check").stdout); os.rename(p + "x", p)      # and with a full check
        self.assertIn("changed", self.run_("data_store.py", "check", "--quick").stdout)

    def test_other_content_needs_a_decision(self):
        """@relation(R-DATA-4, scope=function)"""
        self.add("--tier", "1")
        self.damage(self.raw)
        self.assertIn("registered with other content", self.add("--tier", "1").stderr)
        self.assertEqual(len(self.catalogue()), 1)
        self.assertNotEqual(self.add("--tier", "1", "--decision", "D-1").returncode, 0)
        did = self.ok("ledger_add.py", "decision", "--quote", "use the corrected table", "--effect", "corrected").strip().split()[0]
        r = self.add("--tier", "1", "--decision", did)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.ok("data_store.py", "check")

    def test_move_only_for_public_data(self):
        """@relation(R-DATA-4, scope=function)"""
        self.assertNotEqual(self.add("--tier", "1", "--move").returncode, 0)
        self.assertNotEqual(self.add("--tier", "2", "--move").returncode, 0)
        self.assertTrue(os.path.exists(self.raw))
        self.assertEqual(self.add("--tier", "3", "--move").returncode, 0)
        self.assertFalse(os.path.exists(self.raw))

    def test_backup_keeps_the_good_copy(self):
        """@relation(R-DATA-6, scope=function)"""
        self.add("--tier", "2")
        disk = os.path.join(self.home, "disk"); os.makedirs(disk)
        self.assertIn("1 file(s) copied", self.ok("data_store.py", "backup", disk))
        kept = os.path.join(disk, "files/shared_data/provider/pots/pots.csv")
        good = open(kept).read()
        self.damage(os.path.join(self.home, "shared_data/provider/pots/pots.csv"))
        self.ok("data_store.py", "backup", disk)          # the copy on the disk is still the registered content
        self.assertEqual(open(kept).read(), good)
        os.remove(kept)
        r = self.run_("data_store.py", "backup", disk)
        self.assertEqual(r.returncode, 1); self.assertIn("NOT copied", r.stdout); self.assertFalse(os.path.exists(kept))
        self.assertNotEqual(self.run_("data_store.py", "backup", os.path.join(self.home, "no_disk")).returncode, 0)

    def test_public_data_is_not_in_the_backup_by_default(self):
        """@relation(R-DATA-1, R-DATA-6, scope=function)"""
        self.add("--tier", "3")
        disk = os.path.join(self.home, "disk"); os.makedirs(disk)
        self.assertIn("0 file(s) copied", self.ok("data_store.py", "backup", disk))
        self.assertIn("1 file(s) copied", self.ok("data_store.py", "backup", disk, "--tiers", "1,2,3"))

    def refused(self, tool, **ti):
        r = self.run_("hooks/store_guard.py", stdin=json.dumps({"tool_name": tool, "cwd": os.path.join(self.home, "plants"), "tool_input": ti, "session_id": "t"}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return '"deny"' in r.stdout

    def test_guard(self):
        """@relation(R-DATA-7, scope=function)"""
        self.ok("data_store.py", "init")
        self.ok("data_store.py", "add", self.raw, "--tier", "1", "--origin", "x", "--in-place")
        self.guard_cases()

    def test_guard_for_files_that_stay_in_the_project(self):
        """@relation(R-DATA-7, scope=function)"""
        self.assertEqual(self.add("--tier", "1", "--in-place").returncode, 0)
        ask = lambda c: "deny" in self.run_("hooks/store_guard.py", stdin=json.dumps({"tool_name": "Bash", "cwd": os.path.join(self.home, "plants"), "tool_input": {"command": c}})).stdout
        for c in ("find . -name '*.pyc' -delete", "find . -name __pycache__ -exec rm -rf {} +", "find . -name '*.log' -delete", "rm data/other.csv"):
            self.assertFalse(ask(c), c)
        for c in ("find . -name '*.csv' -delete", "find . -type f -delete", "git clean -fdx", "git checkout -- data/pots.csv", "git restore data", "rm data/pots.csv"):
            self.assertTrue(ask(c), c)

    def test_a_file_that_cannot_be_read(self):
        """@relation(R-DATA-3, scope=function)"""
        self.add("--tier", "1"); p = os.path.join(self.home, "shared_data/raw/pots/pots.csv"); os.chmod(p, 0)
        for a in ([], ["--quick"], ["--quick"]):
            r = self.run_("data_store.py", "check", *a); self.assertIn("not readable", r.stdout); self.assertEqual(r.returncode, 1)
        os.chmod(p, 0o444); self.assertEqual(self.run_("data_store.py", "check").returncode, 0); self.assertEqual(self.run_("data_store.py", "check", "--quick").returncode, 0)

    def test_guard_when_the_store_is_a_link(self):
        """@relation(R-DATA-7, scope=function)"""
        disk = os.path.join(self.home, "disk"); os.makedirs(disk); os.symlink(disk, os.path.join(self.home, "shared_data"))
        self.ok("data_store.py", "init"); loose = self.write("disk/raw/loose.csv", "1")
        self.ok("data_store.py", "add", loose, "--tier", "1", "--origin", "x", "--in-place")
        self.assertEqual(self.catalogue()[0]["path"], "shared_data/raw/loose.csv"); self.ok("data_store.py", "check")
        self.ok("data_store.py", "add", self.raw, "--tier", "1", "--origin", "x", "--in-place")
        self.guard_cases()

    def guard_cases(self):
        s = self.write("shared_data/raw/pots/a.csv", "1")
        d = os.path.dirname(s)
        for cmd in (f"rm {s}", "rm -rf ~/shared_data", "rm -rf $HOME/shared_data/raw", f"echo 1 > {s}", f"cat x >> {s}", f"ls && mv {s} b", f"cp b {s}",
                    f"sed -i s/1/2/ {s}", f"sudo chmod 644 {s}", "rm data/pots.csv", "rm -r data", f"find {self.home}/shared_data/raw -delete",
                    "rm -rf ~/shared_data/*", "rm -rf ~/shared_data/r*", "cd ~/shared_data/raw/pots && rm -f a.csv", f"gzip {s}",
                    'find ~/shared_data/raw -name "*.csv" -exec rm {} +', "find ~/shared_data/raw | xargs rm -f", "(rm -rf ~/shared_data/raw)", f"if true; then rm {s}; fi",
                    f'for f in {d}/*.csv; do rm "$f"; done', f"sleep 1 & rm {s}", f"sudo -n rm {s}", f"env rm {s}", 'bash -c "rm -rf ~/shared_data/raw"',
                    "rsync -a --delete empty/ ~/shared_data/", f"cp -t {d} new.csv", f"dd if=x of={s}", f"curl -o {s} http://x", f"perl -pi -e s/1/2/ {s}",
                    f"echo x >| {s}", 'find ~/shared_data -type f | while read -r x; do rm "$x"; done', f"echo `rm {s}`", f"echo $(rm {s})", "unzip -o x.zip -d ~/shared_data/raw", f"sort -o {s} x", f"echo x &> {s}", f"ls # note\nrm {s}", f"X={s}; rm $X", "rm -rf ~", f"touch {s}", f"rm -f {s} # don't need it", f"OUT=${{OUT:-res}}; mkdir -p $OUT; rm {s}", "PATH=$PATH:~/bin; echo $PATH; rm -rf ~/shared_data/raw",
                    "for f in $(ls ~/shared_data/raw/*); do rm -r $f; done", "rm $(find ~/shared_data/raw -name '*.csv')", "F=$(ls ~/shared_data/raw/*); rm -r $F", "rm -rf ~/{shared_data,old}", "cd ~/shared_data/raw && ls | xargs rm -r", "cd ~/shared_data/raw && unzip x.zip", "cd ~/shared_data/raw && tar xf x.tar", "cd ~/shared_data/raw && wget https://example.org/x", f"curl --output={s} https://example.org/x", "git -C ~/shared_data clean -fdx", "rm -r ~/shared_data/{raw,provider}/x", "pushd ~/shared_data/raw; rm -rf *", "rsync -a --remove-source-files ~/shared_data/raw/ out/", "find ~/shared_data -type f -exec sh -c 'rm \"$1\"' _ {} \\;",
                    f"rm -f \\\n  {s}", "export D=~/shared_data; rm -rf $D/raw", f"bash -xc 'rm {s}'", f"bash <<'EOF'\nrm {s}\nEOF", f'echo "$(rm {s})"', "rm -rf ~/disk" if os.path.isdir(self.home + "/disk") else f"rm {s}"):
            self.assertTrue(self.refused("Bash", command=cmd), cmd)
        for cmd in (f"cat {s}", f"cp {s} data/clean.csv", f"head {s} > data/x.csv 2>&1", "rm data/other.csv", f"sed -n 1p {s}", f"ls {s} 2>/dev/null",
                    "python3 ~/ledger/data_store.py add b.csv --tier 1 --origin x", "echo 'unfinished", f"rm -rf plots # not {s}", f"touch -r {s} marker", f"ln -s {s}",
                    f'git commit -m "one\nrm {s}"', f"cat > note.md <<EOF\nrm {s}\nEOF\nls", "chmod 700 ~", f"find {d} -name x", f"tar czf b.tgz {d}", "rm -rf analysis", f"gunzip -c {s} | head", f"gzip -dc {s}", f"gzip -t {s}", f"xz -dc {s}", f'grep -c ">" {s}', "cd ~/shared_data/raw && ls -la 2>&1 | head", "find ~/shared_data/raw -name '*.gz' -exec gunzip -c {} +", "find ~/shared_data/raw -exec gzip -t {} \\;", "find ~/shared_data/raw -type f -exec sh -c 'wc -l \"$1\"' _ {} \\;",
                    "cd ~/shared_data/raw && ls && cd - && rm out.txt", f"cat {s} | while read x; do touch $x.done; done", f"cp {s} $(mktemp -d)", f"cp {s} {s} $(mktemp -d)", f"cat > clean.sh <<'EOF'\nrm {s}\nEOF", "N=$(ls ~/shared_data/raw | wc -l); echo $N", "echo $((1+2)); rm a.csv", "rm -rf out/{a,b}", "unzip x.zip", "tar xf x.tar", "wget https://example.org/x", "git clean -n", "git status", "cd ~/shared_data/raw && unzip -l x.zip",
                    f"(cd {d} && ls); rm a.csv", f"perl -Mstrict -ne 'print' {s}", f"grep 'a > b' {s}", f"git commit -m \"$(cat <<'EOF'\nrm {s}\nEOF\n)\""):
            self.assertFalse(self.refused("Bash", command=cmd), cmd)
        self.assertTrue(self.refused("Write", file_path=s)); self.assertTrue(self.refused("Edit", file_path=self.raw))
        self.assertFalse(self.refused("Write", file_path=self.home + "/plants/analysis/a.py"))

    # ---- faults that a review found, each with the way it was proved
    def test_second_experiment_keeps_the_first(self):
        """@relation(R-DATA-5, scope=function)"""
        self.result(); self.add("--tier", "1", "--exp-id", "E01")
        self.ok("ledger_add.py", "experiment", "--title", "again", "--raw-path", "x")
        self.add("--tier", "1", "--exp-id", "E02"); self.add("--tier", "1")
        self.assertEqual(self.catalogue()[-1]["exp_id"], "E01;E02")
        self.damage(os.path.join(self.home, "shared_data/raw/pots/pots.csv")); self.run_("data_store.py", "check")
        self.assertIn("provisional", self.ok("ledger_query.py"))                 # without a separate ledger_check

    def test_a_replaced_file_is_kept(self):
        """@relation(R-DATA-4, scope=function)"""
        self.add("--tier", "1"); old = open(self.raw).read(); self.damage(self.raw)
        other = self.ok("ledger_add.py", "decision", "--quote", "use blue", "--effect", "info").strip()
        self.assertIn("not a valid decision", self.add("--tier", "1", "--decision", other).stderr)
        did = self.ok("ledger_add.py", "decision", "--quote", "typing error in the table", "--effect", "corrected").strip()
        self.assertEqual(self.add("--tier", "1", "--decision", did).returncode, 0)
        d = os.path.join(self.home, "shared_data/replaced/raw/pots")
        self.assertEqual(open(os.path.join(d, os.listdir(d)[0])).read(), old)
        self.assertIn("99", open(os.path.join(self.home, "shared_data/raw/pots/pots.csv")).read())

    def test_results_of_a_replaced_file(self):
        """@relation(R-DATA-4, scope=function)"""
        import time
        old = self.result(); self.add("--tier", "1", "--exp-id", "E01"); self.damage(self.raw)
        did = self.ok("ledger_add.py", "decision", "--quote", "typing error", "--effect", "corrected").strip()
        self.assertEqual(self.add("--tier", "1", "--decision", did).returncode, 0)
        self.assertIn("computed with the old one", self.ok("data_store.py", "check") and self.ok("ledger_query.py", "--text", old))
        time.sleep(1.1)                                        # the register has whole seconds
        new = self.ok("ledger_add.py", "result", "--project", "plants", "--claim", "again", "--source", self.raw, "--exp-ids", "E01").split()[0]
        self.ok("ledger_add.py", "status", "--id", new, "--status", "critic_accepted", "--review", os.path.join(self.home, "review.md"))
        self.ok("ledger_check.py"); lines = self.ok("ledger_query.py").splitlines()
        self.assertEqual({l.split(" | ")[0]: "critic-reviewed" in l for l in lines if l.startswith("R-")}, {old: False, new: True})

    def test_move_does_not_delete_registered_data(self):
        """@relation(R-DATA-4, scope=function)"""
        self.add("--tier", "1", "--in-place")
        self.assertNotEqual(self.add("--tier", "3", "--move").returncode, 0)
        twin = self.write("plants/twin.csv", open(self.raw).read())
        self.assertNotEqual(self.run_("data_store.py", "add", twin, "--tier", "3", "--origin", "x", "--move").returncode, 0)
        self.assertTrue(os.path.exists(self.raw) and os.path.exists(twin))

    def test_backup_after_a_stopped_one_and_wrong_tiers(self):
        """@relation(R-DATA-6, scope=function)"""
        self.add("--tier", "2"); disk = os.path.join(self.home, "disk")
        left = self.write("disk/files/shared_data/provider/pots/pots.csv.77.copying", "half"); os.chmod(left, 0o444)
        self.assertNotEqual(self.run_("data_store.py", "backup", disk, "--tiers", "raw").returncode, 0)
        self.assertIn("backup without a problem: never", self.ok("data_store.py", "status"))
        self.assertIn("1 file(s) copied", self.ok("data_store.py", "backup", disk, "--tiers", "1, 2")); self.assertFalse(os.path.exists(left))

    def test_folders(self):
        """@relation(R-DATA-2, scope=function)"""
        for f in ("run.1/a.csv", "run.2/b.csv", "run.2/venv_leaves/c.csv"):
            self.write("plants/" + f, f)
        os.symlink("b.csv", os.path.join(self.home, "plants/run.2/link.csv"))
        add = lambda n: self.ok("data_store.py", "add", os.path.join(self.home, "plants", n), "--tier", "1", "--origin", "x")
        add("run.1"); self.assertIn("link.csv", add("run.2"))
        self.assertEqual({r["path"] for r in self.catalogue()}, {"shared_data/raw/run.1/a.csv", "shared_data/raw/run.2/b.csv", "shared_data/raw/run.2/venv_leaves/c.csv"})

    def test_two_at_once(self):
        """@relation(R-DATA-2, scope=function)"""
        from concurrent.futures import ThreadPoolExecutor
        fs = [self.write(f"plants/{i}/same.csv", str(i)) for i in range(8)]
        with ThreadPoolExecutor(8) as ex:
            rs = list(ex.map(lambda f: self.run_("data_store.py", "add", f, "--tier", "1", "--origin", "x"), fs))
            cs = list(ex.map(lambda _: self.run_("ledger_check.py"), fs))
        self.assertEqual([r.returncode for r in rs].count(0), 1); self.assertNotIn("Traceback", "".join(r.stderr for r in rs + cs))
        self.ok("data_store.py", "check")


if __name__ == "__main__":
    unittest.main()
