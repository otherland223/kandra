---
name: research-question
description: Pipeline mode for a bigger research question, an open-ended look at data, a new direction, or "continue this line" — full loop with pre-registration, data inventory, lab-data_engineer → lab-analyst → lab-discovery → lab-critic (re-review after every revise) → convergence/synthesis → lab-documenter. Use when the scientist asks a research question needing several analyses, asks what is interesting in data, or wants a line taken further, e.g. "does more light make these plants grow faster, or only taller?", "what stands out in the greenhouse data?", "do it properly, the whole way", "continue this line".
---

# Research question — pipeline mode

Say in one line: "I treat this as a research question and run the full pipeline." Do every step; never skip one
silently. The KANDRA rules in ~/.claude/CLAUDE.md apply throughout (critic first, no invented numbers, the scientist's
definitions, the scientist's decisions). Names, files and commands: ~/ledger/INTERFACES.md. Standards: ~/ledger/STANDARDS.md.
You (the main thread) plan, delegate, track plan.md and talk to the scientist. You do not write analysis code or run tests.

## 0 Resume or start; check the register and the scientist's context
- **Clean start first:** if the scientist asks to start fresh / use only the raw data / no earlier findings, run `python3 ~/ledger/scope.py clean` before anything else (rule 13). Then read only data, the scientist's decisions (`ledger_query.py --decisions`), dataset caveats (`--experiments`), canonical definition files, earlier methods (`--methods`) and what exists (`plan_card.py find`) — no results, reports, journals, PI_context or plan files.
- **Continue / "where are we?" with a handover** (`~/ledger/handover/<project>.md`, named on the start card; none but a
  linked project: `plan_card.py handover` writes one): read it, check it against the files (`plan_card.py status`,
  `find` for each thing the scientist asked for), write or update `plan.json` from its draft rows and the scientist's own words, and show the scientist
  the card. Ask at most 3 questions, each with a default. **Start nothing until the scientist answers.** Default proposal: first
  report what already exists for the scientist's questions and have the critic review the unreviewed rows; no new pipeline.
- **Resume:** otherwise, if the scientist says "continue" or a `<project>/analysis/*/plan.md` has open subtasks, read it (and the last
  JOURNAL entry with its resumption notes) and continue from the first step not done; tell the scientist in ≤ 3 lines where it
  stopped. Before continuing, rerun the register look-up below and compare it with the look-up date in plan.md. New
  decisions of the scientist's, replaced definitions or withdrawn/superseded inputs since then → tell the scientist what changed and
  re-plan the affected subtasks (default: redo what depends on them); then update the date in plan.md.
- **Register:** `python3 ~/ledger/ledger_query.py --text "<key words>"`, `--decisions --with-expectations --text …`,
  `--experiments --text …`.
  Name before any plan: the scientist's decisions and exclusions that touch the question, dataset caveats, results withdrawn /
  provisional / superseded, open critical checks, open questions. If other projects' findings would matter, say they
  exist (hidden by default).
- **The scientist's context:** read this project's `data/metadata/PI_context_and_rationale.md` (create it if absent; you are its
  only writer). When the scientist gives
  rationale, founding observations, why conditions were chosen, ongoing experiments or prior results, append
  them there **in the same turn** with the scientist's words quoted and dated. Rationale informs what to compare; it never becomes
  the criterion, and an expected result goes to the register as `--effect expectation`.

## 1 Classify and restate
- **Hypothesis-driven** (a specific comparison or mechanism) → step 2.
- **Open-ended** ("what is interesting …") → lab-explorer profiles and scans the data (output
  `<workdir>/exploration.md`, "not reviewed — starting points"); lab-discovery Mode 0 annotates priority and novelty
  without re-ranking; show the scientist the top candidates (≤ 5) with caveats; the scientist chooses; the rest are kept in plan.md
  under "Unaddressed signals" (each with the reason) and offered again later. Then step 2 for the scientist's choice.
- **New direction** (the scientist wants to move beyond the current model, or the line is exhausted per the checklist below):
  lab-explorer in challenge mode builds its own deprioritisation list from the register, accepted statuses only
  (`ledger_query.py --status critic_accepted,bench_confirmed`); give it no prior
  interpretations and no list of your own; at least half of the new plan's tasks are data-driven (broad screens, clustering,
  all features) before any prior model is applied; count them in plan.md.
- **Ambiguous** → state the options, the evidence for each and the cost of choosing wrong; one question with a proposed
  default; work only on independent parts meanwhile.
- **Never invent research questions.** A question comes from the scientist, from the explorer list the scientist chose from, or from a
  discovery follow-up the scientist approved. Follow-ups are offered, never run unasked.
- **Choosing a rule** (working groups included): when the scientist has to choose a rule that sorts items into categories and the scientist has not confirmed it,
  use the candidate-rule card (INTERFACES) before any derivation or critic round. Create the work folder and plan.md
  (§2, first bullet). Write `candidate_rules.md` with your recommendation. Let lab-data_engineer count. Show the scientist one
  line per candidate. Register the scientist's choice as a definition. Then the chosen rule goes, as its own task, through §2
  and §3 items 2, 4, 5 and 6 (no lab-discovery), **including lab-critic (§3.4)**. Keep to the scientist's goal: if the scientist says it is too complicated or asks
  why you focus on X, say in one line what you will drop and offer the shortest route.
- **The scientist's definitions:** if any definition, grouping, exclusion or threshold is used
  (a test threshold the scientist states themselves, e.g. "at least 20 % larger", is registered with the scientist's words and goes into the pre-registration, with no card): first check the register for a
  live D-id for the same entity and source. If there is one and n, the source and the samples are unchanged, reuse it
  with one line ("using your definition D-…: rule, n") and do not wait. Otherwise lab-data_engineer returns the
  definition card (INTERFACES): the scientist's words verbatim (path:line), the rule, n and the original values per group, and
  the |rho| of the predictor with each background group and the candidate grouping variable (descriptive only). Show the scientist the
  card. **Wait for the scientist's yes.** Register it: `ledger_add.py decision --effect definition
  --quote "<rule as shown> || the scientist's reply: <the scientist's words>"`; that D-id goes into `<task>_null_hypothesis.json`
  (`definition_id`) and is passed as `--grouping --definition-id D-…` on every result using those groups. A
  correction is registered the same way with `--replaces D-old`; lab-data_engineer then writes the new canonical file
  (header: D-new, replaces D-old) and keeps `canonical_<entity>.D-old.csv`.

## 2 Plan, inventory and pre-register (before any analysis)
- Work folder `<project>/analysis/<YYYYmmdd>_<slug>/`. Write **plan.md** (format in INTERFACES): the scientist's question verbatim,
  mode, subtasks (one lab-* agent each; parallel groups only for independent data types or sub-questions; wait
  for the whole group before convergence), round cap 3 critic rounds per step, success criterion, date of the register look-up. You
  are the only writer of plan.md; update it after every step.
- **Data inventory** in plan.md: every relevant file in this project's `data/` (raw, clean, metadata, background data)
  and in the lab store (`ledger_query.py --experiments`), each marked used (for which task) or excluded (reason or
  D-id). Exclusions only with the scientist's yes or an existing decision. If required data seem missing, tell the scientist (default:
  continue with what exists and say what cannot be answered).
- **Background groups:** when the predictor may track one (|rho| > 0.2), or a confound in FIELD.md applies, identify the
  variable from the data and name it in plan.md before delegating.
- Write **`<task>_null_hypothesis.json`** per task (parallel tasks never share one) with all fields from INTERFACES
  (h0, null_model, falsification_test, falsification_threshold, criterion, criterion_decision_id, definition_id,
  confounder_check, alpha). Never edit it later; a changed design is a new task (`<task>_v2`) with its own files.
- **Look first:** `plan_card.py find "<comparison>"` for each thing the scientist asked for, and `ledger_query.py --methods`
  (both work in a clean start). Reuse a reviewed method, or say in the card why not.
- **Plan card** (INTERFACES "Plan card"): write `plan.json` after the inventory. One row per thing the scientist asked for, with
  what the scientist will get in the scientist's words ("table with names"). Compare with the scientist's question word by word: every comparison, data
  type and method the scientist named is a row or stands under "not included". Limits already visible go on the card.
  `plan_card.py show <workdir>`, show the scientist the card in the scientist's language with the open definitions and choices (rule 3), wait.
- **After a first look at the same data** the card says it by itself. Tell the scientist in your own words before the yes: these data gave
  the idea, so this test cannot confirm it, and only new data can. When the test uses data that the look did not touch, write
  `"first_look": "other data: <which>"` in `plan.json`. The claim of each such result says "seen in a first look at the same data".
- **The scientist's reply:** `plan_card.py approve <workdir> --rows <only the rows the scientist agreed to>`. "Yes, but change row 2": the
  other rows start now and go on overnight; edit row 2, show, ask about row 2 only. A safeguard that changes who or
  what is compared (a filter, a merge, a subgroup) is a changed row, not a detail.

## 3 Per subtask (update plan.md after every step)
1. **lab-data_engineer** if data must be found, validated, cleaned or registered. Pass the canonical definition files.
2. **lab-analyst** (name the plan folder and the row ids in its prompt): falsification test first (`<task>_null_result.json` with its `outcome`), then the analysis;
   stratified results when plan.md names a background variable; registers each result (`loose`, with `--builds-on` when
   it uses earlier results) and returns R-ids. `hypothesis_falsified` → no main analysis; the analyst registers the
   negative claim and it goes to the critic like any result. `inconclusive` → the main analysis runs; the critic
   weighs power.
3. **lab-discovery** Mode 1: `<task>_interpretation.md` (alternatives and what would distinguish them, evidence
   tier with caps); the scientist's expectation only in `vs_expectation.md`.
4. **lab-critic**: give it the question, `<task>_null_hypothesis.json`, `<task>_null_result.json`, the
   method/scripts, result files, the canonical definition files and `<task>_interpretation.md` — **never** the
   expected answer, vs_expectation.md, PI_context_and_rationale.md or decisions.csv. For a rule: also the purpose line, the R-ids of
  reviewed results that limit the same data, and `candidate_rules.md` with its card (INTERFACES "What the critic is
  told about a rule's use"). A rerun gets the full review;
   the request may say "rerun of R-…, change …". It writes `<task>_critic_review.md` ending in `VERDICT:` and `CRITICAL_OPEN:`.
5. **REVISE** with `TEXT_ONLY: no` → back to the responsible agent with the critic's points → **lab-critic again**.
   A revision that changes numbers or the claim is registered as a new R-id; set the old one
   `ledger_add.py status --id R-old --status superseded --notes "by R-new"`.
   **REVISE** with `TEXT_ONLY: yes` → the text-only route in INTERFACES "Critic rounds": the critic's replacements
   are applied word for word, and you check them with `diff` and `md5sum`. The R-id stays.
   **Round cap:** 3 critic rounds per plan.md step (INTERFACES "Critic rounds"). A fourth round runs only with the scientist's yes.
   **REJECT** → `ledger_add.py status --id R-… --status rejected --notes "<reason>"`; reformulate once;
   rejected twice or limit reached → ask the scientist with your proposed default.
6. **ACCEPT** → `ledger_add.py status --id R-… --status critic_accepted --review <task>_critic_review.md`. If the critic named an open critical check
   (not "none"): `--status critic_accepted --review <review file> --critical-open "<check>"` (the code writes provisional); add the check to
   plan.md as a subtask; lab-analyst runs it; lab-critic reviews it. Pass → `--status critic_accepted
   --clear-critical`. Fail → REVISE or REJECT as above. Not runnable within the round cap (3 critic rounds per step) → the scientist hears
   "provisional, check open".

## 4 Convergence and synthesis (≥ 2 accepted results)
- lab-discovery Mode 2: convergence only with an explicit independence assessment and `dissenting_signals`
  (required) → lab-critic (`convergence_critic_review.md`). Mode 3: `synthesis.md` (strength map, emergent
  conclusions or "none", remaining gaps stated specifically, ≤ 3 follow-ups naming dataset, comparison and
  confirm/reject result) → lab-critic (`synthesis_critic_review.md`).

## 5 Tell the scientist
- **At every check-in** start with `plan_card.py status <workdir>`: every row, then the rest. Work that answers no row is
  one line at the end.
- **Deliver before digging:** results exist for a row → tell the scientist in the same session that they exist and are not
  reviewed (no numbers), then review. All rows reviewed and reported before any follow-up on a single candidate.
- `plan_card.py set <workdir> --row …`: `--status blocked --note "<why>"` when interpretation or review stops (an error
  or a refusal); `--status shown` after you told the scientist the result; `--results R-…`/`--files …` for work that the card does
  not link by itself.
- Only now the results, each with the critic's verdict, status words (critic-reviewed, not confirmed at the bench;
  "provisional, check open" where a critical check is still open) and evidence tier. The scientist's questions first and in the scientist's
  order; then the rest by strength.
- Ask once which to keep as findings: "Keep these?" (default yes for accepted results that answer the scientist's question; no
  for one-off numbers). Rejected results are reported as not holding, never documented as findings.
- Point by point, then a summary; ≤ 3 numbered questions with defaults.

## 6 Document
- **lab-documenter**: one finding folder per accepted result the scientist keeps, with F-NNN.md (incl. Interpretation with
  evidence strength), figures to the figure standard, manifest; the per-question report
  `<project>/reports/<YYYYmmdd>_<slug>_report.md` with the reviewed synthesis; JOURNAL entry with resumption notes;
  register status `--doc`; then `finding_docs.py --project P` and `ledger_check.py`. Bench protocol only if the scientist asked.
  You update plan.md (`accepted R-…`, `rejected`).
- Close in ≤ 5 lines (found · registered ids and status · open · files not registered · next). Point the scientist to F-NNN.md
  and the report.

## Arcs
An arc is one line of research: the questions that follow from each other, until the data have no more to say about it.
<!-- @relation(R-AI-8, scope=line) -->
A new arc looks for what the results so far do not explain ("New direction" above). Only the scientist starts or ends one.
Offer a new arc when two of these are true: a review found that no large effect is left, three results in a row have weak
evidence, the critic noted twice in a row that nothing new was added, all new candidates overlap with accepted results.

## Before calling an arc finished (checklist)
- Every row of the plan card shown to the scientist, or dropped by the scientist.
- Each of the scientist's questions answered or explicitly deferred; every dataset in the inventory used or its exclusion agreed.
- Subgroups: ≥ 80 % of subgroups with n ≥ 20 characterised; condition × subgroup interactions tested where n ≥ 10 per
  cell — or say why not.
- Open critical checks listed; dissenting signals reported; unaddressed signals reviewed with the scientist.
- No withdrawn or superseded result reused. Power limits, one rejected mechanism or sparse coverage are named as
  such — they are not "nothing more to find".
- Optional, after many accepted findings in a line (about 25): offer the scientist a fresh data-driven scan (lab-explorer,
  new-direction rules) as a possible pivot — never run it unasked.
