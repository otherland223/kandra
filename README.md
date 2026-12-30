# Kandra

**A system for scientific discovery in your own data.**

[![Tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml) [![Requirements](../../actions/workflows/page.yml/badge.svg)](https://otherland223.github.io/kandra/requirements/) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

Kandra takes a scientist from raw files to reviewed findings, figures and the draft of a paper. Six AI agents explore the data, test ideas, try to disprove them and write up what is left. The scientist chooses the direction and decides at each turn.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="docs/img/discovery-narrow.svg">
<img src="docs/img/discovery.svg" alt="Data are explored for signals. The scientist chooses a direction or asks a question. It is tested, reviewed by a critic and combined with other results. Findings lead to a talk, a poster or a paper, and to the next arc. A register and a data store lie under every step." width="980">
</picture>
</div>

**The largest weakness first:** the register is code, but the way the AI works is a set of instructions. In test runs with an earlier version it did not always follow them, and in some a result was mentioned before the critic, the agent that reviews, had seen it. [What was tested](docs/evaluation.md)

## What problem it solves

An AI can analyse a dataset in minutes. That is not yet research.

- It finds a pattern and calls it a result. Nobody tried to disprove it, and nobody asked what else explains it.
- It looks where everybody looks. The small group that behaves differently, or the effect that should be there and is not, stays unseen.
- It agrees too easily. When the scientist says what should come out, that tends to come out.
- Weeks later a batch turns out to be bad. Which of the forty results used it, and which figure in the paper?

Kandra separates the roles, fixes what would disprove an idea before the analysis, and keeps the record in plain files instead of in the chat.

## What you can do with it

| You say | What happens |
|---|---|
| "What is interesting in these data?" | The explorer scans every data type, and then looks across them for agreement, contradiction, exceptions and what is missing. You get at most five directions with their caveats and choose |
| "Does more light make the plants grow faster?" | The full path: plan, data check, test, interpretation, critic, and a synthesis when several results belong together |
| "Is leaf area higher on each bench?" | One specific question, with only the agents it needs. The critic is always one of them |
| "New measurements are in the folder" | The files are listed, checked and registered with their origin |
| "Draw the experiment", "only the critic on my paragraph" | One task and nothing more |
| "Write the paper", "prepare my talk" | An outline from the registered results, then figures and text with an id at each result. A result that was not reviewed gets a mark or stays out, as you choose |
| "Ignore the samples from bench 2" | The AI looks up which registered results used them. Those are withdrawn, what builds on them becomes provisional, and a registered paper that cites them is listed |

Questions that follow from each other form an **arc**. When there are signs that little is left in it, the AI offers a new one, which looks for what the results so far do not explain. It is told not to start one by itself.

## One whole run as an example

Four messages led from three raw files to a two-page draft with figures, for 9.31 US dollars. The study is invented, with known effects, and an AI played the scientist. Kandra noticed that the light on one bench had dropped for eleven days, which nobody had mentioned, and the intervals of its results contain the effects built into the data. The critic found a real fault: the first look had already calculated what was tested later, so the test could not surprise anyone. Two of the results also depend on leaving that bench out. [The conversation, the draft and the reviews](docs/example/README.md)

<div align="center">

<img src="docs/example/figures/F-001_light_mass_leaf_area.png" alt="Dry mass and leaf area at low and high light on five benches. Both are higher at high light on every bench, by 0.77 g and 8.0 square centimetres on average." width="820">

Made by the AI in this run, from invented data.

</div>

## Try it

You need Linux, `git`, `bash` and Python 3.9 or newer. The demo needs no account, starts no AI and takes a few seconds.

```bash
git clone https://github.com/otherland223/kandra && cd kandra
python3 demo/demo.py
```

It installs Kandra into a temporary folder, plays a short story with the real scripts, and deletes the folder. The story shows how a decision reaches older results. It does not show the agents.

To work with your own data you also need an AI program that runs the agents. Today this is [Claude Code](https://code.claude.com/docs) with an account. Start it once before you install Kandra.

```bash
bash install.sh --dry-run    # shows what would be written
bash install.sh
```

- It adds to `~/.claude`: agents, workflows, a block of rules in `CLAUDE.md`, and hooks, which are small scripts that Claude Code runs at fixed moments.
- It makes `~/ledger` and `~/shared_data`, and allows the register commands and reading `~/shared_data` without asking you.
- It applies to all sessions on this computer. Where its rules and the `CLAUDE.md` of a project disagree about status words, protocols or questions to you, the rules of Kandra win.
- `bash uninstall.sh` takes it out again. The register and your data stay.

Then describe your subject in `~/ledger/FIELD.md`, open a project folder in your home folder, start `claude` and ask your question.

## What makes it different

**It searches where people do not look.** The explorer is told to report the smallest group in every split, the cases that break a rule, and expected effects that are absent. For a new arc it does not read earlier interpretations, and signals that repeat a known result move down.

**It tries to disprove first.** The criterion and the test that could sink the idea have to be written to a file before the analysis. The critic recalculates one number and names the strongest other explanation. A hook refuses the most obvious hints about what the scientist hopes for. The register accepts "critic-reviewed" only with a review file that ends in the verdict.

**Agreement has to be earned.** Two kinds of data may count as support for each other only with a written reason why they are independent. Results that do not fit have to be listed.

**A decision reaches the results behind it.** The scientist says it once, in a normal sentence, and the AI looks up which results it concerns. Those are withdrawn, registered results that build on them become provisional, and the list of talks and manuscripts shows which ones cite them. A link that nobody registered is not followed.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="docs/img/main-narrow.svg">
<img src="docs/img/main.svg" alt="Three reviewed results. The scientist excludes the bench 2 samples, and a data file changes. Then the first result is withdrawn, the second is provisional because it builds on the first, and the third is provisional because its data file changed." width="980">
</picture>

Drawn from the output of the demo. The greenhouse study is invented.

</div>

**Data files have a tier, an origin and a checksum.** The tier says how bad it would be to lose the file.

| Tier | What | Where | In the backup |
|---|---|---|---|
| 1 raw | made in this lab, exists nowhere else | `~/shared_data/raw/` | yes |
| 2 provider | from a company or collaborator, who may no longer have it | `~/shared_data/provider/` | yes |
| 3 external | public, can be downloaded again | `~/shared_data/external/` | only when asked |
| 4 derived | computed by scripts | in the project | no |

When a check finds that a file changed or disappeared, the results of its experiment become provisional. The same happens to older results when a file is replaced by a corrected one. A damaged file does not replace a good copy in the backup. [The data store](docs/data-store.md)

**Progress is read from files, not from memory.** What the scientist asked for is a list of rows. A script looks at the files and the register and says for each row whether it was computed and reviewed. Whether it was shown to the scientist is a note of the AI.

**You decide what the AI can see.** The usual findings folders of other projects are hidden until the scientist asks for them. A clean start hides the earlier findings of the same project too. Each session begins with a short greeting that says what the AI can see and how to change it.

## How it works

<div align="center">

<img src="docs/img/flow.svg" alt="The scientist agrees to a plan. The data engineer, the analyst and the discovery agent work one after the other, then the critic reviews. Accepted work goes to the scientist, other work goes back. All of them use the register and the data store below." width="980">

</div>

This is the middle part of the first picture in more detail: one question. The main conversation plans and hands out the work, and no agent starts another one. The explorer comes before this path, and the documenter after it. [How it works in detail](docs/how-it-works.md) · [Requirements, architecture and tests](https://otherland223.github.io/kandra/requirements/)

What you can change: `FIELD.md` for your subject, `STANDARDS.md` for the statistics rules, and the agents, which are text files. The register is CSV. Look at it in any program, but do not save it from a spreadsheet, because that can change the format. [Adapt it](docs/adapt.md)

**What it runs on.** The register, the data store, the plan card and the check of a draft are plain Python and work without any AI. The agents and workflows are Markdown. The way they are loaded, the hooks, the switch for what the AI can see, and the tool and model names in the agent files are made for one program, Claude Code. The aim is to work with others too. That is not built yet.

## Compared with other systems

Kandra is for a scientist who has their own data, wants to take part in each decision, and has to be able to defend each result later. It does not run for hours on its own.

| | Kandra | [AI Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) | [Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory) | [Kosmos](https://arxiv.org/abs/2511.02824) | [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) |
|---|---|---|---|---|---|
| Aim | explore and test your own data together with you, up to the draft of a paper | write a paper from an idea, autonomously | support from literature to report | long autonomous search in a dataset | give an agent scientific tools |
| Writes a paper or report | a draft from reviewed results, new, tried once with an invented study | yes | yes | yes | has skills for it |
| A later decision changes older results | yes | not described | not described | not described | not described |
| Literature search | small part | yes | yes | yes, about 1,500 papers in a run | yes |
| Tools for special subjects | none, you describe your subject | machine learning | machine learning | several sciences | 177 skills |
| Published evidence | small, own tests only | a workshop paper accepted in peer review | yes, in a paper | 79.4 % of statements judged accurate | not checked |
| Licence | MIT | own licence with conditions | MIT | not stated | MIT |

"Not described" means that the linked page does not mention it, read on 30 December 2026. The other systems were not run for this table. When you want breadth, literature or autonomy, they are ahead. Scientific Agent Skills can be used together with Kandra. [Sources](docs/comparison.md)

## Limits

- **Instructions are not guarantees.** Code enforces the statuses in the register, the checksums and the refusals of the hooks. Plan first, critic first and no invented numbers are instructions to the model.
- **Exploring and writing up are the least tested parts.** Each was tried once, with an invented study. Neither was measured. A text needs a scientist who reads every sentence.
- **The critic is an AI too,** and can be the same model as the analyst. "Critic-reviewed" does not mean confirmed. The register checks that a review with a verdict exists, not who wrote it, if it is about this result, or if it is right.
- **The critic can still get a hint.** A hook refuses a request with words such as "expected" or with a registered expectation of the scientist, but it does not notice every wording.
- **Guards read commands as text.** They stop accidents, not a script that writes somewhere else. When a hook itself fails, it lets the action pass so that work is not blocked.
- **The data store is new.** It is tested with small invented files, not yet with the data of a real lab. The earlier parts were used in one lab.
- **Your messages are stored.** Every message in every session is written word for word to `~/ledger/pi_prompts.csv`. Kandra does not send this file anywhere and leaves it out of its backup, but do not share it.
- **Linux only,** for one user. Every folder directly in the home folder counts as a project. The path of the home folder must not contain a space.
- **Cost:** a full research question cost 7.54 and 16.35 US dollars in two test runs with Claude Opus 5.5, a specific question 1.73. The invented example, up to the draft, cost 9.31, mostly with Claude Opus 5.6.

Planned, not built: use with other AI programs, and running a finding again from its scripts to see if the numbers are still the same, before it goes into a paper.

## How it was made

It began as the system of one lab, and this repository is a new version without data, results or names from there. An AI wrote most of the code and text. The maintainer set the goals, decided the design and checked it in use.

[MIT licence](LICENSE) · [Changes](CHANGELOG.md) · [Security](SECURITY.md)
