# Interfaces: binding for every agent, skill and script

Every lab-* agent, skill and script uses exactly these names, paths, fields and commands.

## Paths
- **Work folder:** `<project>/analysis/<YYYYmmdd>_<slug>/` (= `<workdir>`). `<task>` = a short subtask slug.
- **Finding folder:** `<project>/findings/F-NNN_<short_name>/`, where NNN = the highest F number in that project + 1.
- **Canonical definitions:** `<project>/data/metadata/canonical_<entity>.csv`. First line: `# source: <path>  decision: D-…`.
  Written by lab-data_engineer only. On a correction it writes the new file (first line
  `# source: <path>  decision: D-new  replaces: D-old`) and keeps the old one as `canonical_<entity>.D-old.csv`.
- **Clean data:** `<project>/data/clean/` with `<name>_meta.json`. Raw data is read in place (`shared_data/` or the owning project). Never copied.
- **Data store:** `~/shared_data/raw/` (tier 1, made in this lab), `provider/` (tier 2, from a company or collaborator), `external/` (tier 3, public).
  Files get there only with `python3 ~/ledger/data_store.py add` and are read-only afterwards. Derived data (tier 4) stays in the project.
- **Downloads:** into `<project>/data/incoming/`, then `data_store.py add … --tier 3 --move`.
<!-- @relation(R-AI-6, scope=line) -->
- **Shared standards:** `~/ledger/STANDARDS.md` and `~/ledger/FIELD.md`. Every agent reads both first.

## Files in `<workdir>`
- **`plan.md`.** Written by the main thread before any analysis and updated after every step. It is the resume point. Contents:
  - the scientist's question verbatim with its date;
  - mode;
  - subtasks: `- [ ] <task> — <agent> — status (todo | running | done | revise n | accepted R-… | rejected)`;
  - steps (e.g. "data quality", "scoring rule"), each with its critic-round count `critic rounds n/3` — counted
    across all tasks of that step, including `_v2` tasks and new task names;
  - data inventory (file → used for <task> | excluded: <reason / D-id>);
  - background grouping variable;
  - **Unaddressed signals:** explorer candidates the scientist did not choose, each with the reason; offered again later;
  - date of the last register look-up (compared on resume);
  - open questions to the scientist.
  Only the main thread writes plan.md.
- **`plan.json`** + **`plan_card.md`** (pipeline mode). See "Plan card".
- **`<task>_null_hypothesis.json`.** Pre-registration, one per task (parallel tasks never share a file), written by
  the main thread before analysis and **never edited afterwards**. A changed design is a new task (`<task>_v2`) with
  its own files:
  ```json
  {"question_verbatim": "...", "h0": "...", "null_model": "simplest alternative explaining the data without the proposed mechanism",
   "falsification_test": "test the analyst runs FIRST", "falsification_threshold": "quantitative criterion",
   "criterion": "decision rule for the main result", "criterion_decision_id": "D-… or empty",
   "definition_id": "D-… or empty", "confounder_check": "variable + groups, or 'not applicable: why'", "alpha": 0.05}
  ```
- **`<task>_null_result.json`.** The analyst's falsification result, never edited afterwards:
  `{"test": ..., "statistic": ..., "p": ..., "n": ..., "outcome": "hypothesis_survives|hypothesis_falsified|inconclusive", "script": ...}`
  (`outcome` judged against `falsification_threshold`; no code reads the field).
  - `hypothesis_falsified`: no main analysis. The analyst registers the negative claim; it goes to the critic.
  - `inconclusive`: the main analysis runs; the critic weighs power.
- **`<task>_results.json`** + `tables/*.csv` + `figures/*` + `scripts/<task>.py`. Written by the analyst.
- **`<task>_interpretation.md`.** Written by discovery. The critic reads it.
- **`vs_expectation.md`.** Written by discovery: how the result compares with what the scientist expected. For the scientist only. **The critic never reads it.**
- **`<dataset>_profile.json`.** Signal profile per dataset (incl. `quality_flags`), written by lab-explorer (or by
  lab-data_engineer in profiling mode).
- **`<task>_critic_review.md`.** Written by the critic. An optional `FIXABLE: …` line sits in the body, before
  TEXT_ONLY. Before the last two lines, one line
  `TEXT_ONLY: yes|no` (REVISE only; see "Critic rounds"). Its last two lines are exactly:
  ```
  VERDICT: ACCEPT|REVISE|REJECT
  CRITICAL_OPEN: <one in-silico check that must run before relying on this, or none>
  ```
- **`exploration.md`.** Written by lab-explorer: "not reviewed — starting points", rough sizes only. **`exploration_priorities.md`**: lab-discovery Mode 0 annotations.
- **`convergence.md`.** Written by lab-discovery Mode 2: independence assessment and dissenting signals. Reviewed by the
  critic in `convergence_critic_review.md` (same last two lines).
- **`synthesis.md`.** Written by discovery when there are 2 or more accepted results: evidence-strength map, emergent conclusions or "none", remaining gaps, ≤ 3 specific follow-ups, dissenting signals. Reviewed by the critic in `synthesis_critic_review.md`
  (same last two lines). Recorded by the documenter in `<project>/reports/<YYYYmmdd>_<slug>_report.md` and in JOURNAL.

## Plan card
What the scientist asked for, row by row, and what exists for it. The main thread writes `<workdir>/plan.json` (fields and commands:
`plan_card.py --help`); `plan_card.py` writes `plan_card.md`, never by hand. It warns, it never refuses work.
```
plan_card.py find "<comparison>" | find <workdir> --row A1    which files and results exist; before "not run", before a new design
plan_card.py show <workdir>                                   print the card; show it to the scientist, wait
plan_card.py approve <workdir> --rows A1,A2                   record the scientist's reply for the rows the scientist agreed to
plan_card.py set <workdir> --row A1 [--status not-started|running|in-review|blocked|negative|shown|dropped] [--note WHY]
                                    [--results R-1,R-2] [--files F,DIR]
plan_card.py status [<workdir>]                               the state of every row
plan_card.py handover [<project>]                             draft overview for "continue": ~/ledger/handover/<project>.md
```
- **Files and register decide the state.** Start `<task>` with the row id (`A1_screen`): files and register sources then
  link themselves. Anything else: `set --results/--files`. Computed and reviewed cannot be set by hand.
- `approve` is a note of the scientist's latest message, not a check. A row that changed after the scientist's reply, and a filter or merge added
  later, are marked on the card; ask about that row only.
- `negative` is shown only after the critic's review. `dropped` is the scientist's decision; `--status not-started` takes it back.
- A lab-analyst start gets a one-line reminder about its rows. Name the plan folder and row ids in its prompt.
- **Linked projects:** `config.json` `"linked_projects": {"NEW": ["OLD"]}`: NEW reads OLD's work as its own.
- plan.md stays the working log; it is not shown to the scientist as the plan.

## Project files
- **`<project>/data/metadata/PI_context_and_rationale.md`:** the scientist's rationale, founding observations, chosen conditions, ongoing experiments, quoted and dated. Read at start, appended in the same turn, by the main thread only. **The critic never reads it.**
- **`<project>/reports/JOURNAL.md`:** append-only. Entries for findings, explorations, syntheses and sessions, with resumption notes.
- **`<project>/reports/RESEARCH_MAP.md`:** findings by status, open questions with the finding that opened each, unaddressed signals, data inventory, suggested next steps.
- **`<project>/reports/<YYYYmmdd>_<slug>_report.md`:** the per-question report with the reviewed synthesis.

## Finding document sections (F-NNN.md, exact)
Status line, then: In short · Question · Data · Definitions and criteria · Method · Result · Interpretation (with evidence strength) · Critic review · Limits and other explanations · Builds on and used by · How to confirm · History.

## Evidence strength (one scale, everywhere)
- **strong:** effect replicated or convergent across ≥ 2 independent data types, robust to the main confounds (FIELD.md, background groups), CI well clear of the null.
- **moderate:** a clear effect in one data type with the main confounds checked; or a convergent but not independent effect.
- **weak:** suggestive, an unchecked confound, a CI near the null, or n < 3 per group.

Caps:
- significant in **no** background group separately → at most **moderate**;
- significant in **one** group only → the claim names that group;
- a contrast with an unresolved main confound → at most **weak** for magnitude claims;
- the same data were already scanned in a first look → at most **moderate**, and the claim says "seen in a first look at the same data".

Strength is not status. Status (critic-reviewed, bench-confirmed, …) is tracked in the register.

## Severity (critic)
- **critical:** changes the conclusion.
- **major:** weakens confidence materially. Must be fixed or stated as a limit.
- **minor:** completeness. Never grounds for revision on its own.

Always at least **major**:
- a definition or grouping not from the scientist's canonical file;
- a hypothesis stated as fact, causal language without a causal design, an n = 1 generalisation;
- a missing or skipped `<task>_null_result.json`;
- within-group replication missing where the predictor tracks a background group;
- a CI spanning the null — except for a pre-registered null or equivalence claim with a margin: then the CI must lie
  within ±margin (TOST), and a CI exceeding the margin is major. Any other null is reported as "not detected (power
  limit)";
- an input that is excluded, withdrawn or superseded in the register.

## Result status (register)
- **`loose`:** registered, not yet reviewed (the default for a new result).
- **`no-source`:** the source file or the experiment is missing.
- **`provisional`:** depends on an open ambiguity, an open critical check or a provisional/withdrawn input.
- **`critic_accepted`**: critic-reviewed, not confirmed.
- **`bench_confirmed` / `not_reproduced`:** the scientist's bench result.
- **`rejected`:** the critic said REJECT.
- **`superseded`:** replaced by a newer R-id (`--notes "by R-new"`).
- **`withdrawn`:** withdrawn by the scientist's decision.

Verdict → status:
- **ACCEPT, `CRITICAL_OPEN: none`** → `--status critic_accepted --review <review file>`.
- **ACCEPT with an open critical check** → `--status critic_accepted --review <review file> --critical-open "…"`; the code writes provisional.
  The main thread adds the check to plan.md, the analyst runs it, the critic reviews it. Pass →
  `--status critic_accepted --clear-critical`. Fail → REVISE or REJECT. Not runnable within the round cap (3 critic rounds per step) →
  the scientist hears "provisional, check open" (both modes).
- **REVISE** that changes numbers or the claim → a new R-id; the old one → `--status superseded --notes "by R-new"`.
  A text-only revision keeps its R-id.
- **REJECT** → `--status rejected --notes "<reason>"`.

## Register commands (`~/ledger`)
- **Result:**
  ```
  ledger_add.py result --project P --claim "<one labelled sentence>" --source <results file> --exp-ids E.. --script <path>
                [--figures a;b] [--builds-on R-..;P:F-..] [--grouping --definition-id D-..] [--critical-open "…"]
  ```
  Prints `R-NNNN`.
- **Status:**
  ```
  ledger_add.py status --id R-NNNN --status critic_accepted|provisional|bench_confirmed|not_reproduced|rejected|superseded|withdrawn
                [--critical-open "…" | --clear-critical] [--doc <F-NNN.md>] [--definition-id D-..] [--builds-on R-..;P:F-..] [--notes ...]
  ```
  A missing link is added with `--status <current status> --builds-on …`.
- **Decision:**
  ```
  ledger_add.py decision --quote "<the scientist's words>" --effect excluded|withdrawn|provisional|definition|expectation|bench_confirmed|not_reproduced|info
                [--applies-to R-..;P:F-..] [--applies-to-match "<words>"] [--replaces D-..]
  ```
- **Experiment:**
  ```
  ledger_add.py experiment --title … --raw-path … --sample-sheet-state PI-confirmed|none
  ```
- **Look-ups:**
  ```
  ledger_query.py --text …                      (this project's results)
  ledger_query.py --id R-0001,D-…,E01           (results, decisions, experiments in full; an expectation stays hidden)
  ledger_query.py --status a,b --text …         (filter on one or more statuses, comma list)
  ledger_query.py --builds-on <R-id or P:F-NNN> (results that build on it)
  ledger_query.py --decisions --text …          (hides effect=expectation rows)
  ledger_query.py --decisions --with-expectations --text …   (main thread and lab-discovery only)
  ledger_query.py --experiments --text …
  ledger_query.py --methods [--all-projects] [--text …]   (id, status, scripts; no results)
  ```
  The critic never opens `~/ledger/decisions.csv` directly and never passes `--with-expectations`.
- **After documenting:** `finding_docs.py --project P` then `ledger_check.py`. ledger_check derives `P:F-NNN` from each
  row's `doc_path`, resolves builds_on, `applies_to` and outputs against it, and flags unresolved links.

## Rules every agent keeps
- **No result is reported as true before lab-critic has reviewed it.** Analyst and discovery outputs are inputs to review, not answers.
- **No number without a named source.** Names follow FIELD.md. The scientist's own labels for groups.
- **Ambiguity:** state the options, the evidence for each and the cost of choosing wrong. Work on the independent parts only. Mark dependent results provisional and do not register them as findings.
- **Agents do not start other agents.** Each writes its own output files to the paths it is given.
- **What the critic never opens:** `vs_expectation.md`, `PI_context_and_rationale.md`, `~/ledger/decisions.csv`. In
  `data/metadata/` it reads only `canonical_*.csv`. Its register look-ups go through `ledger_query.py` without
  `--with-expectations`.
- **Definition card** (lab-data_engineer → main thread → the scientist, before the scientist confirms a definition): the scientist's words
  (path:line) and the rule; n and values per group; the |rho| of the predictor with each background group and the candidate grouping
  variable (descriptive only). A live D-id for the same entity and source is reused with one line ("using your
  definition D-…: rule, n"); ask again only if n, the source or the samples changed.
- **A live definition is never offered as an alternative.** An older or other-project rule that conflicts with a
  live D-id is mentioned only as history, in one line ("earlier you used X; your current definition D-… stands"),
  never as an option, a default or a parallel computation. The scientist's request to compare with an earlier discussion is not
  a reopening: show the difference as history and ask nothing. Only the scientist reopens a definition (`--replaces`).
- **Candidate-rule card.** Used when the scientist must choose a rule that sorts items into categories and the scientist
  has not confirmed it: a classification or scoring rule, a cut-off or window for such a call, a computed grouping. Not used for
  test thresholds (alpha, padj, the effect cut-off of a test). Those are fixed in the pre-registration and never
  chosen after seeing counts. Not used for a value in STANDARDS.md, unless the scientist asks to change it.
  1. The main thread creates the work folder and plan.md, then writes `<workdir>/candidate_rules.md`, dated. It has
     2–4 candidates, each with its exact formula and all sub-choices (unit, averaging, pooled or per group, cut-offs)
     in one line. It always includes the scientist's current or earlier rule (unless a live D-id conflicts) and the simplest
     defensible rule. A part covered by a live D-id (e.g. the scientist's site grouping) is the same in every candidate and is
     named "your definition D-…". The file holds only formulas, parameters and the source of each candidate: no
     counts, no rationale or expectation of the scientist's. A parameter is a fixed number or a one-line descriptive formula on
     the scientist's reference items (e.g. mean ± 2 SD of the scientist's controls). A candidate that needs resampling, simulation, a
     model fit or a test is a research task, not a card candidate. Write the recommendation here **before counting**,
     as a rule that depends only on the reference check, the flags and simplicity (e.g. "B; if B fails a reference,
     C"). Once counts exist, the file is not edited. After the first card, a new candidate comes only from the scientist:
     the scientist's own words, or your proposal when the scientist asks for one. Write it as a formula in a new dated section, marked
     "added after counts were seen". The card says how many rules were tried in total.
     **Working groups:** `candidate_rules.md` fixes the method, distance, the range of k (e.g. 3–12) and the rule for
     k (e.g. most stable; ties → fewer groups) before computing. The candidates are the cuts. The 2–4 limit and the
     resampling exclusion do not apply. The card shows the groups, core/border marks and the stability table. No
     outcome is computed per cut, and k is never chosen on an outcome.
  2. lab-data_engineer writes `<workdir>/candidate_rules_card.md`. For each candidate and each group the rule is
     applied to separately (e.g. each site, each time point), it gives: the count per
     category, including "unresolved"; the reference check (below); and flags. Flags are: a reference check below
     pass; a category that is not reachable in a group; a limit beyond a reviewed measurement limit (ceiling,
     floor, detection limit). Counts that answer the scientist's research question (e.g. "higher at all
     sites") are not computed. Label: "counts for your choice — not a result, not reviewed".
  3. The main thread shows the scientist one line per candidate (controls correct in x of y groups, flags, unresolved %) and the
     recommendation from step 1, naming any flag it has. The full table stays in the card file and is shown when the scientist
     asks. The scientist chooses, or names another candidate (→ new dated section). Register
     `--effect definition --quote "<rule as shown> || the scientist's reply: <words naming the scientist's choice>"`. If the scientist's reply also says
     what the result should be, register that part separately as `--effect expectation` and mark the cut with `[…]`.
  4. The chosen rule goes through pre-registration, analyst and critic as its own task (round cap below). In
     `<task>_null_hypothesis.json`: `falsification_test` = the reference check, `falsification_threshold` = its pass
     rule (if the check is "not testable" or there are no references: `falsification_test` = "none: <reason>", and
     the analyst writes `outcome: inconclusive` and runs the main analysis), `criterion` = no flag that the critic rates major, `definition_id` = the scientist's choice. The analyst's output for this
     task includes the counts that answer the scientist's research question. One critic review covers the rule and those counts.
     The scientist sees them only after ACCEPT. If the scientist asks for them per candidate earlier, say: "I show those only after the
     critic has checked the rule you chose, so the rule is not chosen by its result." If a critic REVISE changes the rule's
     formula or parameters, the changed rule goes back to the scientist as a one-candidate card (old and new counts per group,
     reference check), and the scientist confirms it as a correction (`--replaces`). A rule that the critic proposes is a new
     candidate. If the scientist changes the rule after the scientist has seen the research-question counts, register it as a correction
     with the scientist's reason. The result then says "rule changed after the counts were seen".
- **Reference check** (on the card and in the critic's review). References are items that the scientist has defined as having
  a known answer. Take their calls only from the scientist's canonical file (`data/metadata/canonical_*.csv`, with D-id), never
  from chat, literature or expected biology. Examples: an empty pot = "no growth"; two
  pots with the same treatment = "no difference". Apply the rule to them
  exactly as to the scientist's items (same unit, same averaging), separately in every group. Report, per group, the share of
  reference units that get their call. Pass = at least 90 %. A reference that sets a parameter of the same rule is "in-sample, not a
  test" and is not counted.
  **No references:** if the scientist has no item with a known answer for this rule, the card and the review say "no reference
  check: no references". This is not a failure. Fitness is then judged only on reachability and measurement limits.
  If a control with a known answer exists in the sample plan or the scientist's design but is not in a canonical file, ask the scientist in
  the same message as the candidates (default: use it), and let the card run meanwhile with that column marked
  "awaiting your yes".
- **Reachable** means that a value possible in that group (between the measurement's floor and its reviewed ceiling,
  or within the references' range) would fall in the category. A category that is reachable but empty is not a
  failure. Reachability is judged per group, on references and limits. It is never judged on counts of the scientist's items or
  on research-question counts.
- **What the critic is told about a rule's use.** One neutral purpose line: the use, plus the D-ids of the scientist's category
  definitions. Never an expected count or direction. Example: "used to call each pot small / medium / large, and
  treatments that are large at all sites; categories: D-…". Also give the R-ids of reviewed results that limit
  the same data and, for a card-chosen rule, `candidate_rules.md` and the card. A rule chosen on a dated card, with
  the scientist's choice registered, is not "a criterion chosen after seeing the data" (critic item 1). But the finding's "Limits"
  section states "rule chosen among k candidates after per-group counts" as a limit.
- **Critic rounds.**
  - `TEXT_ONLY: yes` requires all of these: every listed point gives file:line and the exact replacement text
    (old → new); numbers, method, the registered claim sentence and the evidence tier stay unchanged; no point is
    critical; `CRITICAL_OPEN` is none. These are never text-only and are never closed as a stated limit: a failed
    reference check, a category that is not reachable, a point on the registered claim sentence. Only a changed rule
    closes them, or the scientist's registered acceptance of that limit, made on the card.
  - Text-only route. The main thread copies the files to be fixed into `<workdir>/.pre_textfix/` and saves the
    checksums of all other files (`find <workdir> -type f -not -path '*/.pre_textfix/*' -exec md5sum {} +`). The
    agent the critic names applies the replacements word for word (the critic's own mechanical fixes: the main thread
    applies them). The main thread then runs `diff` against the copies and the checksums again. If only the listed
    replacements changed:
    `--status critic_accepted --review <review file> --notes "critic REVISE text-only; points 1–n applied as specified; review: <path>"`, and
    the scientist hears "critic-reviewed; wording fixes applied as the critic specified". If anything else changed: a new critic
    round.
  - At most 3 critic rounds per step. Steps are named in plan.md before the first critic round. A new step on the same
    data and question needs the scientist's yes and keeps the count. Every round counts: `_v2` tasks, new task names, reviews of a
    critical check. After the third round the scientist gets the last reviewed version with the critic's open points, with
    status `provisional --notes "critic round cap reached; open: …"`. If the last review of that version found a
    critical issue or a failed reference check, the scientist is told "not usable: <reason>". A fourth round runs only with the scientist's
    yes.
