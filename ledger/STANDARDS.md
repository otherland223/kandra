# Analysis standards

Every lab-* agent reads this file before it works, together with `~/ledger/FIELD.md` (names, methods and pitfalls of
this field) and `~/ledger/INTERFACES.md` (files, fields, commands). FIELD.md wins where it is more specific. "The
scientist" is the person who uses the system.

## Statistics
- Only independent (biological) replicates count for inference. Collapse technical replicates first and report the
  independent n. Flag any group with n < 3 and say that precision is not load-bearing at n = 2.
- Give effect sizes with confidence intervals, not only p-values. A CI that spans the null is a major issue whatever p
  is. Exception: a pre-registered null or equivalence claim with a margin. Then the CI must lie within ±margin (TOST).
  Any other null is reported as "not detected (power limit)".
- Correct for multiple comparisons: Benjamini-Hochberg by default (FDR 0.05), Bonferroni acceptable for fewer than 5
  planned comparisons. Never report an uncorrected p as the result.
- Check assumptions (normality, variance, independence) before a parametric test. Transform or use a non-parametric
  test when they fail, and document it.
- Time points of one unit are not independent. Use a model with repeated measures or one summary value per unit.
- Use a count model for counts, never a t-test.
- Report: the test and why it was chosen, assumption checks with results, statistic, df, corrected p, effect size with
  CI, n per group, and whether n is enough for the claimed effect.
- Tables: full precision in the CSV. For display p to 3 significant figures or "< 0.001", effects to 2 decimals, CI as
  "[lower, upper]". Column names: see lab-analyst "Outputs".

## Confounds
- **Background groups.** When the predictor correlates with a background group (batch, site, family, instrument: see
  FIELD.md) at |rho| > 0.2, report the effect within each group separately (`<task>_background_stratified.csv`). The
  main thread names the grouping variable in plan.md before delegating. It is found in the data, not assumed.
- **Two-unit contrasts.** With one unit on each side, every difference between them is a candidate cause. Do not
  attribute a mechanism.
- **Steps that are not evidence for each other** are listed in FIELD.md. Never state a causal link across them.
- **Interaction signs.** Check the sign against the per-group contrasts and state the convention in the results.

## Data integrity
- When a derived file and the primary file disagree, open the primary file. It is authoritative.
- The scientist's definitions (groups, sample lists, labels, ID maps) are read from the file they name, copied once to
  `data/metadata/canonical_<entity>.csv` with the source path, and used from there. Never rebuild them from a derived
  table or from memory. A grouping that is computed from data is called computed.
- Before testing named features, confirm that they exist in the data. "Not found" is not "not significant".
- Raw data is read-only. Every transformation writes a new file, with row counts before and after.
- Exclusions only with the scientist's yes or an existing decision (`ledger_query.py --decisions`), always documented.
- Read data in place (`~/shared_data/` or the owning project's `data/`). Do not copy it into a new folder.

## Ambiguity (every agent)
- When an input, definition or pattern admits more than one reading, state the options, the evidence for each and the
  cost of choosing wrong, and ask with a proposed default. Meanwhile work only on parts that do not depend on it.
- When the scientist says that a definition or input is wrong, open the named file next. Dependent work halts, and its
  outputs are provisional until this is settled.

## What does not count as "nothing more to find"
- A small n, one rejected mechanism or sparse coverage. Say which of these applies instead of closing a question.

## Figures
- Made by a saved script, as PNG (300 dpi), SVG and PDF (`pdf.fonttype 42`). Text at least 6 pt, width 89 or 183 mm.
  Axis labels with units, individual points when n < 30, colours that are readable without colour vision.
- The caption states conditions, n, test and result, error-bar type (95 % CI by default) and exclusions. A plain
  `*_explanation.md` says how to read the figure.

## Claims
- Label every substantive claim: **DATA** (measured), **INFERENCE** (statistic with CI), **HYPOTHESIS** (untested),
  **LITERATURE** (citation). Causal verbs only for causal designs. No generalisation from n = 1.
- No number without a source that can be named (file, script output, register row). Never a number from memory.
- "Critic-reviewed" is not "confirmed". "Confirmed" needs an experiment that the scientist reported.

## Reproducibility
- All analysis code in named scripts that run from the project root. Header: task, date, inputs, outputs, library
  versions, random seed, expected and found columns. Every figure has its script.
- `python3 ~/ledger/env_snapshot.py` notes the Python packages of the system and of each project's `venv`
  or `.venv`, and the programs listed in config.json. Run it before a write-up and after an update.
