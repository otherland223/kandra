> **Invented study.** This file was written by the AI in a test run. The plants, the lab and the measurements do not exist. [What this is](README.md)

# Critic review: draft_v1.md (paper draft; R-0001, R-0002, R-0003)
2026-12-30. Text review. No expected answer was in the request. All line numbers refer to `draft_v1.md`.

## In short
Every number in the draft matches its results file, and the methods match the scripts that ran. The three citations are
sound; one is worded slightly too broadly. The wording is mostly careful. Three points must be fixed before the draft is used: the abstract hides
that two of its results depend on leaving out bench 3; the position explanation for the variety result is missing;
one discussion sentence assumes that light is the cause. All are wording fixes.

## Major issues (required)

**1. The abstract does not say that a bench was left out, or that the results depend on it.** Line 7.
- Evidence: line 7 says "analysed 40 pots on five benches", but 48 pots on six benches were grown (line 17). With bench 3, the
  dry mass difference is 0.51 g [-0.17, 1.19] and the variety difference in leaf area is 3.60 cm2 [-5.11, 12.32]
  (recomputed); both miss the criterion. `F-002.md`, limit 3: "must be named wherever R-0002 is shown". The Figure 2
  caption (line 39) does not name it either.
- 1a. Line 7, old: `and analysed 40 pots on five benches.`
  new: `and analysed 40 pots on five of six benches; one bench was left out because its lamp had been broken.`
- 1b. Line 7, old: `The position of the high-light half on each bench was not recorded,`
  new: `With the left-out bench included, neither the dry mass difference between light levels nor the variety difference in leaf area would meet our criterion. The position of the high-light half on each bench was not recorded,`
- 1c. Line 39, old: `leaf area adjusted p = 0.031 [R-0002].`
  new: `leaf area adjusted p = 0.031 [R-0002]. With bench 3 included, the leaf area difference would not meet the criterion.`

**2. The pot-number point is correct but stops before its consequence for the variety result.** Line 51.
- Checked: in `pots_no_bench3.csv` (and on bench 3 in `pots_clean.csv`) numbers 1-4 of each bench are low and 5-8 high; within each half, the
  first two are A and the last two B. No exception. "Would fit a fixed layout but does not prove one" is fair.
- Missing: the draft draws the consequence only for light. If A and B had fixed places, position could also produce R-0002. This is the
  strongest alternative with a mechanism (`F-002.md`, limit 5), and the draft does not mention it.
- Example, hypothetical: if the pots stood in one row in number order, A would be at the outer end of the low half and at the inner end
  of the high half, and B the reverse. Poorer growth at the bench ends would then give a larger high-minus-low difference in
  A with identical varieties. A steady gradient along the row would cancel. The data cannot test this.
- Old: `If high light was always on the same side, a better side would give the same pattern.`
  new: `If high light was always on the same side, a better side would give the same pattern. If the varieties also had fixed places within each half, better and poorer places could make the high-minus-low difference larger in A even if the varieties respond equally.`

**3. A practical consequence that assumes light is the cause.** Line 45.
- Evidence: "a light level chosen for one variety would not automatically suit the other" needs light as the cause, which line 51 says is not
  separable. A larger difference between two levels also does not show which level suits a variety. "Gained" describes growth
  over time or a response; only one harvest was measured.
- 3a. Old: `In leaf area, A gained more than B [R-0002]. If this holds in new plants, a light level chosen for one variety would not automatically suit the other.`
  new: `In leaf area, the difference between the halves was larger in A than in B [R-0002]. If this holds in new plants and light is the cause, light levels would have to be tested for each variety separately.`
- 3b. Line 43, old: `The gain of 16 % here [R-0001]`
  new: `The difference of 16 % here [R-0001]`

## Minor issues (recommended; same wording route)
**4.** Line 53. The bold heading is too broad: with bench 3, leaf area between light levels is 6.41 cm2 [2.20, 10.62], adjusted p = 0.023
(recomputed), and still meets the criterion. On bench 3, dry mass in A was also lower on the high half (-1.56 g).
- 4a. Old: `**The results depend on leaving out bench 3.**`
  new: `**Two of the results depend on leaving out bench 3.**`
- 4b. Old: `and would not meet the criterion [R-0001]. The variety`
  new: `and would not meet the criterion; the leaf area difference between light levels would still meet it [R-0001]. The variety`
- 4c. Old: `On bench 3, leaf area in variety A was lower on the high-light half,`
  new: `On bench 3, leaf area and dry mass in variety A were lower on the high-light half,`

**5.** Line 31. "Each symbol is one half bench" is wrong for the right-hand plots, where a symbol is one bench. The caption also omits that leaf area is a mean of 5 leaves.
- 5a. Old: `Each symbol is one half bench, the mean of 4 pots. Left in each panel: lines join the halves of one bench; the axis does not start at zero. Right: high minus low per bench, and the mean with its 95 % CI.`
  new: `Leaf area is the mean of 5 leaves per pot. Left in each panel: each symbol is one half bench, the mean of 4 pots; lines join the halves of one bench; the axis does not start at zero. Right: each symbol is high minus low on one bench, beside the mean with its 95 % CI.`

**6.** Line 39. Same omission of the leaf area definition.
- Old: `Marker shape shows the bench as in Figure 1;`
  new: `Leaf area is the mean of 5 leaves per pot. Marker shape shows the bench as in Figure 1;`

**7.** Line 11. The abstract of (3) limits the statement to red varieties; the draft reads as if all six cultivars increased.
- Old: `shoot dry weight increased with light especially in the red cultivars 'Cherokee' and 'Rouxai' (3).`
  new: `shoot dry weight increased with light in red varieties, especially 'Cherokee' and 'Rouxai' (3).`

**8.** Line 52. The consequence for the p-values is missing (`F-001.md` limit 4, `F-002.md` limit 1).
- Old: `had already computed the same differences. The variety`
  new: `had already computed the same differences. The p-values are therefore too optimistic, and the differences may be overestimated. The variety`

**9.** Line 23. The sign check that ran first and the exact sign-flip test (used in line 54) are not in the methods.
- Old: `We repeated each test leaving out one bench at a time.`
  new: `Before each test we checked that at least four of the five benches had the same sign. We repeated each test leaving out one bench at a time and ran an exact sign-flip test as a check.`

No replacement needed: the text has no DATA/INFERENCE labels, which is normal for a paper; the result ids carry the status. The draft has about 1,590
words including references, so it may run over two pages with both figures. That is the scientist's choice.

## What was checked
**Register.** R-0001, R-0002 and R-0003 are critic-reviewed. The exclusion and data-set decisions (D-2026-12-30-1, -3) are respected.
No withdrawn input. The scientist's statement that sides were not recorded is D-2026-12-30-4.

**Pre-registration.** Both null results exist, with outcome `hypothesis_survives`, and follow from their thresholds. The criterion in line 23 is the
registered one. Line 23 openly says that the first look came earlier (file times 12:19 and 12:22).

**Re-derived with separate code from `pots_clean.csv`:**

| Contrast | Five benches [95 % CI] | p | With bench 3 [95 % CI] |
|---|---|---|---|
| Dry mass, high - low, g | 0.767 [0.556, 0.977] | 0.00054 | 0.509 [-0.173, 1.190] |
| Leaf area, high - low, cm2 | 7.982 [6.390, 9.574] | 0.00015 | 6.411 [2.197, 10.625] |
| Dry mass, A - B, g | 0.643 [-0.031, 1.317] | 0.0570 | 0.276 [-0.797, 1.348] |
| Leaf area, A - B, cm2 | 6.716 [2.129, 11.303] | 0.0153 (adjusted 0.0306) | 3.605 [-5.111, 12.321] |

p-values are unadjusted unless marked. Light means 420.0 and 180.4, days 10 to 20 on bench 3, the group means, percentages, 362 numbers, "two of
five" runs and the 0.0625 floor also match.

**CI coverage.** R-0001 and R-0002 exclude zero. R-0003 includes zero and is correctly written as "not detected".

**Methods against scripts.** Averaging of four pots per half bench, two pots per variety and half, both t-tests, df 4, adjustment over two traits, leave-one-out
and versions match `A1_light.py` and `C1_variety.py`. Only point 9 was missing.

**Figures.** I viewed both PNGs. Values, intervals, p-values, marker shapes, zero lines and the cut axis agree with the tables and captions, except points 5 and 6.

**References.** Titles, authors, years, volumes and article numbers match Crossref. (1) 70 % dry mass, 150 to 350, is in the abstract, for mature
plants (seedlings: 84 %). (2) 'Batavia Othilie' and the increase up to 750 are in the abstract. (3) Greenhouse and six cultivars are
in the abstract; see point 7. Apart from point 7, the draft does not say more than the sources.

**Fitness for purpose.** Not applicable: no classification rule, cut-off or window.

## Strongest alternative explanation
Light difference: a better bench side, if high light was always on the same side (stated, line 51). Variety difference: chance after a broad first
look (stated, line 52), or fixed places of A and B within the halves (missing, point 2).

## Evidence strength
- R-0001: moderate for the direction of the difference between the halves; weak as an effect of light. The draft stays within this, except point 3.
- R-0002: weak. The abstract says so.
- R-0003: no strength for a difference. The draft says so.

## Causal review
1. **Assumed graph:** light level -> dry mass and leaf area, with the size set by variety. Assumed, not tested: that light and not side, warmth or
   drying acts; that A and B had equal places.
2. **Alternative graph:** place on the bench -> local conditions -> growth, with light level and variety tied to place. Reverse causation is
   impossible, because light was set. Selection: none seen in the 40 pots; bench 3 was left out for a reason independent of the result.
3. **Discriminability:** only a position record or a new randomised run separates the graphs. The draft proposes the run (line 47).
4. **Within-group:** contrasts are made within each bench and shown per bench in both figures.

**Statistical verdict:** sound; numbers and methods are correct.
**Causal verdict:** plausible but not tested. The draft says this for light; points 2 and 3 close the remaining gaps.

## Checks that would decide it
In silico: none possible, because sides and positions were not recorded.
Bench (only if the scientist wants it): the repeat described in line 47, with light levels and pot places drawn by lot.

Points 1 to 3 are required, points 4 to 9 recommended. All can be applied word for word by the main thread. No reported number,
method, registered claim or evidence tier changes.

TEXT_ONLY: yes
VERDICT: REVISE
CRITICAL_OPEN: none
