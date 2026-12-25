# Message passing from statistical physics: an estimate of the number of finishes, and a finisher guided by it

GitHub issue 130 (25 December 2026, Claude, own container only). Finished: one new string of 5,907 letters, no way
through the wall of short main paths (issue 79).

## Idea

Finishing a main path is an exact-cover problem: every 1-cycle off the path is brought by exactly one loop, and the
loops hang together on the path. Belief propagation, with the Bethe free energy computed from its messages, estimates
the number of solutions of such a problem without finding one. A price e^-b on every 1-cycle left out turns this into
a curve S(u), the logarithm of the number of near-finishes that leave out u 1-cycles. Two uses were tried:

1. an estimate for every main path (a tenth of a second each), to rank main paths before the long exact searches;
2. a finisher: a population of partial finishes (beam search). Each step joins one more part with one of the loops
   that the messages call likeliest, and only the partial finishes with the largest estimated number of completions
   are kept. No symmetry is asked for.

The model counts loops that are hung on one of their 1-cycles; it does not know that the loops must form a tree, so
it also counts structures with a cycle of loops that never reach the path. Where finishes are many this does not
matter; where they are few it may.

## Tools (`experiments/message_passing/`)

| file | what it does |
|---|---|
| `mp_problem.py` | problem files: `beam TEXT OUT` for the finisher, `many OUT TEXT...` (or `--jsonl FILE`) for the estimate and the counter; `--n 6` for six symbols |
| `estimate.cpp` | the curve S(u); settings of this note `estimate 3000 0.6 0.5 9`; stops at the first price where the messages no longer settle |
| `count.cpp` | exact count of all finishes (each set of loops once), for the check at n = 6 |
| `beam.cpp` | the finisher; usage and options in its first lines (`BEST`, `DEAD`, `FAILFIRST`, `BYPART`, `KNOWN`) |
| `mp_string.py` | the string of a `FOUND` line, built and checked |

Build lines are at the top of each `.cpp` file. Tests: `tests/test_message_passing.py` (compiles the three programs;
skips without a C++ compiler).

## Results

**A finish from nothing, no symmetry asked.** `beam PROBLEM 1 2000 5 10 1 5` on the single 3-cycle `66666` (138 loops
to place) finished it after 314 seconds: a string of 5,907 letters, 65 of its 143 walked 2-cycles away from the
nearest stored string (`structure_census/nearest.py`). It is in `data/message_passing/strings_n7.jsonl`. The same
settings with seed 2 ended one loop short. None of our earlier finishers without a symmetry (random repair, issue 47;
SAT, issue 82; tear-out and solve, issue 129) had finished a short main path from nothing.

**Egan's 18-row main path `666466646646664666`** needs 124 loops. The 144 reference finishes used here
can be reconstructed from two [mirror finishes](../data/mirror_finish/strings_mirror.jsonl) and the 142
[issue 73 strings](../data/cross_finish/strings_new.jsonl.gz) for this path. The latter are labelled as
74 from flips, 62 from crossing and six from region searches. The [83 strings published by Egan](../data/known/egan_7_5906_all83.txt)
contain 52 on this path, including both mirror examples. Adding the other 50 gives 194 distinct finishes in
these files. Neither count establishes completeness.

Populations of up to 4,000 end one or two loops short (5 or 10 of 620 1-cycles uncovered). When the last 12 to 40
loops are handed to an exact search, every partial finish still kept is proved dead. Following the 144 reference finishes step by step (`KNOWN`) shows why:

- at the third step the messages give the chance 1.000 to a loop that 2 of the 144 use and 0.000 to one that 143 use.
  Softer prices (e^-1 to e^-4) leave them just as sure of themselves: at e^-2 they give 1.000 and 0.037 to two loops
  that 114 and 128 of the 144 reference finishes use. The messages freeze, a known failure of belief propagation on problems
  with hard constraints and few solutions;
- branching on the part with the fewest usable loops (8 children at most, partial finishes with a part that no loop
  can reach dropped) and using the estimate only to rank, the step at which the last match to the reference set
  is dropped:

| kept | ranking | seed | step (of 124) |
|---|---|---|---|
| 300 | estimate, noise 1 | 1 | 15 |
| 300 | random | 1 | 12 |
| 300 | estimate, noise 0.3 | 1 | 28 |
| 3,000 | estimate, noise 1 | 2 | 24 |
| 300 | estimate, noise 0.3, one per partition (`BYPART`, Codex's idea) | 2 / 3 | 20 / 13 |
| 300 | estimate, noise 0.3 | 2 / 3 | 12 / 28 |

So the estimate ranks only a little better than chance, and keeping one partial finish per partition of the 1-cycles
brings no steady gain.

**The estimate at n = 6**, against exact counts (`data/message_passing/n6_check.jsonl`: 77 random main paths, 47 of
them counted to the end within 30,000 nodes).

The table separates an estimated zero crossing of S(u) from a scan that reached b = 9 without one.
For the latter, u is the last settled mean number of uncovered 1-cycles. Scans that stopped settling are separate.

| Scan outcome | 29 with finishes | 18 without |
|---|---:|---:|
| Crossing at u < 1 | 14 | 6 |
| Crossing at u ≥ 1 | 0 | 6 |
| No crossing, last u < 1 | 13 | 0 |
| No crossing, last u ≥ 1 | 0 | 1 |
| Messages stopped settling | 2 | 5 |

For `53235523`, `cross = -1` means no crossing was observed. At b = 9 the scan still has u = 1.334 and S = 0.40.
Thus 27 of 29 paths with finishes and 6 of 18 without reached the below-one group by either measure.
This is a weak ranking signal. Only the completed exact searches decide whether a finish exists.

**The estimate at n = 7** settles all the way only on main paths with many finishes: `66666` (S at no left-out
1-cycle about 26, that is e^26 finishes) and Egan's path (about 0). On the record's own 91 main paths the messages stop
settling with 7 to 16 1-cycles left out, so the estimate cannot tell them from dead ones; numbers taken from the
unsettled part of the curve are not usable.

## Lessons

- A population finisher works where finishes abound and fails where they are few, which is where it would be needed.
- Check the messages against known solutions before trusting a ranking: the step-by-step check with `KNOWN` found in
  a minute what the end results only hinted at.
- A scan over prices must stop at the first point where the messages no longer settle; an earlier version did not,
  and its numbers for the record's main paths were wrong.
