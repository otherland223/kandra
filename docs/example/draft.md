> **Invented study.** This file was written by the AI in a test run. The plants, the lab and the measurements do not exist. [What this is](README.md)

# Dry mass and leaf area of two lettuce varieties on low-light and high-light bench halves

*Draft v1, 2026-12-30. [authors and affiliations to be filled in]*

## Abstract

Light intensity is a main setting in indoor lettuce production, and varieties may differ in how they respond to it. We grew two lettuce varieties for 28 days on benches with one low-light and one high-light half (mean sensor readings 180 and 420) and analysed 40 pots on five of six benches; one bench was left out because its lamp had been broken. Dry mass was 0.77 g higher on the high-light halves (95 % CI 0.56 to 0.98; +16 %) [R-0001]. Mean leaf area was 8.0 cm² higher (6.4 to 9.6; +19 %) [R-0001]. The high-minus-low difference in leaf area was 6.7 cm² larger in variety A than in variety B (2.1 to 11.3), but this evidence is weak [R-0002]. For dry mass, a difference between the varieties was not detected (0.64 g, −0.03 to 1.32) [R-0003]. With the left-out bench included, neither the dry mass difference between light levels nor the variety difference in leaf area would meet our criterion. The position of the high-light half on each bench was not recorded, so light cannot be separated from bench side. The results need a repeat with new plants.

## Introduction

More light often goes with more lettuce biomass. In the cultivar 'Rouxai', raising a fixed light level from 150 to 350 µmol m⁻² s⁻¹ increased shoot dry mass by 70 % (1). In 'Batavia Othilie', dry mass increased up to 750 µmol m⁻² s⁻¹ (2). The response may depend on the variety: in a greenhouse study with six cultivars, shoot dry weight increased with light in red varieties, especially 'Cherokee' and 'Rouxai' (3).

We asked two questions. Do dry mass and leaf area differ between low and high light? And does this difference depend on the variety?

## Methods

**Plants and design.** Lettuce (*Lactuca sativa*) of two varieties, A and B [variety names, seed source, substrate, watering, temperature and day length to be filled in], grew for 28 days in 48 pots on six benches. Light was set per half bench, one half low and one half high, and pots stayed in place. Each half bench held two pots of each variety. How the halves were assigned to the light levels and where each pot stood were not recorded.

**Exclusion.** The high-light lamp of bench 3 was broken on days 10 to 20. We left out both halves of this bench (8 pots). This decision was made after a first look at the data. The analysis uses 40 pots on five benches, 20 per light level and 10 per variety and light level.

**Measurements.** Light was read daily for each half bench. Over the five benches and 28 days, the mean reading was 180 on the low-light and 420 on the high-light halves [unit to be confirmed: µmol m⁻² s⁻¹]. Each pot gave one dry mass [plant parts and drying method to be filled in]. Leaf area is the mean of five leaves per pot [choice of leaves and measuring device to be filled in], not the area of the whole plant.

**Statistics.** The half bench is the independent unit for light. We averaged its four pots and compared high with low within each bench (two-sided paired t-test, n = 5 benches, df = 4). For the varieties, we took the high-minus-low difference of A minus that of B on each bench and tested the five values against zero (two-sided one-sample t-test, df = 4). In each analysis, p-values were adjusted for the two traits (Benjamini-Hochberg). The criterion was an adjusted p below 0.05 and a 95 % confidence interval (CI) without zero. It was written down before the tests, but after the first look had already computed the same differences. Before each test we checked that at least four of the five benches had the same sign. We repeated each test leaving out one bench at a time and ran an exact sign-flip test as a check. Analyses used Python 3.14.10 and SciPy 1.18.1.

## Results

**Dry mass and leaf area were higher on the high-light halves.** Mean dry mass was 4.73 g at low and 5.50 g at high light, a difference of 0.77 g (95 % CI 0.56 to 0.98; adjusted p < 0.001; Figure 1a) [R-0001]. Mean leaf area was 43.1 cm² at low and 51.1 cm² at high light, a difference of 8.0 cm² (6.4 to 9.6; adjusted p < 0.001; Figure 1b) [R-0001]. Both differences were positive on all five benches, and both intervals stayed above zero when any one bench was left out [R-0001].

![Figure 1](figures/F-001_light_mass_leaf_area.png)

**Figure 1. Dry mass (a) and leaf area (b) on the low-light and high-light halves of the same benches.** Leaf area is the mean of 5 leaves per pot. Left in each panel: each symbol is one half bench, the mean of 4 pots; lines join the halves of one bench; the axis does not start at zero. Right: each symbol is high minus low on one bench, beside the mean with its 95 % CI. n = 5 benches, 40 pots; bench 3 excluded (broken lamp). Paired t-test, p adjusted for two traits. [R-0001]

**The leaf area difference was larger in variety A.** Leaf area was 11.3 cm² higher at high light in A and 4.6 cm² higher in B [R-0002]. The difference between these responses was 6.7 cm² (95 % CI 2.1 to 11.3; adjusted p = 0.031; Figure 2b) [R-0002]. It was positive on all five benches, but adjusted p stayed below 0.05 in only two of the five runs with one bench left out [R-0002].

**For dry mass, a difference between the varieties was not detected.** Dry mass was 1.09 g higher at high light in A and 0.45 g higher in B; the difference was 0.64 g (95 % CI −0.03 to 1.32; adjusted p = 0.057; Figure 2a) [R-0003]. With five benches, this does not show that the varieties respond equally [R-0003].

![Figure 2](figures/F-002_variety_light_response.png)

**Figure 2. High-minus-low light difference in varieties A and B, for dry mass (a) and leaf area (b).** Each symbol is one bench, the mean of 2 pots at high minus the mean of 2 pots at low light. Leaf area is the mean of 5 leaves per pot. Marker shape shows the bench as in Figure 1; colour shows the variety. Grey lines join the varieties on one bench. Bars: mean with 95 % CI. n = 5 benches, 40 pots; bench 3 excluded. A minus B: dry mass adjusted p = 0.057 [R-0003]; leaf area adjusted p = 0.031 [R-0002]. With bench 3 included, the leaf area difference would not meet the criterion.

## Discussion

Lettuce on the high-light halves had more dry mass and larger leaves on every bench analysed [R-0001]. The direction for dry mass agrees with published work (1, 2). The difference of 16 % here [R-0001] is smaller than the 70 % reported for 'Rouxai' between 150 and 350 µmol m⁻² s⁻¹ (1), but variety, day length and growing conditions differ or are not recorded, so the sizes cannot be compared directly. Dry mass and leaf area come from the same pots and do not confirm each other.

The average hides a possible difference between the varieties. In leaf area, the difference between the halves was larger in A than in B [R-0002]. If this holds in new plants and light is the cause, light levels would have to be tested for each variety separately. The dry mass estimate points the same way but is too uncertain to decide [R-0003]. It would be wrong to conclude that the varieties differ in leaf area but not in dry mass, because the two traits were not compared with each other.

A repeat should use more benches, assign the light levels to the bench halves by lot, draw and record pot positions, log temperature in each half, and name one main trait in advance.

## Limitations

- **Light is not separable from the half bench.** Bench side, temperature, drying and plant size at the start were not recorded. Pot numbers follow the same order on every bench (low light before high, A before B), which would fit a fixed layout but does not prove one. If high light was always on the same side, a better side would give the same pattern. If the varieties also had fixed places within each half, better and poorer places could make the high-minus-low difference larger in A even if the varieties respond equally.
- **The tests are not independent confirmation.** The questions came from a first look at these data, which looked at 362 numbers and had already computed the same differences. The p-values are therefore too optimistic, and the differences may be overestimated. The variety difference in particular may be a chance pattern.
- **Two of the results depend on leaving out bench 3.** With it included, the dry mass difference between light levels is 0.51 g (95 % CI −0.17 to 1.19) and would not meet the criterion; the leaf area difference between light levels would still meet it [R-0001]. The variety difference in leaf area is then 3.6 cm² (−5.1 to 12.3) and would not meet it either [R-0002]. On bench 3, leaf area and dry mass in variety A were lower on the high-light half, which the lamp fault does not obviously explain [R-0002]. The reason for leaving the bench out, the broken lamp, does not depend on the results.
- **Few units.** Five benches cannot verify the assumptions of the t-test. An exact sign-flip test cannot go below p = 0.0625 with five benches.
- **Narrow scope.** This is one experiment with two light levels, two varieties and one harvest. It says nothing about growth rate or whole-plant leaf area.

## References

1. Kang I, Ding S, Meng Q (2026). Temporally increasing light intensity produces similar lettuce growth more efficiently than fixed high light. *Frontiers in Plant Science* 17, 1763702. doi:10.3389/fpls.2026.1763702
2. Carotti L, Graamans L, Puksic F, Butturini M, Meinen E, Heuvelink E, Stanghellini C (2021). Plant factories are heating up: hunting for the best combination of light intensity, air temperature and root-zone temperature in lettuce production. *Frontiers in Plant Science* 11, 592171. doi:10.3389/fpls.2020.592171
3. Palsha PL, van Iersel MW, Dickson RW, Seymour L, Yelton M, Ferrarezi RS (2024). Exploring leaf anthocyanin concentrations and light effects on lettuce growth. *Horticulturae* 10(5), 437. doi:10.3390/horticulturae10050437
