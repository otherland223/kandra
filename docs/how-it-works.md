# How it works

<div align="center">

<img src="img/architecture.svg" alt="The scientist writes to the AI program. It reads the instructions, starts the hooks at fixed moments and runs the scripts. Hooks and scripts use the register. The scripts also use the data store and write the backup to another disk." width="980">

</div>

kandra has three layers. The register and the scripts are code. The hooks are code that runs at fixed moments of a session. The agents and workflows are instructions in text files. The scripts work without an AI. Loading the agents and running the hooks needs Claude Code today.

## The register

Plain CSV files in `~/ledger`. The scripts add rows and do not change old ones, so the history stays.

| File | One row is |
|---|---|
| `results.csv` | one claim with its source file, script, experiments and the results that it builds on |
| `decisions.csv` | one decision in the words of the scientist, and what it applies to |
| `experiments.csv` | one experiment with its raw data, sample sheet and caveats |
| `outputs.csv` | one talk, poster or manuscript, and the results that it cites |
| `CATALOGUE.csv` | one data file with tier, origin and checksum |

`ledger_check.py` works out the status of each result. It takes the worst of these: the last status of the result itself, a decision that names it, an experiment that is void, a data file that changed, is missing or was replaced, a definition that was replaced, an open critical check, a missing script. A result that builds on a withdrawn, not reproduced, superseded or provisional one is at most provisional. This runs through chains of results. The outcome is in `FINDINGS.md`, which is the file to read.

An experiment is declared void with `ledger_add.py experiment --id E01 --validity void`.

The register only knows links that were written down. A result that is registered without its experiment or without `builds_on` is not reached.

## The agents

| Agent | Does | Does not |
|---|---|---|
| data engineer | finds, checks and cleans data, shows how it understood a definition | statistics |
| explorer | looks for signals, exceptions and missing effects when there is no question yet | claim that they are true, or test them. A test on the same data could then no longer fail |
| analyst | runs the test that could disprove the idea first, then the analysis | interpret |
| discovery | explains a result, always with other possible explanations | statistics |
| critic | recalculates one number, looks for the strongest other explanation, gives a verdict | get told what was hoped for |
| documenter | writes the finding with figures, limits and history | change a judgment |

The main conversation plans, hands out the work and talks to the scientist. This was once a seventh agent.

## Exploring, when there is no question yet

1. Each data type is described: groups, replicates, gaps, odd samples. Every problem goes along as a caveat.
2. Each one is scanned alone, then all of them together: what predicts what, where they agree, and where they contradict each other.
3. Two searches are required: the exceptions (small groups, cases that break a rule) and what is missing (effects that should be there).
4. The candidates get a score with its five parts shown. When four of the first five come from one data type, another one is moved up.
5. The discovery agent notes for each what is already known. The scientist sees at most five and chooses. The others are kept for later.

Nothing of this is a result. Each direction then takes the path of a question.

## One question from start to end

1. The question is written down word for word. The register is searched for decisions and older results about it.
2. For a large question the scientist gets a plan card and agrees to its rows. Definitions are shown with their numbers and confirmed.
3. What would disprove the idea is fixed in a file before the analysis.
4. The analyst works, and the critic reviews. The critic answers with accept, revise or reject. After three rounds on one step the scientist gets the last version, marked as provisional, and decides.
5. The scientist gets the answer with the verdict and the main objection.
6. Several accepted results are compared. Do they support each other independently, and what do they show only together? The critic reviews this too.
7. What the scientist keeps becomes a finding: a folder with a readable page, figures, tables, scripts and history.

## Arcs

An arc is one line of research, made of questions that follow from each other. Before it counts as finished, a checklist asks if every dataset was used, if the subgroups were looked at, and which signals were left aside. A new arc begins with a search that does not read the earlier interpretations and moves known results down. At least half of its plan has to come from the data and not from the earlier model. The AI is told that only the scientist starts or ends an arc.

## From results to a paper

1. A list shows each result that could go in, with its status. Withdrawn ones stay out. The scientist decides about those that were not reviewed.
2. The outline names the results that carry each section.
3. Figures with several panels are put together from the figures of the findings.
4. In the text every sentence with a result carries its id. References are only sources that were opened.
5. `ledger_query.py --cited-in draft_v1.md` lists the status of each cited result, and sentences in Abstract and Results that have a number but no id. It does not find every one. The critic reads the draft too. After corrections it is told to read the whole draft again, up to three rounds. When the draft is registered, the command says if the last review did not accept it or if it was changed afterwards.
6. The draft is registered. When a cited result falls later, the next `ledger_check.py` puts the draft on the start card. A new version replaces the old one with `--replaces`.

The scientist checks the text and submits it. This workflow is new. It was tried only with an [invented study](example/README.md), and not with a real paper yet.

## What the AI can see

The scientist decides it, and reads the present state at the start of each session.

| The scientist says | The AI sees |
|---|---|
| nothing | this project, the data, all decisions. Other projects are hidden |
| "show the other projects" | also their findings, for 60 minutes |
| "always show them in this folder" | the same, until it is switched off |
| "start fresh, without earlier results" | data, decisions and earlier methods. The results of this project are hidden too |

In the normal permission mode the program asks before the AI changes it, so the AI cannot decide it alone. In a mode without questions nothing stops it. The same by hand, typed into the session: `! python3 ~/ledger/scope.py on`, `off`, `clean`, `clean off` or `status`.

## The hooks

| When | What |
|---|---|
| a session starts | greets the scientist, and tells the AI what is unfinished and which results need attention |
| the scientist writes | stores the message, and reminds the AI when it sounds like a decision, an expectation or a doubt |
| an agent starts | refuses a critic whose request has words that give away the expected answer |
| a file is read | hides the usual findings folders of other projects |
| a file is written | refuses to change registered data, and notes which files were made |

The hooks look for English words. For another language add patterns to `cues` in `~/ledger/config.json`, see [Adapt it](adapt.md). Turn all of them off with `python3 ~/ledger/hooks_off.py`.

## More detail

The [requirements](https://otherland223.github.io/kandra/requirements/) say what kandra promises, with links to the code and the tests. The [architecture](requirements/architecture.sdoc) has the parts, two flows, where things are stored, what leaves the computer, and the reasons for six decisions. [One table](requirements/TESTS.md) shows which promise is tested where.
