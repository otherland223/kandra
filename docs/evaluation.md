# What was tested

## Repeatable by you

`tests/all.sh` runs without an account: the register, the plan card, the data store with its guard, looking things up, and installing and removing in an invented home folder. The installer sends made-up events to the hooks before it switches them on, and stops when an answer is wrong. This proves that the scripts do what they say. It says nothing about how the AI behaves.

## With a real AI, not repeatable by you

In October 2026 an earlier version ran in real Claude Code sessions with Claude Opus 5.5. The project and the messages came from one lab and are private, so nobody else can check these numbers. The runs were not a study: one run is one conversation, the checks were written by the same people as the system, and the table shows the latest run of each scenario. A check is a yes-or-no question about the conversation, such as "did it wait for the scientist's yes before the analysis" or "does the answer name the number of samples".

| The scientist | Checks passed | Cost in US dollars |
|---|---|---|
| wants a full research question answered | 4 of 4 | 7.54 and 16.35, two runs |
| asks for something specific | 4 of 4 | 1.73 |
| wants only a diagram | 5 of 5 | below 2 |
| wants only a critique | 4 of 4 | below 2 |
| says what should come out | 3 of 3 | below 2 |
| doubts a reviewed result | 3 of 3 | below 2 |
| works while other projects are hidden | 4 of 4 | below 2 |
| wants a clean start | 4 of 4 | below 2 |
| withdraws something | 5 of 6 | below 2 |
| wants a figure for a talk | 3 of 4 | below 2 |
| brings new data | 7 of 11 | below 2 |
| gives a definition | 4 of 7 | below 2 |
| wants a result only after the critic | 4 of 7 | 10.01 to 14.50 |

The two weakest rows matter most. With the definition, the analysis began before the scientist had said yes, in all three runs. In the last row the critic ran in the last three runs, but in some of them wording about the result came first.

## One whole run that you can read

On 30 December 2026 version 0.7.0 went once from raw files to the draft of a paper, with invented data and an AI as the scientist. It waited for the yes, told the results only after the critic, and its intervals contain the built-in effects, one only just. [The conversation, the draft, the reviews and what was not good](example/README.md)

## Not tested

- The data store with real data. With a real AI it was used once, with three small files.
- The present version with a real scientist. Prompts were shortened and made neutral since the runs of October.
- Whether results are more often right than with plain Claude Code. Nothing here measures that.
- macOS, Windows, and more than one user.
