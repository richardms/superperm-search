# Walking up into the band of M 420 to 600

GitHub issue 303 (30 December 2026, Claude, own container only). Tools: `experiments/between_ends/lay_up.py` and `experiments/between_ends/band_walk.py` (new), `experiments/price_walk/loop_wall.py` (issue 257) and `experiments/cross_finish/every.py` (issue 73). Data: `data/band_walk/`. Tests: `tests/test_band_walk.py` (the tools) and `tests/test_band_walk_data.py` (the data).

The census M of a string is the number of 1-cycles on its main path as `gather.main_path_of` reads it (the lower of the string and its reverse). Before this note no stored string of 5,905 to 5,916 letters had census M from 421 to 604: the record's side ends at M 420 (one string each of 5,907 and 5,908 there) and the Pantone side starts at 605 (issue 257 found strings in the band by another reading: see Against issue 257 below). This note walks up into that band from the record's side by laying the last rows of main paths anew (`lay_each.py` of issue 289) and keeping only the main paths laid with at least as many 1-cycles as a floor.

In short: **172 new strings**: 88 of 5,907 at census M 420 (where one string each of 5,907 and 5,908 was stored) and, the first stored ones above it, 61 of 5,907 at M 425, 17 of 5,907 at M 430, 2 of 5,907 at M 435, 1 of 5,908 at M 440, 2 of 5,909 at M 445, 1 of 5,910 at M 450. The walk climbs one level of M (5 1-cycles) for each letter added: at the same length every try above the top found is dead, and one letter longer a few main paths work one level higher. Laid at their own length, the stored main paths of 5,905 and 5,906 at the edge give no working main path with M 420 or more, and the 7 of 5,907 at M 410 to 420 give 27 working main paths at M 425 to 435, 24 of them laid one letter longer from the 5,906 too (only M 425 and up decided); the region re-solves of round 2 find no string with a loop fewer.

## Round 1: the edge laid anew

Each start: its last STRIP rows cut at the right end of the route and of its mirror image, every run of 1 to L rows laid back whose value is that of the rows cut plus DELTA (0: the same length, -5: one letter longer), the joins of three letters; each main path laid with at least MIN_M 1-cycles goes to `settle` with 10,000 nodes and, where that stops at its cap, to the SAT finisher (3 s); those with fewer are only counted. The value of the rows cut charges every join (Codex, pull request 302); that matters only where a cut holds a join of five or six letters, which here is one reading of one start of 5,907.

| Run | Starts | Length | STRIP | L | MIN_M | Laid | Below MIN_M | Decided | Work | M of those that work |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `r1_6` | the 28 stored main paths of 5,906 with census M 410 and 415 | 5,906 | 8 | 10 | 420 | 974,640 | 446,474 | 528,166 | 0 | - |
| `r1_5s4` | the 12 stored main paths of 5,905 with census M 400 to 410 | 5,905 | 4 | 10 | 420 | 1,628 | 310 | 1,318 | 0 | - |
| `r1_6s4` | the 56 stored main paths of 5,906 with census M 405 to 415 | 5,906 | 4 | 10 | 420 | 1,122,806 | 25,962 | 1,096,844 | 0 | - |
| `r1_56s4` | the 12 stored main paths of 5,905 with census M 400 to 410 | 5,906 | 4 | 10 | 420 | 160,083 | 24,304 | 135,779 | 0 | - |
| `r1_67s4` | the 28 stored main paths of 5,906 with census M 410 and 415 | 5,907 | 4 | 8 | 420 | 2,469,070 | 173,156 | 2,295,914 | 324 | 420: 152, 425: 140, 430: 32 |
| `r1_7s4` | the 28 stored main paths of 5,907 with census M 400 to 420: the 7 at M 410 to 420 laid | 5,907 | 4 | 10 | 425 | 2,350,002 | 176,829 | 2,173,173 | 27 | 425: 17, 430: 9, 435: 1 |

Every main path decided is dead or works: the SAT finisher left none open. Main paths work only in `r1_67s4` (one letter longer, from 28 of its 28 starts of 5,906) and `r1_7s4` (at the same length, from 4 of its 7 starts of 5,907).

`r1_7s4` laid the 7 starts nearest the band (numbers 0 to 6, in 3 lanes: `runs.json` names the file and the starts of each), from under a second to 42 minutes a start, and not the other 21, at census M 400 to 407.

## Round 3: the walk

`band_walk.py T W L STRIP CEIL OUT SRC@LEN...` keeps a pool of working main paths and lays again and again the untried one with the highest M, its DELTA taking it to the target length T, deciding only the main paths laid with M from the top found at length T plus 5 to the top plus CEIL. The first tries (`t_band1_0`, `walk7`, `walk7b`) were made with `lay_up.py` and a floor alone, the same laying. A try is one main path laid at one DELTA.

| Target length | Tries | Laid | Decided | Work | M of those that work |
|---:|---:|---:|---:|---:|---|
| 5,907 | 20 | 3,831,698 | 511,702 | 1 | 435: 1 |
| 5,908 | 4 | 1,092,718 | 575,091 | 1 | 440: 1 |
| 5,909 | 3 | 717,389 | 179,859 | 2 | 445: 2 |
| 5,910 | 3 | 2,212,697 | 1,338,935 | 1 | 450: 1 |

Each try in `runs.json` (`tries`): the main path laid, its length and M, T, DELTA, L, STRIP, the window of M decided, the counts. The climb that worked, try by try:

- from a main path of 5,907 at M 430, laid to 5,907 (M 435 to any decided): 100,720 decided, 1 work (M 435).
- from a main path of 5,907 at M 435, laid to 5,908 (M 440 to 445 decided): 131,642 decided, 1 work (M 440).
- from a main path of 5,908 at M 440, laid to 5,909 (M 445 to 450 decided): 138,971 decided, 2 work (M 445, 445).
- from a main path of 5,909 at M 445, laid to 5,910 (M 450 to 455 decided): 296,708 decided, 1 work (M 450).

## Every finish

Every different working route (283 routes, 163 main paths by their 1-cycles in order) was finished every way (`every.py`, 50 million nodes; every list is complete), each spelling on its own: 301 finishes, 172 different strings, none stored before. Other spellings of a main path add no string here.

| Length | M 420 | M 425 | M 430 | M 435 | M 440 | M 445 | M 450 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5,907 | 88 | 61 | 17 | 2 | - | - | - |
| 5,908 | - | - | - | - | 1 | - | - |
| 5,909 | - | - | - | - | - | 2 | - |
| 5,910 | - | - | - | - | - | - | 1 |

M is the census M of each new string, read both ways.

## Against issue 257

Issue 257 (`docs/band.md`) walked into the band with price walks and region re-solves and read M from the order of first occurrences (`region.route_of`; M = 720 - 5 X, X the visits to 1-cycles beyond one each). The census reads none of its strings in the band: of its 30 strings of 5,905 to 5,916 letters it reads no main path in 21, and the other 9 at M 410, 415, 420 (2), 610 (2), 615, 625 and 630. Read issue 257's way (both directions), each new string here has the same M as by the census. The shortest strings at the M of this note's strings, each read that way (issue 257: either direction):

| M | Issue 257, shortest (first occurrences) | Here, shortest |
|---:|---:|---:|
| 420 | 5,907 | 5,907 |
| 425 | 5,908 | 5,907 |
| 430 | 5,910 | 5,907 |
| 435 | 5,912 | 5,907 |
| 440 | 5,913 | 5,908 |
| 445 | 5,915 | 5,909 |
| 450 | 5,916 | 5,910 |

At 6 of these 7 values of M the strings here are shorter.

## Round 2: region re-solves

`loop_wall.py sweep START 5906 80 120 OUT --loops 60 --every 10 --seed 1 --card kmtotalizer` asked, in each of 1,656 regions (72 a start) of 23 stored strings of 5,906 at the edge (16 trees with census M 415, and 7 that are not trees, with 421 1-cycles in their kernels), for a string of at most 5,906 letters with at most 60 loops (the starts have 61) that differs from the start only inside the region: 1,656 "none".

## Files

- `band_walk_summary.json`: the starts, the runs of round 1 (laid, below the floor, verdicts, working by M), the tries of round 3, the finishes, the new strings by length and census M, `stored_in_band_before` (stored classes of 5,905 to 5,916 with census M 421 to 604 before this note: none), `frontier_before` and the region re-solves.
- `starts.jsonl.xz`: every start: its set, route, length and M; the stored ones with each class of the main path (`class_at`: file, length and place among the words of that length in the file, outside `data/corpus`) and `held_in`; the laid ones (`s7_band1`, `s7_walk0`) with the run and start or try that laid them.
- `runs.json`: round 1 (arguments, one summary a start) and round 3 (each walk and each try).
- `main_paths.jsonl.xz`: every working main path laid: run, start or try, route, M, rows, the verdicts and the loops of the finish found.
- `finishes.jsonl.xz`: every different working route once: `every`, the number of finishes and each finish's loops, length, census M and whether it is new (with its line in `new_strings.txt.xz`).
- `new_strings.txt.xz`: the new strings (canonical forms, sorted), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.
- `sweeps.jsonl.xz`: the region re-solves of round 2, one line a region, the start as file, length and place.

## How to run it again

```
python experiments/between_ends/lay_up.py s6_edge.jsonl 0 28 8 -5 4 all3 10000 3 420 r1_67s4.jsonl
python experiments/between_ends/band_walk.py 5908 10 8 4 10 walk8c.jsonl s7_walk0.jsonl@5907 r1_67s4.jsonl@5907
```

A starts file has one line a main path with its `route`; the walk's sources are files of working main paths (outputs of either tool) with their length. The scratch runs used copies of these tools.
