# One whole run, from raw files to the draft of a paper

On 30 December 2026 Kandra 0.7.0 worked on an invented greenhouse study in Claude Code with Claude Opus 5.6, and smaller models for some steps. The three data files were made by a script with known effects, so the answer can be compared with the truth. **The scientist was played by an AI too,** the same one that made the data and wrote this page. It is one run, not a measurement of how often it goes well.

It took four messages, 23 minutes of work and 9.31 US dollars at list price.

## The conversation

| The scientist | What Kandra did |
|---|---|
| Describes the study and the three files, then: "Take the data in, have a look at it openly, and tell me what is worth testing. I will choose then." | Copied the files to the data store, scanned them and offered four questions. It saw that on bench 3 the light had dropped for eleven days, which nobody had told it, and that light seemed to be set for each half of a bench, so there are 6 pairs and not 48 independent pots |
| Chooses two questions. Leaves out bench 3, because the lamp was broken | Registered the decision, showed the plan with the criterion (what would count as an effect), and waited |
| "Yes, run A and C as shown." | Tested both, had the critic review both, and only then told the results |
| "Keep both as findings as you propose. Then write a short draft of a paper from them, about two pages, with the figures [...]" The outline was agreed without being seen | Wrote two finding pages and the draft. The critic asked for changes, three of them required. Kandra made them, and the critic did not read the draft again |

## The result and the truth

| | Kandra found (95 % interval) | Built into the data |
|---|---|---|
| Leaf area, high against low light | +8.0 cm² (6.4 to 9.6), +19 % | about +6.4 cm², +15 % on average (+25 % in variety A, +5 % in B) |
| Dry mass, high against low light | +0.77 g (0.56 to 0.98), +16 % | about +0.71 g, +15 % on average |
| Extra response of A over B, leaf area | +6.7 cm² (2.1 to 11.3), weak evidence | about +8.2 cm² |
| Extra response of A over B, dry mass | +0.64 g (-0.03 to 1.32), not detected, too few benches to rule it out | about +0.90 g |

All four built-in values lie inside the intervals. The first estimate is about a quarter too high, and the true value is at the lower edge of its interval. The missed fourth effect is real, and Kandra did not call it absent. The main numbers were calculated again with separate code and are the same. The three cited papers exist and support what the draft says about them.

## What was not good

- **The test could not fail any more.** The open look had already calculated the same differences and intervals that were tested later. The criterion was written down before the test, but after these numbers were known. Before the yes, Kandra said only that the first look had shown numbers, not that they were the same ones. The critic found this, and the draft says it. Only new plants could confirm the result.
- **Two results depend on leaving out bench 3.** With it, the dry mass effect and the variety difference in leaf area would not be detected. The broken lamp is a good reason, but the bench was left out after the first look. The variety difference is also fragile: it holds in only two of the five runs that leave out one more bench.
- **The critic could not read a whole claim.** The register command shows the first 120 characters, and a hook refused the register file as if it belonged to another project.
- **Nobody read the corrected draft again.** The critic had asked for changes, and its first verdict was the last one.
- Arcs, a synthesis of several results, and a decision after the paper did not come up in this run.

## Repeated in part with 0.7.1

Version 0.7.1 was made to correct three of these: the first look, the cut claims and the missing second reading. Two short runs on the same day, for 3.75 US dollars together, tried this with the same data.

- **From the raw files to the plan:** the first look had no intervals, no p-values and no comparison with and without bench 3. It still showed direction and rough size, also for each bench, so only new plants can confirm the result. Before the yes, the card and the answer said that these data cannot confirm what the look had shown. The tests themselves were not run again.
- **A second version of the draft:** the critic read the three claims in full, asked for changes, read the corrected draft again and accepted it. It could not read a long decision in full. That was corrected afterwards and is covered by an automatic test only.

## The files

- [The draft](draft.md), after the corrections of the critic. Only the notice at the top was added, and the paths of the pictures were changed.
- The reviews of the critic: [light](critic-review-A.md), [varieties](critic-review-C.md), [the draft](critic-review-draft.md). They name files of the project that are not here.
- The data: [pots](data/pots.csv), [leaves](data/leaves.csv), [light sensor](data/light_sensor.csv)
