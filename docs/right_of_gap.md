# Right of the gap in M: the stored strings of 5,907 and 5,908 laid one letter shorter

GitHub issue 299 (30 December 2026, Claude, own container only). Tools: `experiments/between_ends/lay_each.py` (issue 289), `experiments/between_ends/lay_spellings.py` (new), `experiments/between_ends/lay_other.py` (issue 292), the SAT finisher (`experiments/sat_finish/satfin.py`, issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/right_of_gap/`. Tests: `tests/test_lay_spellings.py` (the tool) and `tests/test_right_of_gap_data.py` (the data).

The census (`gather.main_path_of` of a string and of its reverse, the lower M) puts the shortest stored strings from M 280 to 400 (M a multiple of 5) at 5,907 at M 280 to 310, 5,906 at M 315 to 345, 5,905 at M 350 to 360, 5,906 at M 365 and 5,905 at M 370 to 400. Just right of the edge at M 315 are the stored strings of 5,907 with census M from 300 to 349 (6,864 classes on 1,509 main paths, `extend.ident`) and of 5,908 with M from 300 to 399 (468 classes on 224 main paths). Their ends laid anew one letter shorter: is there a string of 5,906 below M 315, or new ones of 5,906 above it, and how many new strings of 5,907 come from the 5,908? Codex suggested on the issue to lay as well every other spelling of each main path that its stored classes read as (the same 1-cycles in the same order, some rows and joins written otherwise); `lay_spellings.py` does that.

In short: the 509 starts of 5,907 laid (the first 509 of 1,509, M 300 to 320; the other 1,000 were not laid) give 45 working main paths of 5,906 (M 315 to 335), and every one of their 188 strings is stored already: no string of 5,906 below M 315 and none new. The 224 starts of 5,908 (M 300 to 395; 223 laid whole, and one cut after 61 minutes with the 25 working main paths it had given) give 185 working main paths of 5,907 (M 290 to 400), 16 of them written in another data file, and **1,036 new strings of 5,907** (41 more are stored). No new string is shorter than the shortest stored string at its census M; 302 of 5,907 at M 290 to 310 are as short. Laid one letter shorter again, the 185 working main paths of 5,907 give 506,004 main paths of 5,906: 61 of them working (M 335 to 405); every one of their 232 strings is stored already.

## The starts

One start for each main path: the census reading of its first class by sha256, by M and route. Of the 1,509 main paths of 5,907 the first 509 were laid (all 494 with M below 320, and 15 at M 320): the main paths laid per start grow with M (on average 458 at M 300, 1,726 at M 315 and 4,223 for the 15 at M 320, the largest 20,056), and every working main path of 5,906 they gave is stored already, so the other 1,000 (M 320 to 345) were left.

| Run | Starts | Length | Main paths | Laid | M laid | With another spelling |
|---|---|---:|---:|---:|---|---:|
| u7_6 | stored 5,907, census M 300 to 349 | 5,907 | 1,509 | 509 | 300 to 320 | - |
| a7_6 | the same, other spellings | 5,907 | 1,509 | 509 | 300 to 320 | 461 of 509 |
| u8_7 | stored 5,908, census M 300 to 399 | 5,908 | 224 | 224 | 300 to 395 | - |
| a8_7 | the same, other spellings | 5,908 | 224 | 224 | 300 to 395 | 194 of 224 |
| v7_6 | working 5,907 of u8_7 and a8_7 | 5,907 | 185 | 185 | 290 to 400 | - |

## What was run

`lay_each.py STARTS FIRST LAST 10 5 8 all3 10000 3 OUT` takes one start at a time: both ends of its route (and of its mirror image) as `extend.candidates` lays them, 8 rows cut and every run of one to 10 rows laid back one letter shorter with the joins of three letters, each main path decided by `settle` with 10,000 nodes and the SAT finisher with 3 s on those it leaves open. `lay_spellings.py STARTS CLASSES FIRST LAST 10 5 8 all3 10000 3 OUT` takes the other spellings of each start's main path that its stored classes and their reverses read as (not the route or its mirror image; a spelling and its mirror image once) and lays them as `lay_other.py` does: a main path laid is decided unless one with the same 1-cycles in order and the same allowed pure loops was decided already, the route's own counting as decided. Within one spelling `extend.candidates` lays each order of 1-cycles once, so a main path found dead is dead as laid, not in every spelling. The bare end with no row laid back is not among the main paths laid (Codex's point on issue 300). The SAT finisher left 29 main paths open at 3 s; given it again with 60 s: 28 dead and 1 still open. Given 1,800 s, that one (M 275) is dead. Start 223 of 5,908 (M 395, the highest) was stopped while it was being laid, after 61 minutes in u8_7 and 40 in a8_7: the 25 working main paths u8_7 had found by then are kept (marked in the data), finished and laid shorter again, and the start counts as not done.

| Run | Tool | To | Starts done | Main paths laid | Of them by other loops | Work at once | Dead at once | SAT: work | SAT: dead | SAT: open | Working main paths | M of working |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| u7_6 | `lay_each.py` | 5,906 | 509 of 509 | 551,355 | - | 149 | 538,925 | 438 | 11,829 | 14 | 45 | 315 to 335 |
| a7_6 | `lay_spellings.py` | 5,906 | 509 of 509 | 81,666 | 0 | 7 | 78,966 | 23 | 2,658 | 12 | 18 | 320 to 330 |
| u8_7 | `lay_each.py` | 5,907 | 223 of 224 | 109,777 | - | 25 | 108,439 | 65 | 1,248 | 0 | 115 | 290 to 400 |
| a8_7 | `lay_spellings.py` | 5,907 | 223 of 224 | 61,122 | 970 | 12 | 60,007 | 58 | 1,042 | 3 | 70 | 315 to 335 |
| v7_6 | `lay_each.py` | 5,906 | 185 of 185 | 506,004 | - | 114 | 505,313 | 174 | 403 | 0 | 61 | 335 to 405 |

Every finish of every working main path: `finish_all.py` (`every.py` with a cap of 50 million nodes) listed every finish of all 291 (none stopped at the cap).

## At 5,906

| M | 315 | 320 | 325 | 330 | 335 | 340 | 345 | 350 | 355 | 360 | 365 | 370 | 375 | 390 | 395 | 400 | 405 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 4 | 9 | 18 | 14 | 3 | 3 | 4 | 5 | 4 | 6 | 8 | 12 | 1 | 4 | 6 | 4 |
| Shortest stored before | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,905 | 5,905 | 5,905 | 5,906 | 5,905 | 5,905 | 5,905 | 5,905 | 5,905 | 5,905 |
| New strings | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## At 5,907

| M | 290 | 295 | 300 | 305 | 310 | 315 | 320 | 325 | 330 | 335 | 340 | 365 | 370 | 375 | 380 | 385 | 395 | 400 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 3 | 6 | 12 | 14 | 13 | 12 | 18 | 36 | 39 | 6 | 2 | 5 | 5 | 3 | 1 | 3 | 6 |
| Shortest stored before | 5,907 | 5,907 | 5,907 | 5,907 | 5,907 | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,906 | 5,905 | 5,905 | 5,905 | 5,905 | 5,905 | 5,905 |
| New strings | 8 | 24 | 50 | 102 | 118 | 98 | 72 | 100 | 204 | 220 | 25 | 0 | 0 | 0 | 0 | 0 | 5 | 10 |

## Files

- `right_of_gap_summary.json`: the starts (main paths, laid, classes, by M), every run (tool, starts, lengths, cut and rows laid back, joins, cap, the SAT finisher's seconds, starts done and cut, laid, the counts of `settle` and the SAT finisher, the rows of a cut start, the open ones given the SAT finisher again and what came of them, working main paths by M; for `lay_spellings.py` the starts with another spelling and the main paths laid because of other loops), the counts by length (working main paths by M, those written in another data file, those with a stored string, the finish lists, strings, new strings by M), `route_scan` (the routes of the other data files read as main paths, and the files of main paths among them), `frontier_before` (the shortest stored string at each census M, from every other file of `data/`), `new_below_frontier` and `new_as_short_as_frontier`.
- `starts.jsonl.xz`: every start: run, number, length, M, route, rows, joins [4321], whether it was cut; for the stored starts the number of classes of its main path, where its first class is stored (`held_at`: file, length and place among the words of that length in the file; `held_in`: every file outside `data/corpus` that holds it), and for `lay_spellings.py` where each class is (`class_at`) and the other spellings; for v7_6 the runs it comes from.
- `start_runs.jsonl.xz`: one line per start laid to the end: main paths laid, the SAT finisher's seconds, the run's seconds and the counts (`works` and `dead` from `settle`; `sat_works`, `sat_dead`, `sat_open`), and for `lay_spellings.py` the spellings and the main paths laid because of other loops.
- `laid.jsonl.xz`: every laid main path that works or stays open (the dead ones only in the counts): run, start, route, rows, M, `settle`, the SAT finisher's verdict, seconds and limit, the verdict, seconds and limit of the second try, `why` for `lay_spellings.py` (`key`: no main path with its 1-cycles in order was decided; `loops`: one was, with other allowed loops) and `start_cut` for the rows of a cut start.
- `main_paths.jsonl.xz`: every working main path once (`extend.ident`): length, route, rows, M, runs, joins [4321], `every` (complete), every finish listed (loops; `new`: the line of the string in `new_strings.txt.xz`) and the data files that hold the main path (`stored_in`).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.
