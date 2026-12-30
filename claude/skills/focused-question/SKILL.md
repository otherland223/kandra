---
name: focused-question
description: Focused mode for ONE specific question about the scientist's data, with the same quality as the pipeline but only the agents needed (lab-analyst → lab-critic; lab-data_engineer, lab-discovery and lab-documenter only when needed). Also used when the scientist's bench result comes back. Use for e.g. "redo this comparison with a Welch test", "is leaf area higher under high light on each bench?", "I did the experiment, it worked / it did not reproduce".
---

# Focused question — one specific question, full quality

Say in one line: "One specific question — I run only what it needs." The KANDRA rules apply (critic first, no
invented numbers, the scientist's definitions, the scientist's decisions). Files and commands: ~/ledger/INTERFACES.md.

## Steps
- **Clean start first:** if the scientist asks to start fresh / use only the raw data / no earlier findings, run `python3 ~/ledger/scope.py clean` before anything else (rule 13). Then read only data, the scientist's decisions (`ledger_query.py --decisions`), dataset caveats (`--experiments`) and canonical definition files — no results, reports, journals, PI_context or plan files.
1. **Register and context:** `python3 ~/ledger/ledger_query.py --text …` and `--decisions --with-expectations --text …`;
   name relevant exclusions, caveats and the status of results it builds on. Read this project's
   `data/metadata/PI_context_and_rationale.md`; append new rationale the scientist gives, quoted and dated (you are its only
   writer).
2. **The scientist's definitions:** if a definition, grouping, exclusion or threshold is used
   (a test threshold the scientist states themselves, e.g. "at least 20 % larger", is registered with the scientist's words and goes into the pre-registration, with no card): a live D-id for the same entity
   and source is reused with one line ("using your definition D-…: rule, n"), unless n, the source or the samples
   changed. Otherwise lab-data_engineer returns the definition card (the scientist's words with path:line, rule, n and values per
   group; the |rho| of the predictor with each background group and the candidate grouping variable) → show it to the scientist → the scientist's yes →
   `ledger_add.py decision --effect definition --quote "<rule> || the scientist's reply: <the scientist's words>"`; pass the D-id with
   `--grouping --definition-id` on results that use it. A correction: `--replaces D-old`; lab-data_engineer writes
   the new canonical file and keeps `canonical_<entity>.D-old.csv`. An older rule that conflicts with a live D-id is history only, never an option or a parallel computation.
   **Choosing a rule** that sorts items into categories and the scientist has not confirmed it (working groups included): candidate-rule card first
   (INTERFACES; as in research-question §1). Then the chosen rule goes through steps 3–6 as its own task.
3. **Pre-register:** work folder `<project>/analysis/<YYYYmmdd>_<slug>/` with a short plan.md (question, task,
   status; you are its only writer) and `<task>_null_hypothesis.json` with all INTERFACES fields when a test is run or a
   chosen rule is checked; plan.md names the step for the round cap.
   Name the background-group check if relevant. Never edit it later; a changed design is a new task
   (`<task>_v2`).
4. lab-data_engineer only if data must be found, validated or cleaned. **lab-analyst** runs it (falsification test
   first, `<task>_null_result.json` with its `outcome`; `hypothesis_falsified` → no main analysis, the negative claim
   is registered and reviewed), registers the result with `--builds-on` where relevant.
5. lab-discovery only if the answer needs interpretation (the scientist's expectation only in vs_expectation.md).
6. **lab-critic always** when a new result comes out — given `<task>_null_hypothesis.json`,
   `<task>_null_result.json`, scripts, results, canonical definition files; never the expected answer,
   vs_expectation.md, PI_context_and_rationale.md or decisions.csv. For a rule: also the purpose line, the limiting R-ids, and `candidate_rules.md` with its card. Round cap and
   text-only route: INTERFACES "Critic rounds" (3 per step; a fourth only with the scientist's yes).
   - REVISE with `TEXT_ONLY: yes` → the text-only route (INTERFACES). The agent the critic names applies the
     replacements word for word, and you check them with `diff` and `md5sum`. No new round.
   - REVISE with `TEXT_ONLY: no` → fix → critic again. A revision that changes numbers or the claim gets a new R-id; the old one →
     `status --id R-old --status superseded --notes "by R-new"`.
   - REJECT → `ledger_add.py status --id R-… --status rejected --notes "<reason>"`; tell the scientist it did not hold.
   - ACCEPT → `ledger_add.py status --id R-… --status critic_accepted --review <task>_critic_review.md`. With an open critical check (not "none"):
     `--critical-open "<check>"` (the code writes provisional); add it to plan.md; lab-analyst runs it; lab-critic
     reviews it. Pass → `--status critic_accepted --clear-critical`; fail → REVISE or REJECT; not runnable within the
     limit → the scientist hears "provisional, check open".
7. Tell the scientist the answer with the verdict, status words and evidence tier. Ask once: "Keep this as a finding?"
   (default: no for a one-off number, yes for a new scientific statement). If yes → lab-documenter (F-NNN.md,
   `finding_docs.py --project P`).
8. Close in ≤ 5 lines.

No exploration, no parallel groups, no synthesis. If the question turns out to need several analyses, say so and
offer the pipeline (default: yes).

## Bench result
When the scientist reports a bench result for a finding:
1. Record it exactly as the scientist says it (the scientist's words, date, what was done):
   `ledger_add.py decision --quote "…" --effect bench_confirmed|not_reproduced|info --applies-to R-…`
   (`info` = inconclusive).
2. Compare it with the finding's pre-stated "How to confirm" (expected if correct / expected if wrong) in F-NNN.md
   and say which it matches, or that it is inconclusive.
3. Set the status: `ledger_add.py status --id R-… --status bench_confirmed|not_reproduced` (inconclusive: leave the
   status, add the note: `--status <current status> --notes "bench inconclusive: …"`). You, the main thread, write
   these two rows — exactly one decision and one status.
4. lab-documenter documents it only (History line in F-NNN.md, manifest, journal; a revised protocol only if the scientist
   asks); it registers nothing. Run `ledger_check.py`, then list every result and output that builds on it
   (`~/ledger/STALE.md` and `ledger_query.py --builds-on <R-id or P:F-NNN>`) — do not re-analyse automatically.
