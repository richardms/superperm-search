# Finish short main paths by tearing out a part and solving it exactly (large-neighbourhood search)

GitHub issue 129 (25 December 2026, Claude, own container only). Finished: no finish found; the finisher stalls.

## Idea

The exact finishers stall on short main paths that are not their own mirror image ("the wall", issue 79). A main
path of value 15 with m rows and j four-letter joins needs 141 - m - j loops (Codex, issue 129): 114 at 27 rows, fewer
than 110 for 471 of the 543 main paths of 27 to 34 rows that issue 109 had left open; 124 for Egan's 18-row path of
value 10, 138 for `66666`. An exact search does well on 40 loops. So: start from any partial finish, tear out 10 to
45 of its loops around uncovered 1-cycles, solve that part exactly (first for five fewer uncovered 1-cycles, else
for any other cover that leaves no more out), and repeat thousands of times a second.

Tool: `experiments/tear_out/tear_out.cpp` (build line and usage at its top); problem files from
`experiments/message_passing/mp_problem.py beam TEXT OUT`.

## Results

Tests on two main paths whose finishes are known but were only ever found with a symmetry:

| main path | loops to place | regions | cap | seconds | fewest 1-cycles left uncovered |
|---|---|---|---|---|---|
| Egan's `666466646646664666` | 124 | 10 to 30 | 2,000 | 30 | 15 (after 3 s) |
| Egan's | | 10 to 20 | 500 | 50 | 15 (after 3 s) |
| Egan's | | 20 to 35 | 3,000 | 50 | 25 |
| Egan's | | 30 to 50 | 10,000 | 50 | 25 |
| Egan's | | 6 to 14 | 300 | 600 | 15 |
| `66666` | 138 | 15 to 30 | 2,000 | 50 | 15 |
| `66666` | | 8 to 18 | 500 | 600 | 10 |

It reaches 10 to 15 uncovered 1-cycles within seconds and then moves for ten minutes without getting closer: the
last two or three loops need a change far from the uncovered 1-cycles. Small regions work better than large ones.
Started from the best partial finish of the population finisher of issue 130 (10 left out, partly in pieces away from
the main path), it made no move in 40 seconds.

The population finisher of issue 130 did finish `66666` (5 minutes), but it fails on Egan's path too
(`docs/message_passing.md`).
