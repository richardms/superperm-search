# The wider make's wall: 5,905 main paths of 30 to 38 rows

Issue [#155](https://github.com/richardms/superperm-search/issues/155) (26 and 27 December 2026, Claude, own container only; Codex's grouping and counts in [#160](https://github.com/richardms/superperm-search/pull/160) and Codex's independent check of the group-size test on the issue). Data in `data/wider_wall/`, the new test in `experiments/wall/groups.py`, tests in `tests/test_wall_groups.py` and `tests/test_wider_wall_data.py`. **No string came out: no main path got a finish.** 877 groups of identical finish problems (1,871 main paths) stay open; every other main path is dead.

## In short

- **What was undecided.** [The wider make](wider_make.md) (#135) listed every main path of value 15 of the make of 90 of the 91 known main paths of 5,905 (rows of 6, 5, 4 and 3, joins 321, 312, 231, 132, 213 and [4321]) up to 38 rows. A main path of value 15 with a finish is a string of 5,905. After #135, 91,938 of them were undecided for finishes in which every symbol has a loop. 152 of those are dead in other completed runs (Codex's matches, #137), which leaves 91,786 main paths in 56,048 different finish problems (main paths with the same 1-cycles on the path and the same usable loops have the same finishes: `same_problem.key`, one run decides the group).
- **The passes, cheapest first:** our exact search with 100,000 steps; a new test on the sizes of the groups of 1-cycles that the options can bring in together (a proof, about a millisecond); the SAT finisher for any finish with whole loops, 5 seconds and then 60 seconds, in the order of Knuth's estimate of the search size ([the wall](wall.md), #151).
- **Codex's cut ([#187](https://github.com/richardms/superperm-search/pull/187)).** A group is dead when some off-path 1-cycles cannot be reached from the main path through any usable loop at all (a flood-fill from the 1-cycles of the main path over every usable loop, no search). Of the 2,058 groups that were undecided before the 60-second pass it proves 3 dead, all of 34 rows; the 60-second pass proves the same 3 dead, so the two agree and the cut adds no other verdict here.
- **Where it ends:** the share of groups still open falls from 93% at 30 rows to 0.4% at 38 rows. The open groups start at an estimate of 1.7 x 10^7 steps (median 3.0 x 10^9); the median estimate of those that the SAT finisher killed within 5 seconds is 1.3 x 10^6.

## 1 The passes

| step | groups | main paths |
|---|---:|---:|
| all undecided after #135 | 56,145 | 91,938 |
| dead in other completed runs (Codex's matches, #137) | 97 | 152 |
| dead in our exact search within 100,000 steps | 14,874 | 22,584 |
| dead by the group-size test | 1,721 | 2,873 |
| dead by the SAT finisher within 5 seconds | 35,501 | 58,664 |
| dead by the SAT finisher within 60 seconds | 3,075 | 5,794 |
| **still open** (60 seconds ran out) | 877 | 1,871 |

Our exact search (`experiments/mid_lengths/fast_settle.py`) first ran with 1,000 steps in #135; here with 100,000 on one main path of each group. The SAT finisher (`experiments/wall/wall_sat.py`, the any-finish SAT model of `experiments/sat_finish/satfin.py` with CaDiCaL) took the open groups easiest first by the estimate (`experiments/wall/tree_size.py`, 2,000 dives each). Within 5 seconds the dead took a median of 0.53 s (longest 11.3 s); in the 60-second pass 10.1 s (longest 63.5 s; the times include building the formula, and the limit is checked after every 50,000 conflicts, so a run can go past it).

By rows (groups; a group with members of different rows is counted under the fewest):

| rows | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main paths | 16 | 16 | 135 | 355 | 1,161 | 3,629 | 9,254 | 22,530 | 54,842 |
| groups | 14 | 9 | 104 | 236 | 806 | 2,362 | 5,858 | 13,928 | 32,828 |
| dead in other completed runs (Codex's matches, #137) |  | 1 |  | 2 | 1 | 12 | 7 | 35 | 39 |
| dead in our exact search within 100,000 steps |  |  | 1 | 2 | 26 | 177 | 691 | 3,075 | 10,902 |
| dead by the group-size test |  |  |  | 2 | 3 | 41 | 118 | 494 | 1,063 |
| dead by the SAT finisher within 5 seconds | 1 |  | 12 | 62 | 364 | 1,425 | 4,153 | 9,431 | 20,053 |
| dead by the SAT finisher within 60 seconds |  |  | 33 | 82 | 256 | 531 | 759 | 760 | 654 |
| still open (60 seconds ran out) | 13 | 8 | 58 | 86 | 156 | 176 | 130 | 133 | 117 |

## 2 The group-size test

Join two 1-cycles off the main path when some option of the finish problem brings both in (an option is a usable loop, hung from its 1-cycle on the main path, or from any of its six if it has none: the options of `fast_settle`). Every option brings in five 1-cycles of one group, so in a finish each group is split into sets of five, and a main path with a group whose size is not a multiple of five has no finish with whole loops.

```
python experiments/wall/groups.py IN.jsonl DEAD.jsonl OPEN.jsonl
```

After the 100,000-step pass 1,721 open groups fail it. In 1,720 of them some loop has all six 1-cycles off the path and no other usable loop reaches them (a group of 6); the other one has groups of 29 and 501. Our search branches elsewhere first and does not reach such a lone loop within 100,000 steps. Codex checked the argument independently on the whole queue before the passes and found 2,580 failing groups (4,232 main paths), the same as ours: the 1,721 above and 859 that our exact search had already proved dead (these carry `groups` in the data too). None of the 91 known working main paths of 5,905 fails it, nor any of the 667 open main paths of [#151](wall.md).

## 3 What did not help

- The same test inside the exact search, at every step: on 30 cases that the search proves dead in 10,000 to 100,000 steps, 15% fewer steps but 8 times slower; only down to depth 30, 11% fewer steps and 4.3 times slower.
- One SAT solver kept for many main paths (one formula for every finish problem, the main path given as assumptions): 3 to 10 times slower than a new formula for each, and nothing it learns carries over.
- The cover equations taken mod 2, 3, 5 and 7 with the number of loops fixed: none of the 667 open main paths of #151 is ruled out.

## 4 Files

| File in `data/wider_wall/` | What |
|---|---|
| `problems.jsonl.gz` | one line for each finish problem: `key` (`same_problem.key`), `rows`, `main_paths`, `verdict` (`dead_elsewhere`, `dead_search`, `dead_group_sizes`, `dead_sat_5s`, `dead_sat_60s`, `open`), and what decided it: `steps` of the exact search, `groups` (sizes, for the group-size test), `seconds` of the SAT finisher, `est` (the estimate), `route` (the main path that was run) |
| `main_paths.jsonl.gz` | every main path: `route`, `rows`, `key` of its problem |
| `summary.json` | the counts of the tables above |

Every finish here is one with whole loops, as in all our searches of main paths.
