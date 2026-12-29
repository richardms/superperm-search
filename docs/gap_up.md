# Into the gap in M from above: the price walks' strings of 5,908 and 5,909 laid anew shorter

GitHub issue 283 (29 December 2026, Claude, own container only). Tools: `experiments/between_ends/extend.py` (issue 50), `experiments/sat_finish/sat_list.py` (issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/gap_up/`. Tests: `tests/test_gap_up_data.py`.

The walk down from the record's side (issue 277, `docs/gap_walk.md`) reached working main paths of 5,907 with M 280, inside the gap in M (200 to 299, the 1-cycles on the main path) where no stored string of 5,906 or 5,907 is. The only stored strings inside the gap are one and two letters longer: 35 classes of 5,908 and 125 of 5,909 in the census reading (`gather.main_path_of`, the lower M of the two directions), all from the price walks (`docs/price_walk.md`, `docs/price_walk_harvest.md`): 158 in `data/price_walk_harvest` and 2 in `data/price_walk`. Laid anew one and two letters shorter, do they give strings of 5,907 or 5,906 inside the gap?

In short: at 5,907 yes, down to M 290, but not lower than the walk down; at 5,906 nothing. One letter shorter, the main paths of 5,908 give 22 working main paths of 5,907, and those at the same length 19 more; 4 of all 41 have M below 300. The main paths of 5,909 give 142 working main paths of 5,908, all inside the gap (M 265 to 295), none of them a stored one; from those one letter shorter again nothing works, and two letters shorter in one step nothing works from either length. None of the working main paths is in another data file, the walk down's included: of the 1,690,984 routes written in those files, the 717,327 with the M of one of these were read as main paths, and none is one of them (by `extend.ident`). Every finish: **1,298 new strings** (172 of 5,907, 1,126 of 5,908; 16 of 5,907 with M below 300), 0 to 14 walked 2-cycles from the nearest published string: the record's side again. The working main paths of 5,907 have 3 joins [4321], those of 5,908 2.

Codex's pull request 284 tried another family on the same starts, both ends at once (exactly 4 rows cut at each end, zero to four rows laid back at each, M kept from 200 to 299): every main path laid there is dead, at 5,906 and at 5,907.

The lowest working main path of 5,907 here:

`6[312]46666[4321]66664666366[312]23[312]646646666[4321]666646646666[4321]666636664666[312]14` (54 rows, M 290).

## The starts

| Length | Classes | M | Rows | Joins [4321] |
|---|---:|---|---|---|
| 5,908 | 35 | 275 to 295 | 52 to 57 | 34 with 2 joins, 1 with 4 joins |
| 5,909 | 125 | 250 to 295 | 48 to 59 | 83 with 1 join, 33 with 2 joins, 9 with 3 joins |

## What was run

`extend.py STARTS 10 DELTA all3 10000 PROCS OUT 8` cuts 8 rows off one end of each start (each end in turn, the left one through the mirror image) and lays back every run of one to 10 rows whose value is that of the rows cut plus DELTA (5 is one letter shorter, 10 two letters, 0 the same length), with the five joins of three letters, that lays without meeting a 1-cycle twice; `settle` decides each with 10,000 nodes. `sat_list.py OPEN.jsonl OUT.jsonl 60 PROCS` gives every main path that stays open to the SAT finisher, 60 seconds a case. Every main path laid was decided: the SAT finisher found each one that `settle` left open working or dead. Runs from the working main paths of an earlier run start from one spelling of each.

| Run | From | To | Main paths laid | Work at once | Dead | Open | SAT finisher on the open ones: work | dead | Working main paths | Not among the starts | Lowest M working |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| u8_7 | the stored ones of 5,908 (35) | 5,907 | 16,932 | 3 | 16,717 | 212 | 19 | 193 | 22 | 22 | 290 |
| u8_6 | the stored ones of 5,908 (35) | 5,906 | 43 | 0 | 42 | 1 | 0 | 1 | 0 | 0 | - |
| u9_8 | the stored ones of 5,909 (125) | 5,908 | 151,897 | 9 | 147,363 | 4,525 | 134 | 4,391 | 142 | 142 | 265 |
| u9_7 | the stored ones of 5,909 (125) | 5,907 | 482 | 0 | 458 | 24 | 0 | 24 | 0 | 0 | - |
| v8_7 | the working ones of 5,908 from u9_8 (142) | 5,907 | 9,455 | 0 | 9,187 | 268 | 0 | 268 | 0 | 0 | - |
| v7_7 | the working ones of 5,907 from u8_7 (22) | 5,907 | 43,726 | 5 | 43,498 | 223 | 36 | 187 | 41 | 19 | 290 |

## At 5,907

| M | 290 | 295 | 300 | 305 | 310 | 315 |
|---|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 3 | 6 | 12 | 13 | 6 |
| New strings | 4 | 12 | 25 | 51 | 55 | 25 |

## At 5,908

| M | 265 | 270 | 275 | 280 | 285 | 290 | 295 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 4 | 13 | 20 | 42 | 41 | 16 | 6 |
| New strings | 28 | 92 | 141 | 305 | 352 | 158 | 50 |

## Files

- `gap_up_summary.json`: the starts by length (classes, M, rows, joins [4321], the folders that hold them), every run (starts, lengths, cap, laid, `settle` and SAT counts, working main paths, lowest M working), `route_scan` (the routes of the other data files read as main paths), the counts by length (working main paths, by M, joins [4321], finishes, new strings by M, their distances).
- `starts.jsonl.xz`: the starts as main paths: length, M, route, rows, joins [4321], the data files that hold the string (other than `data/corpus/`).
- `laid.jsonl.xz`: every laid main path that `settle` left open, and the first spelling of each one that works at once (as `extend.py` writes them): run, route, rows, M, `settle` (works or open), the SAT finisher's verdict and seconds.
- `main_paths.jsonl.xz`: every working main path once (`extend.ident`), in the spelling its finishes were found on: length, route, rows, M, runs, joins [4321], every finish (loops; `new`: the line of the string in `new_strings.txt.xz`).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`.
