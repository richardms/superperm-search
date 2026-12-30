# The ridge inside the gap in M: the price walks' strings of 5,910 and 5,911 laid anew shorter

GitHub issue 289 (29 December 2026, Claude, own container only). Tools: `experiments/between_ends/lay_each.py` (new: the main paths of `extend.py`, issue 50, one start at a time, every one decided), the SAT finisher (`experiments/sat_finish/satfin.py`, issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/ridge/`. Tests: `tests/test_ridge.py`, `tests/test_ridge_data.py`.

Inside the gap in M (M: the 1-cycles on the main path) the shortest stored string is longer the lower M is. In the census reading (`gather.main_path_of`, the lower M of the two directions) of every stored class of 5,905 to 5,916 letters, the shortest stored at each M was 5,913 at M 175 to 180; 5,912 at M 185 to 200; 5,911 at M 205 to 220; 5,910 at M 225 to 235; 5,911 at M 240; 5,910 at M 245; 5,909 at M 250 to 260; 5,908 at M 265 to 275; 5,907 at M 280 to 300. Issues 277, 283 and 287 worked at the top of this ridge (5,907 down to M 280). Below, the stored strings come from the price walks (`docs/price_walk.md`, `docs/price_walk_harvest.md`). Laid anew one letter shorter, do the stored strings of 5,910 and 5,911 push the ridge down?

In short: the shortest string got shorter at 6 values of M, by one letter at M 210 to 220, 235 and 245; by two letters at M 240; one letter shorter again none of the main paths laid works. From the 143 strings of 5,910: 698 working main paths of 5,909 (M 235 to 300), **6,048 new strings of 5,909**, 140 of them at an M where the shortest stored string was longer (M 235: 3, M 240: 30, M 245: 107). From the 103 strings of 5,911: 1,531 working main paths of 5,910 (M 210 to 275), **24,970 new strings of 5,910**, 2,184 of them at an M where the shortest stored string was longer (M 210: 30, M 215: 150, M 220: 358, M 240: 1,646). One letter shorter again none of the main paths laid works: the 374 new working main paths of 5,909 with M up to 275 give 95,865 main paths of 5,908, every one dead as laid; the 106 new ones of 5,910 with M up to 225 give 15,662 main paths of 5,909, none working as laid (5 left open). Of the 1,696,442 routes written in the other data files, the 715,560 with the M of one of these were read as main paths (`extend.ident`). One of them is a working main path found here: the one of 5,910 with M 250 (laid by `u11_10`) is the main path of start 36 of `u10_9` (a stored string of 5,910), written in `data/corpus/index.jsonl`. The other working main paths are in none.

| M | Shortest stored before | Shortest now | New strings of that length |
|---:|---:|---:|---:|
| 200 | 5,912 | 5,912 | - |
| 205 | 5,911 | 5,911 | - |
| 210 | 5,911 | 5,910 | 30 |
| 215 | 5,911 | 5,910 | 150 |
| 220 | 5,911 | 5,910 | 358 |
| 225 | 5,910 | 5,910 | - |
| 230 | 5,910 | 5,910 | - |
| 235 | 5,910 | 5,909 | 3 |
| 240 | 5,911 | 5,909 | 30 |
| 245 | 5,910 | 5,909 | 107 |
| 250 | 5,909 | 5,909 | - |
| 255 | 5,909 | 5,909 | - |

The lowest working main paths:

- 5,909: `6[312]46666[4321]666646663666[312]14[312]4664666[312]14[312]4664666[312]14[312]3666466[312]24` (47 rows, M 235).
- 5,910: `6[312]46666[4321]666646662[4321]3663[4231]66664664666[312]14[312]3666466[312]24` (41 rows, M 210).

## The starts

The stored classes of 5,910 and 5,911 with census M from 175 to 299 and the standard value (a row of d 1-cycles worth d minus 5, a join of four letters minus 5; 5,910 is value -10 and 5,911 value -15), by M and route; their strings are held in `data/price_walk_harvest` (242), `data/price_walk` (4). Later runs start from one spelling of each working main path of an earlier run. The issue also listed the stored classes of 5,912 (64, M 185 to 230), 5,913 (17, M 175 to 210) and 5,914 (2, M 180 to 185); they were not laid in these runs.

| Length | Classes | M | Rows | Joins [4321] |
|---|---:|---|---|---|
| 5,910 | 143 | 225 to 290 | 44 to 58 | 45 with 0, 75 with 1, 21 with 2, 2 with 3 |
| 5,911 | 103 | 205 to 265 | 41 to 53 | 51 with 0, 35 with 1, 12 with 2, 4 with 3, 1 with 4 |

## What was run

`lay_each.py STARTS FIRST LAST 10 5 8 all3 10000 SECONDS OUT` takes one start at a time. It cuts 8 rows off one end (each end in turn, the left one through the mirror image) and lays back every run of one to 10 rows whose value is that of the rows cut plus 5 (one letter shorter), with the five joins of three letters, that lays without meeting a 1-cycle twice: the main paths `extend.py` lays. It lays each order of 1-cycles once, in the first spelling it meets; another spelling of the same 1-cycles in order can allow other pure loops (Codex on issue 292), so a main path found dead here is dead as laid, not in every spelling. `settle` decides each with 10,000 nodes, and the SAT finisher each one that `settle` leaves open, SECONDS a case. `extend.py` gives every job of every start to one pool at once and ran out of memory on starts deep inside the gap; `lay_each.py` writes each start's lines when it is done and skips the starts already in OUT, so a run can be stopped and started again. The SAT finisher had 60 s a case at first, and with 60 s it found each working main path in under a second (at most 0.7 s); the slower runs deep in the gap had 3 s, and there 798 of the 1,587 working ones it found took more than a second (at most 9.7 s). So the main paths left open were given the SAT finisher again, the first 20 of them (left open by the first runs) with 1,800 s each and the others with 60 s (at 1,800 s: 20 dead; at 60 s: 1,652 dead, 3 working, 343 still open). The 3 working on the second try have M 210 to 240 (found after 12.3 to 29.3 s). The limits are seconds of wall time on a container of four cores shared by many jobs at once, so a case often had a fraction of a core, and the finisher reads the clock only after each 50,000 conflicts, so a case can run past its limit (those left open at 3 s ran up to 15.2 s, those left open at 60 s up to 101.5 s). 343 main paths stay open (M 175 to 245).

| Run | From | To | SAT finisher | Main paths laid | Work at once | Dead at once | SAT: work | SAT: dead | SAT: open | Working main paths | Lowest M working |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| u10_9 | the stored ones of 5,910 (143) | 5,909 | 60 s (128 starts), 3 s (15 starts) | 830,117 | 36 | 798,465 | 701 | 30,646 | 269 | 698 | 235 |
| v9_8a | working ones of 5,909 from u10_9, M up to 250 (55) | 5,908 | 60 s (55 starts) | 8,112 | 0 | 7,281 | 0 | 831 | 0 | 0 | - |
| v9_8b | working ones of 5,909 from u10_9, M 255 to 275 (310) | 5,908 | 60 s (310 starts) | 85,672 | 0 | 83,532 | 0 | 2,140 | 0 | 0 | - |
| u11_10 | the stored ones of 5,911 (103) | 5,910 | 3 s (103 starts) | 2,019,176 | 31 | 1,846,811 | 1,585 | 169,031 | 1,718 | 1,531 | 210 |
| v10_9a | working ones of 5,910 from u11_10, M up to 225 (12) | 5,909 | 3 s (12 starts) | 2,369 | 0 | 1,956 | 0 | 411 | 2 | 0 | - |
| v9_8c | the other working ones of 5,909 from u10_9, M up to 275 (9) | 5,908 | 60 s (9 starts) | 2,081 | 0 | 1,751 | 0 | 330 | 0 | 0 | - |
| v10_9b | the other working ones of 5,910 from u11_10, M up to 225 (94) | 5,909 | 3 s (94 starts) | 13,293 | 0 | 10,422 | 0 | 2,842 | 29 | 0 | - |

Every finish of every working main path: `finish_all.py` (`every.py` with a cap of 50 million nodes) listed every finish of 2,218 of them; for 11 the list stopped at the cap, and the strings of those are the finishes listed before it and the 4 more that the runs found.

## At 5,909

| M | 235 | 240 | 245 | 250 | 255 | 260 | 265 | 270 | 275 | 280 | 285 | 290 | 295 | 300 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 6 | 18 | 38 | 73 | 81 | 46 | 38 | 73 | 114 | 113 | 68 | 23 | 6 |
| New strings | 3 | 30 | 107 | 236 | 460 | 594 | 456 | 343 | 669 | 1,126 | 1,175 | 676 | 148 | 25 |

## At 5,910

| M | 210 | 215 | 220 | 225 | 230 | 235 | 240 | 245 | 250 | 255 | 260 | 265 | 270 | 275 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 3 | 12 | 31 | 60 | 109 | 129 | 110 | 114 | 184 | 291 | 289 | 150 | 43 | 6 |
| New strings | 30 | 150 | 358 | 733 | 1,428 | 1,686 | 1,646 | 2,187 | 3,847 | 5,652 | 4,724 | 2,019 | 460 | 50 |

## Files

- `ridge_summary.json`: the starts by length (classes, by M), every run (starts, lengths, the SAT finisher's seconds, laid, the counts of `settle` and the SAT finisher, the open ones given the SAT finisher again and what came of them, working main paths, lowest M working), `route_scan` (the routes of the other data files read as main paths), the counts by length (working main paths by M, the finish lists complete or stopped at the cap, the strings added from the runs, new strings by M), `frontier_before` (the shortest stored string at each census M from 175 to 300, from every other file of `data/`) and `new_below_frontier` (length, M, new strings where that was longer).
- `starts.jsonl.xz`: every start of every run: run, number, length, M, route, rows, joins [4321], the run its main path works in (`from_run`; none for the stored ones) and the data files that hold the string (other than `data/corpus/`).
- `start_runs.jsonl.xz`: one line per start of each run: main paths laid, the SAT finisher's seconds, the run's seconds, and the counts (`works` and `dead` from `settle`; `sat_works`, `sat_dead`, `sat_open`).
- `laid.jsonl.xz`: every laid main path that works or stays open (as `lay_each.py` writes them; the dead ones only in the counts): run, start, route, rows, M, `settle` (works or open), the SAT finisher's verdict, seconds and limit, and the verdict, seconds and limit of the second try where it was given again.
- `main_paths.jsonl.xz`: every working main path once (`extend.ident`), in the spelling its finishes were listed on: length, route, rows, M, runs, joins [4321], `every` (complete, or cap), every finish listed (loops; `new`: the line of the string in `new_strings.txt.xz`), and for a list stopped at the cap the strings the runs found that it does not hold (`found`).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.
