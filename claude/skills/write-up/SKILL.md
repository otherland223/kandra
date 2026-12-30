---
name: write-up
description: Turns reviewed results into a talk, a poster, an abstract or the draft of a paper. Outline first, then figures, text and a check of every cited result. Use for e.g. "write the paper", "draft the results section", "make the poster", "prepare my talk", "update the manuscript", "which journal fits".
---

# Write-up: from reviewed results to a talk, poster or paper

Say in one line: "Write-up. I use only what is in the register and show you the outline first." The KANDRA rules apply,
rule 14 above all. No new analysis starts here. A gap becomes a question to the scientist.

A clean start hides the results that a text needs. If it is on, say so and ask before anything else.

## 1 What goes in
- Ask once, each point with a default: kind of text, readers or journal, which question or arc, length.
- `python3 ~/ledger/ledger_query.py` for the project, and the accepted `synthesis.md` files. Show one list: result, status in
  plain words, where it would go. Not reviewed, provisional or no source: "keep it with a
  mark, or leave it out?" Script or input missing: repair it first. Withdrawn, rejected, superseded or not reproduced: named in
  the list and left out, unless the scientist insists.
- Results that contradict the story are on the list too. The scientist decides about them, and the text names what was left out.
- An accepted result without a finding folder has no finished figure. Offer to have lab-documenter make the finding first.
- `python3 ~/ledger/env_snapshot.py` notes the software versions for the Methods.

## 2 Outline
`<project>/reports/<talk|poster|abstract|manuscript>_<slug>/outline.md`: the message in one sentence, the sections, under each the
R-ids that carry it, and the figures with their source. Wait for the yes of the scientist.

## 3 Figures
lab-documenter builds figures with several panels from the figures of the findings (its section "Composite figures"). No panel
is drawn from memory, and no number in a caption is typed without its file.

## 4 Text
`draft_v1.md` in the same folder. For a paper: Abstract, Introduction, Methods, Results, Discussion, Limitations, Figures,
References. You write it, section by section.
- Every sentence that states a result ends with its id, for example `[R-0012]`. One id each, never a range. Numbers are copied from the result files.
- The strength of the words follows the evidence: causal verbs only for causal designs, a hypothesis is called one, "critic-reviewed"
  is not "confirmed".
- Methods come from the scripts that ran and the decisions, exclusions with their reason included.
- Limitations come from the "Limits" of the findings and the dissenting signals of the synthesis.
<!-- @relation(R-AI-10, scope=line) -->
- A reference only for a source that was opened. Otherwise write `[citation needed]`. Never invent one.

## 5 Check
1. `python3 ~/ledger/ledger_query.py --cited-in <draft>` lists each cited result with its status, and the lines of Abstract and
   Results that have a number but no id. Repair the draft until only agreed marks are left. It finds many gaps
   and not all, so read the draft yourself too.
2. lab-critic reviews the draft as a text: claims that go further than their result, missing alternatives, missing limits. Give it
   the path `<folder>/draft_v1_critic_review.md` and the list of marks that the scientist agreed to. REVISE: make
   the corrections, also the wording ones, then **lab-critic reads the whole draft again** and writes
   `draft_v1_critic_review_2.md`. At most 3 rounds, then the scientist gets the draft with the open points named. After ACCEPT
   change nothing more. Corrections that come with an ACCEPT wait for the next version, or they are made and the critic reads once more. The scientist sees the text only after this (rule 1). Say how many rounds there were.
3. Register it: `python3 ~/ledger/ledger_add.py output --type manuscript --title "…" --file <draft> --cites "R-0012;R-0013" --review <the last review>`,
   If it says that the critic did not accept the draft or that it was changed afterwards, go back to 2, unless the 3 rounds are
   used up. Then tell the scientist. At the end run `python3 ~/ledger/ledger_check.py`. When a cited result falls later, the next check puts the draft on the start card.

## 6 Next version
A new version is a new file (`draft_v2.md`) that begins with the section `## Changes from v1`, which the check skips. Older ones stay.
When a result was withdrawn since, name there every sentence and figure that it carried. Register the new version with
`--replaces O01`, so that the old one is no longer watched.

## Only when the scientist asks
- **Which journal:** a table with scope, length, figure rules, cost and rules for the use of AI, each from a page that was opened.
- **Clean copy** for submission without the ids. The draft with the ids stays as the proof. Remind the scientist to name the help of
  an AI as the journal asks. The scientist is the author, checks the text and submits it. You never submit anything.
