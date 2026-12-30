> **Invented study.** This file was written by the AI in a test run. The plants, the lab and the measurements do not exist. [What this is](README.md)

# Critic review: C1_variety (R-0002 leaf area, R-0003 dry mass)
2026-12-30, critic round 1 of 3. One verdict for both results; they do not differ.

- **R-0002 (leaf area, difference detected): ACCEPT, evidence weak, exploratory.**
- **R-0003 (dry mass, not detected, power limit): ACCEPT as worded.** It is not evidence of an equal response.

## Issues
### Major, already stated as limits (closed as limits; they must stay in the finding's Limits)
1. **The outcome was known before the pre-registration.** `../20261230_open_look/exploration.md:51` (12:19) already gives, without
   bench 3, leaf area +6.7 [2.1, 11.3], 5 of 5 benches, and dry mass +0.64 [-0.03, 1.32], 4 of 5. The pre-registration
   (12:22) then sets a threshold of 4 of 5 benches and a t-test on the same 5 values. Neither could come out differently.
   `hypothesis_survives` follows from the threshold but carries no independent weight. The interpretation (lines 73-75) says that the
   pattern was seen and the p-value is too optimistic; it does not say that the same estimates and intervals were
   already computed. Fix: correction 1 below.
2. **R-0002 depends on leaving out bench 3.** Recomputed with all 6 benches: 3.60 cm2 [-5.11, 12.32], p = 0.336. The
   exclusion is the scientist's decision with a reason independent of the result (D-2026-12-30-1), so it stands and is
   not a fault. Interpretation lines 76-83 state it. It must be named wherever R-0002 is shown.
3. **Position and local conditions are not checked.** Where A and B stood within each half bench is not recorded, nor are
   temperature and drying per half bench. Interpretation lines 85-96 state it. This keeps the causal reading open.

### Minor
- Single pots: the interpretation proposes a leave-one-pot-out check; I ran it (below). The mean difference holds, the sign on bench 4
  does not. Line 61 "the direction" should mean the direction of the mean (correction 2).
- Line 69: "leaf area" is the mean of 5 leaves with an unknown choice rule, not whole-plant leaf area. Use "mean area of the measured
  leaves" in titles and texts.
- Lines 80-81: dry mass of B on bench 3 did not change (0.00 g, recomputed); only its leaf area is given.
- The results file and pre-registration cite D-2026-12-30-1; the 40-pot definition is D-2026-12-30-3. Link D-2026-12-30-3 in the
  register row. Do not edit the pre-registration.
- `ledger_query.py` shows only the first 120 characters of a claim. I read those and checked the numbers by term search, but did not see the
  full sentences. R-0002 matches 6.72, 2.13, 11.30, 0.0306; R-0003 matches 0.64, -0.03, 1.32, 0.0570 and
  "detected (power limit)". R-0002 has no match for "first look" or "exploratory".

## Mechanical corrections (C1_variety_interpretation.md; no number, call or tier changes)
1. Line 74, old: `showed this pattern before the test (`exploration.md`). The p-value is`
   new: `had already computed these same estimates and intervals without bench 3 (`exploration.md`), so the outcome of both pre-registered tests was fixed before they were written down. The p-value is`
2. Line 61, old: `- **Stable:** the direction, and an estimate`
   new: `- **Stable:** the direction of the mean difference, and an estimate`

## Checks in order
- **Register.** D-2026-12-30-1, -2 and -3 are respected. No withdrawn or rejected input. E01 is valid. Both results are provisional.
- **Pre-registration.** Null result present, written before the main results (12:25:09, 12:25:33), outcome follows from the threshold.
  The main criterion was applied as written, including "not detected (power limit)" for dry mass. See major 1.
- **Data.** The 40 clean pots match the raw files exactly (dry mass and leaf means, maximum difference 0).
- **Re-derived with separate code:**

| Trait | A minus B [95 % CI] | t (df 4) | p | BH p |
|---|---|---|---|---|
| Leaf area, cm2 | 6.72 [2.13, 11.30] | 4.07 | 0.0153 | 0.0306 |
| Dry mass, g | 0.64 [-0.03, 1.32] | 2.65 | 0.0570 | 0.0570 |

  Log-scale values also match (p 0.0180 and 0.0668). `C1_variety.py`, rerun in a scratch copy, gives byte-identical result files and tables.
- **CI coverage.** Leaf area excludes zero. Dry mass includes zero and is correctly reported as not detected, so this is not an issue.
- **Method.** The bench contrast is the right unit for this split-plot design. Bench and half-bench effects common to both varieties cancel.
  Shapiro p 0.650 and 0.456, uninformative at n = 5; the exact sign-flip p for leaf area is 0.0625, the floor. Both are disclosed.
- **Sensitivity to the error estimate (mine).** The bench contrasts vary less than pot scatter predicts (leaf area SD 3.69 against 5.92 expected;
  F = 0.39, P = 0.186, compatible with chance). With pot-level error (df 20), leaf area is 6.72 [1.19, 12.24], p = 0.0196, and dry mass
  0.64 [-0.06, 1.34], p = 0.0704. The decisions do not change; the leaf area interval is wider.
- **Leave one pot out (mine).** Leaf area estimate 5.45 to 7.98 cm2. Unadjusted p stays below 0.05 in 38 of 40 runs. Without P06 (bench 1) the CI is
  [-0.46, 11.37]; without P30 (bench 4) it is [-0.82, 12.57]. Bench 4 changes sign without P30 (-3.14) or P32 (-0.53). Dry mass 0.43 to 0.86 g.
- **Traits compared.** On the log scale, area minus mass interaction is 0.01 [-0.14, 0.17], p = 0.810. This supports the interpretation's warning not
  to say "leaf area but not dry mass".
- **Fitness for purpose.** Not applicable: no classification rule, cut-off or window.
- **Figure.** Matches the tables. The caption gives n, test, intervals, exclusion and the warning about overlapping bars.

## Strongest alternative explanation
Chance after a broad first look: 362 numbers were examined and this contrast was carried forward, with 2 pots per cell. The estimate is then
probably too large. The strongest alternative with a mechanism is position: if A stood nearer the lamp centre in the high half benches, A
received more light, and the varieties need not differ.

## Evidence strength
- R-0002: **weak**. Agrees with the interpretation.
- R-0003: no tier for a difference. Agrees.

## Causal review
1. **Assumed graph.** Light level -> leaf area, with the size of the effect set by variety. Assumed, not tested: that light and not warmth or drying acts;
   that A and B received the same light within a half bench; that the 5 leaves are comparable between varieties.
2. **Alternative graph.** Position within the half bench -> local light and warmth -> leaf area, with variety tied to position. Background confound by
   bench is unlikely, because variety and light are crossed on every bench. Reverse causation is impossible (light was set). Selection: none seen, all 40
   pots are present. A common cause such as different drying by variety stays open.
3. **Discriminability.** A position map would separate the graphs; the present data cannot. The interpretation states this as a limit and labels
   the mechanisms HYPOTHESIS.
4. **Within-group.** Contrasts are made within bench and given per bench (`tables/C1_variety_per_bench.csv`). Leaf area 5 of 5 positive, dry mass 4 of 5.

**Statistical verdict: ACCEPT** (both). The analysis is correct, reproduces exactly, and the wording follows the criterion.
**Causal verdict: plausible but not tested.** Position, warmth or drying, and leaf choice are the untested assumptions.

## Checks that would decide it
In silico:
1. Position of A and B in each half bench, if a record exists. Balanced positions argue against the alternative graph; A systematically nearer the lamp
   supports it.

Bench (only if the scientist wants it): a second run with more benches, leaf area fixed in advance as the main trait, and pot positions drawn by lot.

FIXABLE: entering the pot positions of A and B per half bench, if the scientist has a map or photo, would remove the limit "position within the half bench not checked".

VERDICT: ACCEPT
CRITICAL_OPEN: none
