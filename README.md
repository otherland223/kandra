# Kandra

**A research assistant for Claude Code that remembers which results still hold.**

[![Tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml) [![Requirements](../../actions/workflows/page.yml/badge.svg)](https://otherland223.github.io/kandra/requirements/) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

Kandra analyses a scientist's own data with six specialised AI agents. It keeps a register of results, decisions and data files. Later the scientist may say "ignore the samples from greenhouse bench 2", or a raw file may turn out to be changed. Kandra then marks the registered results that depend on it as withdrawn or provisional.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="docs/img/main-narrow.svg">
<img src="docs/img/main.svg" alt="Three reviewed results. The scientist excludes the bench 2 samples, and a data file changes. Then the first result is withdrawn, the second is provisional because it builds on the first, and the third is provisional because its data file changed." width="980">
</picture>

Drawn from the output of the demo below. The greenhouse study is invented.

</div>

**The largest weakness first:** the register is code, but the way the AI works is a set of instructions. In test runs with an earlier version it did not always follow them, and in some a result was mentioned before the critic, the agent that reviews, had seen it. [What was tested](docs/evaluation.md)

## What problem it solves

An AI assistant can analyse a dataset in minutes. The trouble starts weeks later.

- A batch turns out to be bad. Which of the forty results used it, and which figure in the talk?
- The assistant starts each session without knowing what was decided before, so it says "this was never run" about work that lies in the next folder.
- It agrees too easily. When the scientist says what should come out, that tends to come out.
- Nobody knows any more whether the raw file is still the one that was measured.

Kandra moves the record out of the chat into plain files, and small scripts work out from them what still holds.

## Try it

You need Linux, `git`, `bash` and Python 3.9 or newer. The demo needs no account, starts no AI and takes a few seconds.

```bash
git clone https://github.com/otherland223/kandra && cd kandra
python3 demo/demo.py
```

It installs Kandra into a temporary folder, plays the story of the picture above with the real scripts, and deletes the folder.

To use it with your own data you also need [Claude Code](https://code.claude.com/docs) and an account for it. Start it once before you install Kandra.

```bash
bash install.sh --dry-run    # shows what would be written
bash install.sh
```

- It adds to `~/.claude`: agents, workflows, a block of rules in `CLAUDE.md`, and hooks, which are small scripts that Claude Code runs at fixed moments.
- It makes `~/ledger` and `~/shared_data`, and allows the register commands and reading `~/shared_data` without asking you.
- It applies to all your Claude Code sessions. Where its rules and the `CLAUDE.md` of a project disagree about status words, protocols or questions to you, the rules of Kandra win.
- `bash uninstall.sh` takes it out again. The register and your data stay.

Then describe your subject in `~/ledger/FIELD.md`, open a project folder in your home folder, start `claude` and ask your question.

## What makes it different

**A decision reaches the results behind it.** The scientist says it once, in a normal sentence, and the AI looks up which results it concerns. Those are withdrawn, registered results that build on them become provisional, and the list of talks and manuscripts shows which ones cite them. A link that nobody registered is not followed.

**Data files have a tier, an origin and a checksum.** The tier says how bad it would be to lose the file.

| Tier | What | Where | In the backup |
|---|---|---|---|
| 1 raw | made in this lab, exists nowhere else | `~/shared_data/raw/` | yes |
| 2 provider | from a company or collaborator, who may no longer have it | `~/shared_data/provider/` | yes |
| 3 external | public, can be downloaded again | `~/shared_data/external/` | only when asked |
| 4 derived | computed by scripts | in the project | no |

When a check finds that a file changed or disappeared, the results of its experiment become provisional. The same happens to older results when a file is replaced by a corrected one. A damaged file does not replace a good copy in the backup. [The data store](docs/data-store.md)

**"Reviewed" needs a review.** A separate agent, the critic, judges a result against a criterion that was written down before the analysis. The register accepts the status "critic-reviewed" only with a review file that ends in the verdict. The critic is not told what the scientist hopes for.

**Progress is read from files, not from memory.** What the scientist asked for is a list of rows. A script looks at the files and the register and says for each row whether it was computed and reviewed. Whether it was shown to the scientist is a note of the AI.

**Other projects stay out of sight.** The usual findings folders of other projects are hidden until the scientist asks for them. A clean start hides the earlier findings of the same project too. Each session begins with a short greeting that says what the AI can see and how to change it.

## How it works

<div align="center">

<img src="docs/img/flow.svg" alt="The scientist agrees to a plan. The data engineer, the analyst and the discovery agent work one after the other, then the critic reviews. Accepted work goes to the scientist, other work goes back. All of them use the register and the data store below." width="980">

</div>

A small question uses only the analyst and the critic. A large one uses the whole path. Two more agents are not in the picture: the explorer looks for ideas when there is no question yet, and the documenter writes up what the scientist keeps. [How it works in detail](docs/how-it-works.md) · [Requirements, architecture and tests](https://otherland223.github.io/kandra/requirements/)

What you can change: `FIELD.md` for your subject, `STANDARDS.md` for the statistics rules, and the agents, which are text files. The register is CSV. Look at it in any program, but do not save it from a spreadsheet, because that can change the format. [Adapt it](docs/adapt.md)

## Compared with other systems

Kandra does not search for discoveries by itself. It is for a scientist who has their own data and has to be able to defend each result later.

| | Kandra | [AI Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) | [Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory) | [Kosmos](https://arxiv.org/abs/2511.02824) | [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) |
|---|---|---|---|---|---|
| Aim | analyse your data, keep track of what holds | write a paper from an idea, autonomously | support from literature to report | long autonomous search in a dataset | give an agent scientific tools |
| A later decision changes older results | yes | not described | not described | not described | not described |
| Literature search | small part | yes | yes | yes, about 1,500 papers in a run | yes |
| Tools for special subjects | none, you describe your subject | machine learning | machine learning | several sciences | 177 skills |
| Published evidence | small, own tests only | a workshop paper accepted in peer review | yes, in a paper | 79.4 % of statements judged accurate | not checked |
| Licence | MIT | own licence with conditions | MIT | not stated | MIT |

"Not described" means that the linked page does not mention it, read on 30 December 2026. The other systems were not run for this table. When you want breadth, literature or autonomy, they are ahead. Scientific Agent Skills can be used together with Kandra. [Sources](docs/comparison.md)

## Limits

- **Instructions are not guarantees.** Code enforces the statuses in the register, the checksums and the refusals of the hooks. Plan first, critic first and no invented numbers are instructions to the model.
- **The critic is an AI too,** and can be the same model as the analyst. "Critic-reviewed" does not mean confirmed. The register checks that a review with a verdict exists, not who wrote it, if it is about this result, or if it is right.
- **The critic can still get a hint.** A hook refuses a request with words such as "expected" or with a registered expectation of the scientist, but it does not notice every wording.
- **Guards read commands as text.** They stop accidents, not a script that writes somewhere else. When a hook itself fails, it lets the action pass so that work is not blocked.
- **The data store is new.** It is tested with small invented files, not yet with the data of a real lab. The earlier parts were used in one lab.
- **Your messages are stored.** Every prompt in every Claude Code session is written word for word to `~/ledger/pi_prompts.csv`. Kandra does not send this file anywhere and leaves it out of its backup, but do not share it.
- **Linux only,** for one user. Every folder directly in the home folder counts as a project. The path of the home folder must not contain a space.
- **Cost:** a full research question cost 7.54 and 16.35 US dollars in two test runs with Claude Opus 5.5, a specific question 1.73.

Planned, not built: running a finding again from its scripts to see if the numbers are still the same, before it goes into a paper.

## How it was made

It began as the system of one lab, and this repository is a new version without data, results or names from there. An AI wrote most of the code and text. The maintainer set the goals, decided the design and checked it in use.

[MIT licence](LICENSE) · [Changes](CHANGELOG.md) · [Security](SECURITY.md)
