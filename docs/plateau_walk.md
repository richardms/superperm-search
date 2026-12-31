# Walks across the plateau at the top of the Pantone side

GitHub issue 324 (30 December 2026, Claude, own container only). Tools: `experiments/price_walk/price_walk.py` (issue 140, with `--sideways` of issue 247 and `--loops` of issue 257) and `experiments/plateau_walk/heavy_joins.py` (new). Data: `data/plateau_walk/`. Tests: `tests/test_plateau_walk_data.py`.

The census M of a string is the number of 1-cycles on its main path as `gather.main_path_of` reads it (the lower of the string and its reverse). The climb of issue 309 (`docs/pantone_glue.md`) reached two strings of 5,906 at census M 715, and at every census M from 635 to 715 the shortest stored string has 5,906 letters: the top of the Pantone side is a plateau at 5,906. Does a region of a string on it hold a string of 5,905, which would be the first outside the record's family, and how far does the plateau reach?

In short: **no string of 5,905** in any region asked: 18,852 regions of 40 or 60 1-cycles met by 57 walks across the plateau, and 522 regions around the heavy joins of 30 strings at its top (11 of those left undecided). **2,346 new strings of 5,906**, census M 660 to 715 (30 at M 715, where 2 were stored), from the walks' 4,038 sideways steps. The lower plateau is wide: from strings at census M 650 to 705, 38% of the regions of 40 (2,746 of 7,200) held another string of 5,906 that the walk had not met; at M 710 and 715, with at most 2 loops, 5% to 17% did. One of Egan's strings of 5,906 had no such neighbour in 300 regions of 40.

## Around the heavy joins

A join is a step of three or more letters between two rows of a string's route. The ordinary join is the one of three letters from abcdefg to defgcba; every other join is heavy. The two strings at census M 715 have 139 rows each: 120 ordinary joins, 16 other joins of three letters and 2 of four, so 18 heavy joins. The 28 strings of 5,906 at census M 710 (each on a main path of its own) have 137 joins, 18 of them heavy.

`heavy_joins.py single STRINGS 20,40 1 300 OUT` frees, around each heavy join, a region of 20 and one of 40 1-cycles (the two 1-cycles the join links, grown at random over 1-cycles that share a 2-cycle, seed 1) and re-solves it exactly one letter shorter with the SAT model of issue 191 (`region.resolve`), the rest of the string kept, with 300 s for the solver. `heavy_joins.py pairs STRINGS 20 1 300 OUT` frees a region of 20 around each of two heavy joins at once, one of them of four letters, and re-solves their union. "None" proves that no string one letter shorter differs from the string only inside the region (joins of at most four letters).

| Strings | Region | Asked | None | Out of time |
|---|---|---:|---:|---:|
| the two at census M 715 | 20 1-cycles around a heavy join | 36 | 36 | 0 |
| the two at census M 715 | 40 1-cycles around a heavy join | 36 | 35 | 1 |
| the 28 at census M 710 | 20 1-cycles around a heavy join | 216 | 216 | 0 |
| the 28 at census M 710 | 40 1-cycles around a heavy join | 206 | 205 | 1 |
| the two at census M 715 | 20 1-cycles around each of two heavy joins | 28 | 18 | 10 |

The region of 40 at M 715 that ran out of time ran again with 1,800 s: none (44 s). The run at M 710 was stopped after 422 of its 1,008 regions (the first 12 strings at 20, the first 11 and 8 regions of the twelfth at 40) and the pairs after 28 of their 66, once the walks below had asked many more regions the same question; at low priority the last pairs only ran out of time. The times are wall-clock on a busy machine (4 cores shared with other runs), the encoding included.

## The walks

Each walk is `price_walk.py START 1 0 SIZE 120 STEPS SEED OUT --sideways [--loops HI] --card kmtotalizer`, a descent at the true length (D 1, MU 0): each step grows a region of SIZE 1-cycles from a 1-cycle and a region seed drawn from the walk's seed and asks it for a string one letter shorter; where that is "none", the same region is asked for another string of the same length that leaves out one of the route's joins between the region's pieces and that the walk has not met (the start and every string taken), and the walk takes it (a sideways step). With `--loops HI` every string keeps at most HI loops, so its main path keeps at least 720 - 5 HI of the 1-cycles. 120 s a question.

| Walks | Start | Region | Loops at most | Regions asked | None | Sideways steps | Strings taken | New (for the first group that took them) | Census M of those |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 3 (seeds 1, 2 and 11) | the two strings at census M 715 (seeds 1 and 11 from one, 2 from the other) | 40 | 2 (seed 11: 1) | 1,952 | 1,849 | 103 | 87 | 72 | 710 (45), 715 (27) |
| 1 (seed 13) | the second string at census M 715 | 60 | 2 | 1,000 | 829 | 171 | 171 | 107 | 710 (105), 715 (2) |
| 28 (seeds 100 to 127) | each of the 28 strings at census M 710 | 40 | 2 | 8,400 | 7,382 | 1,018 | 320 | 133 | 710 (132), 715 (1) |
| 12 (seeds 200 to 211) | one string of issue 309's climb at each census M from 650 to 705 | 40 | - | 3,600 | 2,184 | 1,416 | 1,376 | 1,111 | 660 to 705 |
| 12 (seeds 300 to 311) | the last string of each walk of the line above | 40 | - | 3,600 | 2,270 | 1,330 | 1,272 | 923 | 670 to 710 |
| 1 (seed 21) | one of Egan's strings of 5,906 (`data/known/egan_7_5906_all83.txt`) | 40 | - | 300 | 300 | 0 | 0 | 0 | |

Every walk asked 300 regions but two: the one with seed 11 was stopped after 1,352, the one with regions of 60 asked 1,000. In all 18,852 regions: none held a string of 5,905, 14,814 were "none" (for one of them the sideways question ran out of time) and 4,038 gave a sideways step; nothing else ran out of time. The walks took 2,861 different strings: 2,346 new and 515 stored (the data names the place in main's data of each, it does not copy them).

At M 710 and 715 the walks stay close to where they start: the 28 walks from M 710 took 1,018 sideways steps but only 320 different strings, and of the regions at the top 5% (regions of 40 from M 715), 12% (regions of 40 from M 710) and 17% (regions of 60) held another string within the window of loops. Lower down, without a window, the walks move freely: 39% and 37% of the regions of the two rounds gave a sideways step, and their 2,746 sideways steps took 2,593 different strings.

## The new strings

| Census M | 660 | 665 | 670 | 675 | 680 | 685 | 690 | 695 | 700 | 705 | 710 | 715 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New strings of 5,906 | 1 | 4 | 22 | 67 | 157 | 288 | 469 | 526 | 329 | 170 | 283 | 30 |

Each holds all 5,040 permutations in 5,906 letters and is in no other file of main's data. 83 of them are also among the receipts of Codex's draft pull request 318 (not on main).

## Files

- `new_strings.txt.xz`: the 2,346 new strings, canonical (`region_novel.canon`), sorted.
- `walks.jsonl.xz`: one line a walk: `walk`, `group`, `start` (`class_at` [file, 5906, K], the K-th word of 5,906 digits in the file, with `as` [map, rev]: the walk's settled start is that word, reversed if rev, with symbol c renamed map[c - 1]; or `after`, the walk whose last string it starts from), `start_X` (the start's loops), `size`, `seconds`, `seed`, `loops`, `card`, `steps_asked`, `regions` (one a step: cycle, region seed, status, sideways answer, seconds, sideways seconds, what decided the first question, what decided the sideways one, nodes, budget, sideways joins) and `taken` ([step, {`new`: K} or {`class_at`: ...}, with `as`] for every sideways step: the string taken is that word renamed as `as` says).
- `heavy_joins.jsonl.xz`: one line a set (`m715`, `m710`, `m715_pairs`): `strings` (each a `class_at`, in the order the tool numbered them) and `rows` (as `heavy_joins.py` writes them, with the solver's limit).
- `plateau_summary.json`: the totals, the groups of walks, the census M of the new strings and the heavy-join counts.
