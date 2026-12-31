# The other spelling of a main path: ends laid anew from the reversed string's reading

GitHub issue 292 (29 and 30 December 2026, Claude, own container only). Tools: `experiments/between_ends/lay_other.py` (new), `experiments/between_ends/lay_each.py` (issue 289), the SAT finisher (`experiments/sat_finish/satfin.py`, issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/other_spelling/`. Tests: `tests/test_other_spelling.py` (the tool) and `tests/test_other_spelling_data.py` (the data).

`extend.py` (issue 50) lays anew the ends of a main path as the census reads it (`gather.main_path_of`, the lower M of the string and its reverse), and of its mirror image. Read from the reversed string, `main_path_of` often gives the same main path, the same 1-cycles in the same order (`extend.ident`) and the same value, in another spelling: some rows and joins are written otherwise. In start 3 of `o10_9`, for example, `4[321]1[132]5[321]` of the census reading is `4[3214]6[321]` in the other spelling. Cut 8 rows off an end of the other spelling and lay back every run of one to 10 rows one letter shorter: are the main paths laid other ones, and do they work? Codex pointed out on the issue that two spellings with the same 1-cycles in order can allow other pure loops (the joins forbid different ones), so a laid main path is skipped only when one with the same 1-cycles in order and the same allowed loops was decided; the main paths that the first runs skipped on the 1-cycles alone were laid in a second pass.

In short: 123 working main paths of 5,908 (M 285 to 305), **583 new strings of 5,908**; 429 working main paths of 5,909 (M 240 to 290), 81 of them found by issue 289 too, **2,606 new strings of 5,909**; 674 working main paths of 5,910 (M 215 to 270), 437 of them found by issue 289 too, **2,606 new strings of 5,910**. No new string is shorter than the shortest stored string at its census M; the 964 of 5,909 at M 240 to 260 and the 736 of 5,910 at M 215 to 230 are as short. The two counts of 2,606 new strings (of 5,909 and 5,910 letters) are equal by chance: the strings differ in length. From the other spellings of issue 289's working main paths of 5,909 with M up to 260 (184 of 217 have one), the 1,450 main paths of 5,908 laid are every one dead as laid.

## The starts

| Run | Starts | Length | M | With another spelling |
|---|---|---:|---|---:|
| o10_9 | issue 289's starts of 5,910 (the price walks' stored strings inside the gap) | 5,910 | 225 to 290 | 118 of 143 |
| o11_10 | issue 289's starts of 5,911 | 5,911 | 205 to 265 | 92 of 103 |
| o9_8 | issue 283's starts of 5,909 (the price walks' stored strings inside the gap) | 5,909 | 250 to 295 | 88 of 125 |
| p9_8 | issue 289's working main paths of 5,909 with M up to 260 | 5,909 | 235 to 260 | 184 of 217 |

## What was run

`lay_other.py STARTS FIRST LAST 10 5 8 all3 10000 SECONDS OUT` takes one start at a time: the other spellings of its main path that its string and the reverse read as (not the route itself or its mirror image), the main paths `extend.candidates` lays from each one letter shorter, and every one of them decided unless the route's own (laid in issues 283 and 289) or one laid before from this start has the same 1-cycles in order and the same allowed pure loops: `settle` with 10,000 nodes, the SAT finisher on those it leaves open (SECONDS a case). The first 106 starts of `o10_9`, start 120 of `o9_8` and the first two of `o11_10` were laid at first with the 1-cycles alone as the test, and then again with `--extra`, which decides only the main paths that the test on the 1-cycles alone skipped though their allowed loops differ; their counts are the sum. 478 working main paths were laid only because their allowed loops differ, and issue 289 had found each of these main paths working too (in the spelling it laid). Within one spelling `extend.candidates` lays each order of 1-cycles once, in the first spelling it meets, so here too a main path found dead is dead as laid, not in every spelling. The 1,416 main paths that the SAT finisher left open at 3 s were given it again with 60 s: 1,254 are dead and 162 stay open. Of issue 289's 103 starts of 5,911 (`o11_10`, added in a second part), starts 6 to 14 were not laid: the process that held them laid four starts (2 to 5) in ten hours and was stopped while laying start 6, whose rows written by then do not count; the other 94 were laid.

| Run | From | To | SAT finisher | Starts done | Main paths laid | Of them by other loops | Work at once | Dead at once | SAT: work | SAT: dead | SAT: open | Working main paths | Lowest M working |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| o10_9 | stored 5,910 (issue 289) | 5,909 | 3 s | 143 | 543,784 | 63,869 | 26 | 532,743 | 403 | 10,469 | 143 | 429 | 240 |
| o11_10 | stored 5,911 (issue 289) | 5,910 | 3 s | 94 | 1,028,596 | 403,446 | 8 | 923,140 | 701 | 103,487 | 1,260 | 674 | 215 |
| o9_8 | stored 5,909 (issue 283) | 5,908 | 3 s | 125 | 138,068 | 1,624 | 15 | 135,974 | 108 | 1,958 | 13 | 123 | 285 |
| p9_8 | working 5,909 of issue 289, M up to 260 | 5,908 | 60 s | 184 | 1,450 | 0 | 0 | 1,396 | 0 | 54 | 0 | 0 | - |

Every finish of every working main path: `finish_all.py` (`every.py` with a cap of 50 million nodes) listed every finish of all 1,226 (none stopped at the cap).

## At 5,908

| M | 285 | 290 | 295 | 300 | 305 |
|---|---:|---:|---:|---:|---:|
| Working main paths | 3 | 27 | 18 | 36 | 39 |
| New strings | 12 | 178 | 75 | 153 | 165 |

## At 5,909

| M | 240 | 245 | 250 | 255 | 260 | 265 | 270 | 275 | 280 | 285 | 290 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 4 | 9 | 18 | 27 | 41 | 49 | 64 | 106 | 91 | 19 |
| Of them in issue 289's data | 0 | 0 | 0 | 0 | 0 | 3 | 6 | 13 | 26 | 27 | 6 |
| New strings | 16 | 64 | 148 | 304 | 432 | 376 | 256 | 239 | 390 | 326 | 55 |

## At 5,910

| M | 215 | 220 | 225 | 230 | 235 | 240 | 245 | 250 | 255 | 260 | 265 | 270 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 4 | 9 | 19 | 39 | 69 | 52 | 63 | 72 | 126 | 157 | 58 | 6 |
| Of them in issue 289's data | 3 | 6 | 13 | 27 | 56 | 46 | 37 | 45 | 78 | 88 | 32 | 6 |
| New strings | 32 | 96 | 200 | 408 | 440 | 32 | 184 | 191 | 330 | 528 | 165 | 0 |

## Files

- `other_summary.json`: every run (starts, with another spelling, lengths, the SAT finisher's seconds, laid, laid because of other loops, starts laid in two passes, the counts of `settle` and the SAT finisher, the open ones given the SAT finisher again and what came of them, working main paths, lowest M working), the counts by length (working main paths by M, those written in another data file, the finish lists complete or stopped at the cap, the strings added from the runs, new strings by M), `route_scan` (the routes of the other data files read as main paths, and the files of main paths among them), `frontier_before` (the shortest stored string at each census M, from every other file of `data/`) and `new_below_frontier`.
- `starts.jsonl.xz`: every start: run, number, length, M, route, rows, where it comes from, its other spellings, the SAT finisher's seconds and where its string is stored (`held_at`: file, length and place among the words of that length in the file).
- `start_runs.jsonl.xz`: one line per start: other spellings, main paths laid, laid because of other loops, laid in two passes, the SAT finisher's seconds, the run's seconds and the counts (`works` and `dead` from `settle`; `sat_works`, `sat_dead`, `sat_open`).
- `laid.jsonl.xz`: every laid main path that works or stays open (the dead ones only in the counts): run, start, route, rows, M, `why` (`key`: no main path with its 1-cycles in order was decided; `loops`: one was, with other allowed loops), `settle`, the SAT finisher's verdict, seconds and limit, and the verdict, seconds and limit of the second try.
- `main_paths.jsonl.xz`: every working main path once (`extend.ident`): length, route, rows, M, runs, joins [4321], `every` (complete or cap), every finish listed (loops; `new`: the line of the string in `new_strings.txt.xz`), the data files that hold the main path (`stored_in`), and for a list stopped at the cap the strings the runs found that it does not hold (`found`).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.
