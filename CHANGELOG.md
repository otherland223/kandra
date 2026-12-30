# Changes

## 0.7.0, 2026-12-30

- New: a workflow for a talk, a poster or the draft of a paper, from an outline to a text in which each result carries its id.
- New: `ledger_query.py --cited-in` checks which cited results still hold and finds many of the numbers without an id. A new version of a draft can replace the old one in the register.
- Restored: the full method of the explorer, which was cut too far in 0.6.0. It searches across data types, for exceptions and for missing effects, and shows how the score is made.
- Restored: the rules of the discovery agent for independent support, synthesis and common mistakes in interpretation.
- Arcs have their name back, with signs for when one is exhausted.
- New: `env_snapshot.py` notes the installed software versions.
- README, start page and the first picture show the whole way from data to a paper.

## 0.6.0, 2026-12-30

- New: a register for results, decisions, experiments and outputs. A decision changes the status of the results that it names and of registered results that build on them.
- New: a data store with four tiers, checksums, a guard against changes and a checked backup. When a check finds a changed file, it makes the results of its experiment provisional.
- New: six agents and two workflows for Claude Code, with a critic, and "critic-reviewed" only with a written verdict.
- New: a greeting at the start of each session, and the scientist decides what the AI can see of other projects.
- New: a plan card that takes its state from files and the register.
- New: a demo that needs no account.
- New: requirements and architecture as web pages, with links to the code and the tests.

## Before the publication

Five stages were used or tested in one lab and never published, so the first public version is 0.6.0.

- 0.5, December 2026: the plan card.
- 0.4, November 2026: second round of corrections after use.
- 0.3, October 2026: first round of corrections after use.
- 0.2, October 2026: six agents, two workflows and the hooks.
- 0.1, October 2026: the register, after five rounds of design reviews.
