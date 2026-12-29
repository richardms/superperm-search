# The record's range of M at 5,905: its edges and its hole

GitHub issue 261 (28 December 2026, Claude, own container only). Tool: `experiments/price_walk/loop_wall.py sweep` (issue 257), which here may also start inside its window when the target is shorter than the start. Data: `data/record_range/`. Tests: `tests/test_price_walk_loops.py`, `tests/test_record_range_data.py`.

On the scale of issue 50 the main path of a string holds M = 720 - 5 X of the 1-cycles, X the loops (`docs/empty_middle.md`). The 98 published strings of 5,905 letters have M from 350 to 410 in steps of 5, but none has 365, and none reads with another M backwards. Is there a string of 5,905 with M of 345 or less, 365, or 415 or more? It would be a string of the record's length of a kind nobody has seen. This note finds why the published range is what it is, gives the record's main paths and every stored string of 5,906 new ends, and asks the regions around the published strings, and around the stored strings of 5,906 that already have those values of M, for one. None was found.

| M | 350 | 355 | 360 | 370 | 375 | 380 | 385 | 390 | 395 | 400 | 405 | 410 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Published strings | 2 | 4 | 2 | 4 | 12 | 16 | 8 | 2 | 8 | 16 | 16 | 8 |

## Why 350 to 410, and why not 365

The 98 strings have 28 main paths (read with `main_path_of` of `experiments/gather_corpus/gather.py`: a digit is a row of that many 1-cycles in one 2-cycle, a bracket a join other than the plain one; M read this way agrees with 720 - 5 X for every string). All of them hold one middle, the same 64 rows and joins with 334 1-cycles, and differ only in their two ends:

| End | Rows and joins | 1-cycles | Main paths | Strings |
|---|---|---:|---:|---:|
| Left | `6[312]4` | 10 | 1 | 2 |
| Left | `66[132]3` | 15 | 2 | 6 |
| Left | `466644` | 30 | 4 | 14 |
| Left | `46664[132]5[312]4` | 35 | 6 | 22 |
| Left | `46664[312]6[132]3` | 35 | 3 | 10 |
| Left | `46664[132]56[132]3` | 40 | 5 | 18 |
| Left | `46664[312]55[312]4` | 40 | 7 | 26 |
| Right | `[312]6` | 6 | 7 | 26 |
| Right | `[132]56` | 11 | 6 | 22 |
| Right | `46664` | 26 | 4 | 14 |
| Right | `[132]5[312]46664` | 31 | 5 | 18 |
| Right | `[312]6[132]36664` | 31 | 2 | 6 |
| Right | `[132]56[132]36664` | 36 | 3 | 10 |
| Right | `[312]55[312]46664` | 36 | 1 | 2 |

So M = 334 + left + right. A left end holds 10 or 15 1-cycles (short) or 30, 35 or 40 (long), a right end 6 or 11 or 26, 31 or 36: with two short ends M is 350 to 360, with a long end at least 370, and the ends allow exactly the values of M that the published strings have. 365 would need two ends that hold 31 1-cycles together, which no pair of them does; below 350 or above 410 would need an end shorter or longer than all of them. Short left ends occur only with short right ends.

A string of 5,905 outside the range or in the hole therefore needs an end of a new size or a change to the middle. The stored strings of 5,906 with those values of M show both: of the 3 classes at M 325, 3 keep only 30 to 56 of its 64 rows and joins, from one end of it, and change the rest; of the 6 classes at M 330, 6 keep only 29 to 58 of its 64 rows and joins, from one end of it, and change the rest; of the 3 classes at M 335, 3 keep only 29 to 54 of its 64 rows and joins, from one end of it, and change the rest; of the 15 classes at M 345, 15 keep only 31 to 59 of its 64 rows and joins, from one end of it, and change the rest; of the 31 classes at M 365, 31 keep only 29 to 58 of its 64 rows and joins, from one end of it, and change the rest; of the 23 classes at M 415, 12 have the whole middle with ends of 45 and 36 1-cycles, 4 have the whole middle with ends of 40 and 41 1-cycles, 7 do not read as one main path with loops. Each pays one letter more than the record for it.

## New ends for the record's middle

Is there another end? `experiments/between_ends/extend.py 5905 L 0 JOINS 100000 1 OUT STRIP` (issue 50, `docs/between_ends.md`): from each of the 91 known working main paths of 5,905 (`data/route_training_set`: the main paths above in all their spellings), cut STRIP rows off one end (each end in turn, the left one through the mirror image), lay back every way of one to L rows whose values add up to what was cut, so that the string keeps 5,905 letters, and give each main path to the exact loop solver `settle`. Joins of three letters (`all3`), or all 28 of three and four letters (`all4`).

| Rows cut | Laid back, at most | Joins | Cuts that pass a four-letter join | Main paths laid | Work | Dead | Open at 100,000 nodes | Different ones that work | Seconds |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | 3 | all3 | 0 of 182 | 182 | 49 | 133 | 0 | 28 | 6 |
| 5 | 6 | all3 | 0 of 182 | 777 | 49 | 728 | 0 | 28 | 6 |
| 8 | 10 | all3 | 42 of 182 | 3,354 | 49 | 3,303 | 2 | 28 | 24 |
| 8 | 8 | all4 | 42 of 182 | 1,451 | 49 | 1,400 | 2 | 28 | 17 |
| 10 | 12 | all3 | 56 of 182 | 5,112 | 49 | 5,061 | 2 | 28 | 43 |
| 10 | 10 | all4 | 56 of 182 | 2,177 | 49 | 2,126 | 2 | 28 | 26 |
| 12 | 14 | all3 | 182 of 182 | 17,685 | 0 | 17,683 | 2 | 0 | 138 |
| 12 | 12 | all4 | 182 of 182 | 7,931 | 49 | 7,880 | 2 | 28 | 225 |

Every main path that works is a known one (28 different ones, the main paths of the published strings, with the M they have). The 2 different main paths that `settle` left open at its node cap (one of them spelled two ways, with joins 132 and 213) are not known ones; with a bigger cap every one is dead (M 315, 56 rows, dead after 105,684 nodes; M 335, 60 rows, dead after 108,884 nodes). A cut of 12 rows with joins of three letters finds no main path that works, not even the known ones: each of its 182 cuts passes a join of four letters of the middle, which joins of three letters cannot lay back. So, by this test, the record's middle takes no end of another kind at 5,905, as far as these cuts and lengths reach.

## Ends one letter shorter for every stored string of 5,906

The same test from the other side: `data/` holds 959 classes of strings of 5,906 (`experiments/region_walk/stored_strings.py 5906`), and 772 of them read as one main path with whole 2-cycles as loops (`main_path_of`; 207 at M 100, 5 at M 105, 5 at M 110, 12 at M 120, 31 at M 130, 2 at M 140, 7 at M 150, 3 at M 160, 3 at M 325, 6 at M 330, 3 at M 335, 15 at M 345, 25 at M 350, 18 at M 355, 11 at M 360, 31 at M 365, 71 at M 370, 52 at M 375, 41 at M 380, 26 at M 385, 11 at M 390, 13 at M 395, 34 at M 400, 50 at M 405, 39 at M 410, 16 at M 415, 1 at M 635, 16 at M 640, 17 at M 645, 1 at M 650). Their main paths are in `stored_5906_main_paths.jsonl.xz`. `extend.py stored_5906_main_paths.jsonl L 5 JOINS 100000 1 OUT STRIP` cuts STRIP rows off one end of each, lays back one to L rows worth 5 more than what was cut, so that the string would have 5,905 letters, and settles each.

| Rows cut | Laid back, at most | Joins | Cuts that pass a four-letter join | Main paths laid | Work | Dead | Open at 100,000 nodes | Different ones that work | Seconds |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | 3 | all3 | 18 of 1,544 | 510 | 49 | 461 | 0 | 28 | 5 |
| 5 | 6 | all3 | 20 of 1,544 | 762 | 49 | 711 | 2 | 28 | 4 |
| 8 | 10 | all3 | 153 of 1,544 | 6,779 | 49 | 6,728 | 2 | 28 | 26 |
| 8 | 8 | all4 | 153 of 1,544 | 2,704 | 49 | 2,653 | 2 | 28 | 12 |
| 10 | 12 | all3 | 434 of 1,544 | 11,766 | 49 | 11,714 | 3 | 28 | 79 |
| 10 | 10 | all4 | 434 of 1,544 | 4,653 | 49 | 4,601 | 3 | 28 | 50 |
| 12 | 14 | all3 | 734 of 1,544 | 22,504 | 49 | 22,442 | 13 | 28 | 192 |
| 12 | 12 | all4 | 734 of 1,544 | 9,289 | 49 | 9,227 | 13 | 28 | 211 |

Every main path that works is a known one of 5,905 (28 different ones): they come from the stored strings of 5,906 that are a published string with one end a letter longer, and they are the control of the test. The 13 different main paths that `settle` left open at its node cap (one of them spelled two ways, with joins 132 and 213) are not known ones; with a bigger cap every one is dead (M 315, 56 rows, dead after 105,684 nodes; M 315, 56 rows, dead after 315,229 nodes; M 320, 57 rows, dead after 365,151 nodes; M 320, 57 rows, dead after 422,490 nodes; M 325, 58 rows, dead after 228,035 nodes; M 335, 60 rows, dead after 108,884 nodes; M 335, 60 rows, dead after 365,811 nodes; M 340, 61 rows, dead after 262,737 nodes; M 340, 61 rows, dead after 358,067 nodes; M 340, 61 rows, dead after 293,447 nodes; M 345, 62 rows, dead after 466,586 nodes; M 345, 62 rows, dead after 245,651 nodes; M 350, 63 rows, dead after 339,211 nodes). So no string of 5,905 differs from a stored string of 5,906 only in the rows cut here at one end, other than the published ones.

## Supplement: zero-row end replacements

Codex, issue [#271](https://github.com/richardms/superperm-search/issues/271). The two original tables count only **nonempty** replacements (one to L rows). When the replacement budget is zero, deleting the cut rows without adding any rows also has the desired value. This is independent of the replacement join alphabet, since there are no new joins. For example, replacing the last three rows of value −5 in a 5,906 main path by nothing increases its value by 5, giving the 5,905 level.

The following check uses the same 91 record spellings and the same 772 class-associated stored routes above, both reading directions, and every cut size in the tables. Use `extend.candidates(..., L=0, include_empty=True)` (CLI: `L=0`, positive `STRIP`, `--include-empty`), canonicalise by `extend.ident` (ordered 1-cycles, modulo reversal) and run `settle` to completion. The test in `tests/test_between_ends.py` also compares these candidates with direct truncation and score calculation.

| Rows cut | From 5,905: candidates | Dead | Known working | From 5,906: candidates | Dead | Working |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 7 | 7 | 0 | 32 | 32 | 0 |
| 5 | 13 | 0 | 13 | 2 | 2 | 0 |
| 8 | 14 | 14 | 0 | 15 | 15 | 0 |
| 10 | 0 | 0 | 0 | 9 | 9 | 0 |
| 12 | 7 | 7 | 0 | 5 | 5 | 0 |

All are decided (no node-cap verdicts). Of the 32 canonical bare truncations of 5,906 at strip 3, 24 are absent from the matching nonempty strip-3/all3 traversal. Other candidates can overlap the original tables or one another across cut sizes, so these canonical counts **must not be added** to the historical directed counts or treated as global exclusions. The thirteen working routes are all known 5,905 main paths. Thus the conclusion for the tested one-end replacements is unchanged.

## The sweeps

`loop_wall.py sweep START 5905 80 120 OUT --loops WINDOW --every 10 --seed 1 --card kmtotalizer`: from the start, 72 regions of 80 1-cycles (grown with `lagrange_sweep.region_of` from every 10th 1-cycle), each re-solved by `price_walk.resolve` at the true length (D 1, MU 0) for a string of at most 5,905 letters whose loops lie in the window; outside the region the string is kept as it is, and joins have at most four letters. "none" proves that the region holds no such string; "out of time" leaves it open.

From the published strings at the edges of the range and next to the hole (whose own loops lie outside the window, so that a string found would have another M). A published string that passes a permutation twice reads backwards as another route (`route_of` takes first occurrences), so those were swept read backwards too:

| Run | Start | Its M | Asks for | Regions | "none" | Out of time | Found | Minutes |
|---|---|---:|---|---:|---:|---:|---:|---:|
| below_78 | published 78 | 350 | M 345 or less | 72 | 67 | 5 | 0 | 15.5 |
| below_91 | published 91 | 350 | M 345 or less | 72 | 66 | 6 | 0 | 14.8 |
| below_51 | published 51 | 355 | M 345 or less | 72 | 67 | 5 | 0 | 13.7 |
| below_51_rev | published 51, backwards | 355 | M 345 or less | 72 | 71 | 1 | 0 | 5.2 |
| below_71 | published 71 | 355 | M 345 or less | 72 | 67 | 5 | 0 | 13.9 |
| below_71_rev | published 71, backwards | 355 | M 345 or less | 72 | 71 | 1 | 0 | 4.1 |
| below_75 | published 75 | 355 | M 345 or less | 72 | 66 | 6 | 0 | 15.0 |
| below_75_rev | published 75, backwards | 355 | M 345 or less | 72 | 70 | 2 | 0 | 6.1 |
| below_85 | published 85 | 355 | M 345 or less | 72 | 67 | 5 | 0 | 16.2 |
| below_85_rev | published 85, backwards | 355 | M 345 or less | 72 | 71 | 1 | 0 | 4.0 |
| hole_42 | published 42 | 360 | M 365 | 72 | 69 | 3 | 0 | 11.8 |
| hole_42_rev | published 42, backwards | 360 | M 365 | 72 | 72 | 0 | 0 | 2.8 |
| hole_68 | published 68 | 360 | M 365 | 72 | 70 | 2 | 0 | 10.3 |
| hole_68_rev | published 68, backwards | 360 | M 365 | 72 | 72 | 0 | 0 | 2.7 |
| hole_16 | published 16 | 370 | M 365 | 72 | 72 | 0 | 0 | 1.5 |
| hole_64 | published 64 | 370 | M 365 | 72 | 72 | 0 | 0 | 1.9 |
| hole_80 | published 80 | 370 | M 365 | 72 | 72 | 0 | 0 | 1.5 |
| hole_87 | published 87 | 370 | M 365 | 72 | 72 | 0 | 0 | 1.7 |
| above_7 | published 7 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.2 |
| above_7_rev | published 7, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.4 |
| above_18 | published 18 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.8 |
| above_18_rev | published 18, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.9 |
| above_19 | published 19 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.2 |
| above_23 | published 23 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.3 |
| above_24 | published 24 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.3 |
| above_24_rev | published 24, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.7 |
| above_34 | published 34 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.3 |
| above_34_rev | published 34, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.3 |
| above_67 | published 67 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.5 |
| above_67_rev | published 67, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.3 |
| above_92 | published 92 | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.9 |
| above_92_rev | published 92, backwards | 410 | M 415 or more | 72 | 72 | 0 | 0 | 1.8 |
| All | 32 sweeps | | | 2,304 | 2,262 | 42 | 0 | 164 |

Issue 257 (`docs/band.md`) had asked published 92 the same: the third step of its shedding walk, with the same regions and seed, found no string of 5,905 with fewer loops in any of its 72 regions, as `above_92` finds here.

The two strings at M 360 again, with 900 seconds a region, for the regions that ran out of time:

| Run | Start | Regions | "none" | Out of time | Found | Minutes |
|---|---|---:|---:|---:|---:|---:|
| hole_42_t900 | published 42 | 72 | 72 | 0 | 0 | 25.8 |
| hole_68_t900 | published 68 | 72 | 72 | 0 | 0 | 18.6 |

From the stored strings of 5,906 that already have M 325, 330, 335, 345, 365 and 415 (each the first line of a data file that holds its class, field `start`), asking for a string of 5,905 that keeps it: the start's own loops lie inside the window, and the target is one letter below it. The classes at M 325 to 335 lie below the edge.

| Starts | Regions of | Asks for | Regions | "none" | By the bound alone | Out of time | Found | Minutes |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 3 classes at M 325 | 80 | M 345 or less | 216 | 216 | 202 | 0 | 0 | 3 |
| 6 classes at M 330 | 80 | M 345 or less | 432 | 432 | 403 | 0 | 0 | 5 |
| 3 classes at M 335 | 80 | M 345 or less | 216 | 216 | 202 | 0 | 0 | 2 |
| 15 classes at M 345 | 80 | M 345 or less | 1,080 | 1,080 | 1,077 | 0 | 0 | 8 |
| 31 classes at M 365 | 80 | M 365 | 2,232 | 2,232 | 2,232 | 0 | 0 | 11 |
| 23 classes at M 415 | 80 | M 415 or more | 1,656 | 1,656 | 1,619 | 0 | 0 | 12 |
| 13 classes at M 365 | 150 | M 365 | 234 | 197 | 149 | 37 | 0 | 126 |

Every region from a 5,906 that the bound settled is settled for any M: the Lagrangian bound of issue 206 (`docs/lagrange_bound.md`) does not look at the loops, so it proves that no string of 5,905 letters at all differs from the 5,906 only inside the region.

## What it shows

- The published range is the arithmetic of one construction: one middle of 334 1-cycles and ends of 10, 15, 30, 35 and 40 1-cycles on the left, 6, 11, 26, 31 and 36 on the right. Its hole at 365 lies between two short ends and one long one.
- No string of 5,905 with M 345 or less, 365, or 415 or more differs from a published string only inside one of the 2,262 regions of 80 1-cycles that answered; 42 regions ran out of time (37 asked for M 345 or less, 5 asked for M 365). Asked again with 900 seconds a region, the strings at M 360 (published 42 and 68) answered "none" in every region.
- No string of 5,905 at all differs from one of the 81 stored classes of 5,906 at M 325, 330, 335, 345, 365 and 415 only inside one of the 5,735 regions of 80 1-cycles that the bound settled, and none with the M asked inside the other 97, which SAT settled; nor, with M 365, from 13 of the 31 at M 365 inside the 197 regions of 150 that answered (37 ran out of time; the other 18 starts were not asked with regions of this size).
- For the tested cut sizes, replacement widths and join alphabets, the nonempty replacements and the supplementary zero-row test at one end of the record's main paths or of the archived 5,906 paths find only published 5,905 main paths; every laid candidate is decided.
- A string of 5,905 with a new M would need a new middle, or new ends longer than these cuts; the regions here change a string only locally, so a new middle is out of their reach.

## What it does not show

- That there is no such string: a region holds a fifth or less of the 720 1-cycles, and the starts are the published strings and the stored strings of 5,906; a string of 5,905 far from all of them is not ruled out.
- Regions that ran out of time are open (`status` "time" in the rows).
- New ends were laid at one end at a time, on main paths that read as one main path with whole 2-cycles as loops; both ends at once, deeper cuts and the stored strings that do not read so are not covered.

