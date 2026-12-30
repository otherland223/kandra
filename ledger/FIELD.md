# Your field

Every agent reads this file before it works, together with STANDARDS.md and INTERFACES.md. Replace the examples with
the names, methods and pitfalls of your own field. The installer never overwrites your copy in `~/ledger/FIELD.md`.
The examples below come from an invented greenhouse study.

## Names and labels
- Which spelling counts, and which variants map to it. *Example: light treatments are `low` and `high`, never `L`/`H`.*
- Which reference or annotation is used. *Example: species names follow the seed supplier's list, version 3.*

## Units of replication
- What is a biological (independent) replicate, and what is only a repeated measurement of it.
  *Example: the pot is the replicate. Ten leaves from one pot are one replicate.*

## Preferred methods
| Data | Method | When its assumptions fail |
|---|---|---|
| *Example: leaf area, one value per pot* | *linear model* | *permutation test* |
| *Example: height over time* | *mixed model with time as repeated measure* | *one summary value per pot* |

## Background groups
- Which variable can explain a difference without the effect you look for.
  *Example: greenhouse bench, seed batch.* A predictor that follows one of them is reported within each group too.

## Confounds that come back
- *Example: plants harvested at the same height can differ in age. Compare the age first.*

## Steps that are not evidence for each other
- *Example: growth in a pot does not show growth in the field.*
