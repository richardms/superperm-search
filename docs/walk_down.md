# Walking down into the band of M 420 to 600 from the Pantone side

GitHub issue 308 (30 December 2026, Claude, own container only). Tools: `experiments/between_ends/lay_down.py` and `experiments/between_ends/walk_down.py` (new: `lay_up.py` and `band_walk.py` of issue 303 turned over) and `experiments/cross_finish/every.py` (issue 73). Data: `data/walk_down/`. Tests: `tests/test_walk_down.py` (the tools) and `tests/test_walk_down_data.py` (the data).

The census M of a string is the number of 1-cycles on its main path as `gather.main_path_of` reads it (the lower of the string and its reverse). No stored string of 5,905 to 5,916 letters had census M from 421 to 604 before issue 303, which walked up into that band from the record's side to strings of 5,910 at M 450 (`docs/band_walk.md`; its strings are the only stored ones in the band). The Pantone side's lowest stored main paths by the census are those of 5,906 at M 635 to 645 (138 main paths), of 5,907 at 620 to 630 (622) and of 5,908 at 605 to 615 (3, one at each); each class there is its own main path with one finish. This note lays their last rows anew keeping only the main paths laid with at most as many 1-cycles as a ceiling, then walks down from the working ones one level of M at a time.

In short: **697 new strings of 5,908** (3 at M 605, 71 at M 610, 623 at M 615), from 700 working main paths of 5,908 laid one letter longer from the 5,907 at the edge, where 3 were stored. Nothing works below M 605: not at the starts' own lengths, not one letter longer from the 5,908 at the edge, not from the working 5,908 at 5,908 and at 5,909 with M 590 to 600, and not with more rows cut from the 4 main paths at M 605 to 5,909 and 5,910. From the Pantone side the walk stops at M 605, at strings of 5,908.

## Round 1: the edge laid anew

`lay_down.py STARTS FIRST LAST L DELTA STRIP JOINS CAP SECONDS MAX_M OUT`: each start's last STRIP rows cut at the right end of the route and of its mirror image, every run of 1 to L rows laid back whose value is that of the rows cut (every join charged) plus DELTA (0: the same length, -5: one letter longer), the joins of three letters; each main path laid with at most MAX_M 1-cycles goes to `settle` with 10,000 nodes and, where that stops at its cap, to the SAT finisher (3 s); those with more are only counted. MAX_M is 5 below the lowest census M of the Pantone side's stored strings of the length laid to or shorter (630 at 5,906, 615 at 5,907, 600 at 5,908 and 5,909), except for `d7_8`, which also decides the M of the 3 stored main paths of 5,908.

| Run | Starts | Length | STRIP | L | MAX_M | Laid | Above MAX_M | Decided | Work | M of those that work |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `d8_8` | the 3 stored main paths of 5,908 with census M 605 to 615 | 5,908 | 4 | 10 | 600 | 269 | 239 | 30 | 0 | - |
| `d8_9` | the 3 stored main paths of 5,908 with census M 605 to 615 | 5,909 | 4 | 10 | 600 | 3,173 | 3,018 | 155 | 0 | - |
| `d7_8` | the 622 stored main paths of 5,907 with census M 620 to 630 | 5,908 | 4 | 10 | 615 | 357,408 | 346,554 | 10,854 | 1,548 | 605: 8, 610: 152, 615: 1388 |
| `d7_7` | the 622 stored main paths of 5,907 with census M 620 to 630 | 5,907 | 4 | 10 | 615 | 29,756 | 28,274 | 1,482 | 0 | - |
| `d6_7` | the 138 stored main paths of 5,906 with census M 635 to 645 | 5,907 | 4 | 10 | 615 | 9,720 | 9,714 | 6 | 0 | - |
| `d6_6` | the 138 stored main paths of 5,906 with census M 635 to 645 | 5,906 | 4 | 10 | 630 | 715 | 715 | 0 | 0 | - |

Every main path decided is dead or works: the SAT finisher left none open. Only `d7_8` gives working main paths: 1,548 rows, 1,472 different routes, 700 main paths by their 1-cycles in order (4 at M 605, 72 at M 610, 624 at M 615). The 12 main paths it laid with M 600 are dead.

## Round 2: the walk down

`walk_down.py T W L STRIP CEIL OUT SRC@LEN...` keeps a pool of working main paths and lays again and again the untried one with the lowest M, its DELTA taking it to the target length T, deciding only the main paths laid with M from the bottom found minus CEIL to the bottom minus 5 (`settle` with 10,000 nodes, then the SAT finisher for 3 s). Both walks start from the working main paths of `d7_8` (bottom 605), with W 10, L 10, STRIP 4 and CEIL 15, so each main path laid is decided if its M is 590 to 600. Nothing worked, so the bottom stayed at 605 and each walk tried every one of the main paths once.

| Walk | Target length | Tries | Laid | Outside the window | Decided | at M 590 / 595 / 600 | Work |
|---|---:|---:|---:|---:|---:|---|---:|
| `w9` | 5,909 | 700 | 758,788 | 748,288 | 10,500 | 56 / 1,016 / 9,428 | 0 |
| `w8` | 5,908 | 700 | 63,240 | 59,944 | 3,296 | 16 / 312 / 2,968 | 0 |

The deeper tries lay the 8 working routes of 5,908 at M 605 (the 4 main paths, each in both spellings) with `band_walk.lay_try` and more rows cut or more laid back:

| Run | Target length | STRIP | L | M decided | Laid | Outside the window | Decided | Work |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| `deep_8_14_5909` | 5,909 | 8 | 14 | 590 to 600 | 20,672 | 17,844 | 2,828 | 0 |
| `deep_4_10_5910` | 5,910 | 4 | 10 | 580 to 600 | 66,120 | 62,620 | 3,500 | 0 |
| `deep_8_14_5910` | 5,910 | 8 | 14 | 580 to 600 | 229,576 | 180,456 | 49,120 | 0 |

Every one of these 69,244 main paths decided is dead (none open). These runs count dead main paths without the reason, so they do not tell apart the ones that fail the coverage condition (Codex, issue 308).

## Every finish

Every different working route (1,472 routes, 700 main paths) was finished every way (`every.py`, 50 million nodes; every list is complete), each spelling on its own: 1,472 finishes, one for each route, and the spellings of each main path give the same string: 700 different strings, 697 of them new and 3 the stored ones of the edge.

| M | 605 | 610 | 615 |
|---|---:|---:|---:|
| New strings of 5,908 | 3 | 71 | 623 |

M is the census M of each new string, read both ways; read from the order of first occurrences (issue 257's reading, both ways) each has the same M.

## Against issue 257

Issue 257 (`docs/band.md`) took loops on from the Pantone side and read M from the order of first occurrences (`region.route_of`; M = 720 - 5 X, X the visits to 1-cycles beyond one each); the census reads none of its strings in the band (`docs/band_walk.md`). Its shortest strings at the M of this note, each read that way (either direction), against the shortest strings here (census M, the same by first occurrences):

| M | Issue 257, shortest (first occurrences) | Here, shortest |
|---:|---:|---:|
| 580 | 5,916 | - |
| 590 | 5,915 | - |
| 595 | 5,910 | - |
| 600 | 5,909 | - |
| 605 | 5,910 | 5,908 |
| 610 | 5,908 | 5,908 |
| 615 | 5,908 | 5,908 |
| 625 | 5,907 | - |
| 630 | 5,907 | - |

At M 605 the strings here are 2 letters shorter; at 610 and 615 they are as short. Below 605 issue 257 has, by its reading, strings of 5,915, 5,910 and 5,909 letters at M 590, 595 and 600; the walk here finds no main path there at 5,908 to 5,910 that the census would read.

## Files

- `walk_down_summary.json`: the starts, the runs of round 1 (laid, above the ceiling, decided, verdicts, working by M), the walks of round 2 and the deeper tries (laid, outside the window, decided by M), the finishes, the new strings by census M, `stored_in_band` (the shortest stored length at each census M from 421 to 604 before this note, and `stored_in_band_folders`: only `data/band_walk`), `frontier_before` (the shortest stored length at each census M from 580 to 680 that has one: nothing is stored from 580 to 600) and issue 257's shortest strings by first occurrences at M 580 to 630.
- `starts.jsonl.xz`: every start: its set, route, length and census M, each class of the main path (`class_at`: file, length and place among the words of that length in the file, outside `data/corpus`) and `held_in`.
- `runs.json`: round 1 (arguments, one summary a start), round 2 (each walk and each try) and the deeper tries (one summary a route).
- `main_paths.jsonl.xz`: every working main path laid: run, start, route, M, rows, the verdicts and the loops of the finish found.
- `finishes.jsonl.xz`: every different working route once: `every`, the number of finishes and each finish's loops, length, census M, M by first occurrences and whether it is new (with its line in `new_strings.txt.xz`).
- `new_strings.txt.xz`: the new strings (canonical forms, sorted), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.

## How to run it again

```
python experiments/between_ends/lay_down.py p7_edge.jsonl 0 622 10 -5 4 all3 10000 3 615 d7_8.jsonl
python experiments/between_ends/walk_down.py 5909 10 10 4 15 w9.jsonl d7_8.jsonl@5908
```

A starts file has one line a main path with its `route` (`starts.jsonl.xz` holds them by set); the walk's sources are files of working main paths with their length. The scratch runs used copies of these tools.
