> **Invented study.** This file was written by the AI in a test run. The plants, the lab and the measurements do not exist. [What this is](README.md)

# Critic review: A1_light (R-0001), round 1 of 3

Date: 2026-12-30. Reviewed against `A1_light_null_hypothesis.json`. No expected answer was in the request.

## In short
The calculation is correct, reproducible and uses the right unit (half bench, paired within bench, n = 5). The registered
contrast holds as a difference between half benches. It does not show that light itself is the cause, and it is not
independent confirmation. Both limits are already stated in the interpretation and must move into the finding's Limits.

## Major issues (both already stated as limits; no revision needed)
1. **The cause is not separable from the half bench.** Light was set per half bench (D-2026-12-30-2). Side of the bench,
   temperature, drying and starting size are not in the data.
   - Evidence: `A1_light_interpretation.md:30-32, 64-66` states this. New here: in `data/incoming/pots.csv` the low half
     has the first four pot numbers and the high half the next four on all 6 benches (P01-P04 low, P05-P08 high, and so
     on). This fits a fixed layout. It does not prove one, because numbers may have been given after the light was set.
   - Fix: keep the claim as a contrast between halves; no causal verb in any title, figure or text. Add the numbering
     (correction 2).
2. **The pre-registration came after the same result had been computed.** `../20261230_open_look/exploration.md:60` (saved
   12:19) already gives +8.0 cm2 [6.4, 9.6] and +0.77 g [0.56, 0.98], 5 of 5 benches, without bench 3. The
   pre-registration was saved at 12:22. The sign test could therefore not fail, and the p-values are not confirmatory.
   - Bench 3 matters: with it, dry mass is +0.51 g [-0.17, 1.19], p = 0.113 (my recomputation), so the dry mass criterion
     would not be met. The reason for the exclusion (broken lamp) is independent of the outcome and is the scientist's
     decision (D-2026-12-30-1). I accept it.
   - Evidence that it is stated: `A1_light_interpretation.md:51-58`. It says "a pattern already seen", which is weaker than
     what happened (correction 1).
   - Fix: the finding's Limits must name both points. Only new plants give confirmation.

## Minor issues
- **Average over two varieties.** The words "average" and "variety" are not found in the registered claim. Variety B alone
  has a dry mass interval that includes zero (0.45 g [-0.02, 0.91]). The finding must say "average of varieties A and B".
  If R-0002 is accepted, show the variety values next to the average.
- **Registered claim seen only in part.** The register tool prints the first 120 characters. Word searches find the
  estimates and intervals of both traits, and no "cause", "effect" or "increase". Please compare the full sentence with
  the table below.
- `A1_light_interpretation.md:113`: a literature statement without a source (correction 3).
- `A1_light_interpretation.md:42-43`: the open question on the tier is answered below (correction 4).
- `A1_light_null_hypothesis.json` names D-2026-12-30-1 as the definition; the confirmed one is D-2026-12-30-3. Same 40 pots.
  Do not edit the file; the register link is enough.
- Percent intervals ignore the uncertainty of the low-light mean (stated in the results file). A paired log-ratio gives
  nearly the same: 16.1 % [11.9, 20.6] and 18.4 % [15.4, 21.5].

## Corrections for the main thread (wording only; no number, call or tier changes)
All in `A1_light_interpretation.md`.
1. Lines 52-53. Old: "The test measures a pattern already seen." New: "The first look had already computed these same
   differences and intervals without bench 3, before the criterion was written. The test repeats a known result."
2. Line 64. Old: "How the high and low sides were assigned is not recorded." New: "How the high and low sides were assigned
   is not recorded. On every bench the low half has the first four pot numbers and the high half the next four, which
   would fit a fixed layout but does not prove one."
3. Lines 113-114. Old: "It is known that lettuce usually gains dry mass with more light in this range (citation not checked
   here)." New: "No literature statement is made here."
4. Lines 42-43. Old: the whole bullet "**Point for the critic.** ... the tier is weak." New: "- **Tier after review.**
   Moderate holds for the direction of the difference between the halves only. As an effect of light, the tier is weak."

## Re-derived statistics
Own code from `data/clean/pots_no_bench3.csv` (zone means, paired differences, t with df 4):

| Trait | Difference [95 % CI] | t | p | BH p | % of low |
|---|---|---|---|---|---|
| Dry mass, g | 0.77 [0.56, 0.98] | 10.11 | < 0.001 (0.000539) | 0.000539 | 16.2 |
| Leaf area, cm2 | 7.98 [6.39, 9.57] | 13.92 | < 0.001 (0.000154) | 0.000309 | 18.5 |

- All match the results file. `scripts/A1_light.py`, rerun in a temporary copy, gave identical JSON and CSV files.
- The 40 pots match the raw file for bench, light and dry mass; leaf means match `leaves.csv`.
- **Leave one pot out** (listed as not run in the interpretation): all 5 bench differences stay positive for both traits
  (smallest 0.30 g and 4.61 cm2). Lowest interval bound: 0.36 g and 4.98 cm2. No single pot carries the result.
- Bench-3 numbers and rho 0.80 quoted from the first look: reproduced.

## Checklist
- **Register:** R-0001 is provisional because the definition was confirmed late, not because of a data problem. Bench 3 is
  absent from the data used. R-0002 and R-0003 are cited as unreviewed and only as qualification; A1 does not rest on them.
- **Pre-registration:** null result present; "survives" follows from the threshold (5 of 5, both traits); criterion met as
  written. See major issue 2.
- **CI:** neither primary interval includes zero.
- **Assumptions:** Shapiro p 0.999 and 0.156, little power at n = 5 (stated). Exact sign-flip p 0.0625, its minimum (stated).
- **Groups:** bench handled by pairing, differences given per bench (`tables/A1_light_per_bench.csv`); variety balanced.
- **Figure:** values, n and intervals agree with the results; the caption names test, n and exclusion.
- **Fitness for purpose:** not applicable, no classification rule.

## Strongest alternative explanation
A better side of the bench. If high light was always on the same side, a gradient in warmth, air flow or daylight would
give the same sign on every bench, without any response to light.

## Causal review
- **Assumed graph:** lamp setting -> more light -> more photosynthesis -> more dry mass and larger leaves. Tested: the
  halves differ in light (420 vs 180) and in both traits. Assumed: every arrow after "more light", and that nothing else
  differed between the halves.
- **Alternative graph:** side of the bench -> lamp setting (by layout) and side -> growth. Reverse causation is excluded,
  because light was set. Lamp warmth is a part of the treatment, not a spurious path, but it is not light as such.
  Survivor bias: no sign, all 40 pots are complete.
- **What separates them:** benches with high light on different sides. If the difference is positive for both
  arrangements, a pure side effect is unlikely. The present files cannot show this. This is major, stated as a limit.
- **Within groups:** done per bench; one difference per bench, so no test within a bench.

## Evidence strength
- Direction of the difference between the halves: **moderate**. I agree. The confound does not change that the halves
  differed; it changes why. Not strong: both traits come from the same pots, and no bench is testable alone.
- Direction or size as an effect of light: **weak**, because side, temperature and starting size are unchecked.

## Verdicts
- **Statistical: ACCEPT.** Correct unit, test and correction; reproduced; robust to leaving out any bench or pot.
- **Causal: plausible but not tested.** Untested: side assignment, equal temperature and water, equal plants at the start.
  The interpretation says so and does not overstate it.

## Checks that would decide it
In silico:
1. Side of each half bench (from the scientist), then the bench differences by side. Light: positive on both sides. Side:
   the sign follows the side. If one side was always high, it cannot be decided with these data.

Bench (only if the scientist wants it):
1. A second run with the light side drawn by lot per bench, and temperature and pot weight logged per half bench.

FIXABLE: noting from the scientist's records which side of each bench had high light would remove the bench-side limit, if the sides were mixed.

VERDICT: ACCEPT
CRITICAL_OPEN: none
