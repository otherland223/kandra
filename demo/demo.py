#!/usr/bin/env python3
"""Shows kandra without an account and without cost: python3 demo/demo.py

It makes a temporary home folder with an invented greenhouse study, installs kandra there, and plays one case: three
results, a review, then a decision and a changed data file that take the ground from under them. No AI runs. The messages are written
by hand, everything else is the real output of the real scripts. The temporary folder is deleted at the end.


@relation(R-QUA-1, scope=file)
"""
import json, os, re, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOUR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def paint(code, s):
    return f"\033[{code}m{s}\033[0m" if COLOUR else s


def step(text):
    print("\n" + paint("1", text))


def show(lines):
    for l in lines:
        print("    " + l)


class Lab:
    def __init__(self, home):
        self.home, self.ledger = home, os.path.join(home, "ledger")
        self.project = os.path.join(home, "plants_light")
        self.work = os.path.join(self.project, "analysis", "20260304_light")
        for d in (os.path.join(home, ".claude"), os.path.join(self.project, "data", "incoming"), self.work):
            os.makedirs(d)
        drop = ("CLAUDE_CONFIG_DIR", "LEDGER_DIR", "LEDGER_HOME_ROOT", "CLAUDE_CODE_SESSION_ID", "LAB_SESSION_ID", "CLAUDE_SESSION_ID", "CLAUDE_ENV_FILE")
        self.env = dict({k: v for k, v in os.environ.items() if k not in drop}, HOME=home, LAB_SESSION_ID="demo")

    def run(self, *cmd, stdin=None, may_fail=False):
        r = subprocess.run(cmd, cwd=self.project, env=self.env, input=stdin, capture_output=True, text=True)
        if r.returncode and not may_fail:
            sys.exit(f"the demo stopped at: {' '.join(cmd)}\n{r.stdout}{r.stderr}")
        return r.stdout.strip()

    def script(self, name, *args, **how):
        return self.run(sys.executable, os.path.join(self.ledger, name), *args, **how)

    def hook(self, name, **event):
        return self.run(sys.executable, os.path.join(self.ledger, "hooks", name), stdin=json.dumps(dict(event, session_id="demo", cwd=self.project)))

    def result(self, claim, name, exp, *more):
        with open(os.path.join(self.work, name), "w") as fh:
            fh.write("{}\n")
        return self.script("ledger_add.py", "result", "--project", "plants_light", "--claim", claim, "--source",
                           os.path.join(self.work, name), "--exp-ids", exp, *more).split()[0]

    def table(self):
        out = []
        for l in self.script("ledger_query.py").splitlines():
            rid, _, status, claim, *rest = l.split(" | ")
            why = [x for x in rest if not x.startswith(("doc:", "builds on R-")) or "which is" in x]
            out.append(f"{rid}  {status:<16} {claim}")
            out += [f"{'':8}because: {w}" for w in why]
        return out


def main():
    home = tempfile.mkdtemp(prefix="kandra-demo-")
    try:
        lab = Lab(home)
        lab.run("bash", os.path.join(REPO, "install.sh"))
        lab.hook("session_card.py", source="startup")
        for title, name, tier, origin in (("24 pots, low and high light", "pots.csv", "1", "measured in this lab"),
                                          ("germination test of the seed batch", "seeds.csv", "2", "sent by the seed company")):
            path = os.path.join(lab.project, "data", "incoming", name)
            with open(path, "w") as fh:
                fh.write("id,value\n1,20\n2,31\n")
            exp = lab.script("ledger_add.py", "experiment", "--title", title, "--raw-path", path, "--sample-sheet-state", "PI-confirmed").split()[0]
            lab.script("data_store.py", "add", path, "--tier", tier, "--origin", origin, "--exp-id", exp)

        step("1  Two data files are in the store, and three results are registered. The second builds on the first.")
        a = lab.result("Leaf area is larger under high light", "A1_area.json", "E01")
        b = lab.result("High light should be the default for the next trial", "A2_default.json", "E01", "--builds-on", a)
        c = lab.result("Nine of ten seeds germinate", "A3_seeds.json", "E02")
        show(lab.table())

        step("2  The critic is started, and the request gives away the hoped-for answer. The hook refuses it.")
        out = lab.hook("agent_guard.py", tool_name="Agent", tool_input={"subagent_type": "lab-critic", "prompt": "Review A1. Expected: high light wins."})
        show([json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"].split(". Give")[0] + "."])

        step("3  Reviews are filed for all three. In the demo they are written by hand, no AI runs.")
        review = os.path.join(lab.work, "critic_review.md")
        with open(review, "w") as fh:
            fh.write("VERDICT: ACCEPT\nCRITICAL_OPEN: none\n")
        for r in (a, b, c):
            lab.script("ledger_add.py", "status", "--id", r, "--status", "critic_accepted", "--review", review)
        show(lab.table())

        step('4  Weeks later, in passing: "ignore the bench 2 samples, the lamp there was broken"')
        out = lab.hook("pi_prompt.py", prompt="ignore the bench 2 samples, the lamp there was broken")
        show([re.split(r" \(python3", out)[0] + "."])
        lab.script("ledger_add.py", "decision", "--quote", "ignore the bench 2 samples, the lamp there was broken", "--effect", "excluded", "--applies-to", a)

        step("5  And the file of the seed company was changed by accident. The check finds it.")
        seeds = os.path.join(home, "shared_data", "provider", "seeds", "seeds.csv")
        os.chmod(seeds, 0o644)
        with open(seeds, "a") as fh:
            fh.write("3,99\n")
        show(lab.script("data_store.py", "check", may_fail=True).splitlines())

        step("6  Nobody touched the results, but none of the three still counts as reviewed.")
        lab.script("ledger_check.py")
        show(lab.table())
        print("\nDone. The temporary folder is deleted, and your own files were not touched.")
    finally:
        shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    main()
