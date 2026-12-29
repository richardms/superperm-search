# The record's ends one and two letters longer: the menu at 5,906 and 5,907

GitHub issue 267 (28 December 2026, Claude, own container only). Tools: `experiments/between_ends/extend.py` (issue 50), and from this issue `two_ends.py`, `bare_middle.py`, `record_middle.py`, `decide_open.py` and `finish_all.py` in the same folder. Data: `data/menu/`. Tests: `tests/test_two_ends.py`, `tests/test_menu_data.py`.

All 98 published strings of 5,905 letters are one middle of 334 1-cycles, between five joins [4321], with a left end and a right end from a short menu, and at 5,905 no other end works (issue 261, `docs/record_range.md`). What does the menu become when the string may be one or two letters longer? Every main path found here is finished in every way it can be (whole 2-cycles as loops), and every string is checked against all the strings stored in `data/`.

In short: at 5,906 the record's middle takes 21 left ends and 26 right ends, among them ends of 5 and 1 1-cycles, shorter than any the published strings have; 637 main paths give 2,744 strings of 5,906, of which 2,504 are new, and at 5,907 1,099 main paths give 4,375 strings, 4,351 of them new. At 5,905, laying both ends anew at once gives only the 28 known main paths again.

## What was run

`extend.py 5905 L DELTA JOINS 100000 1 OUT STRIP` cuts STRIP rows off one end of each of the 91 known working main paths of 5,905 (`data/route_training_set`: the 28 main paths in all their spellings; each end in turn, the left one through the mirror image) and lays back every run of one to L rows whose value is that of the rows cut plus DELTA, that lays without meeting a 1-cycle twice (laying back no row is not tried there: issue 271 and #272; Codex found no cut of the 91 spellings that would need it one or two letters longer). On the scale of issue 50 a row of d 1-cycles is worth d - 5 and a join of four letters costs 5; DELTA -5 gives a string one letter longer, -10 two letters. `two_ends.py` cuts STRIP rows off both ends and lays both anew at once, at least one row at each. `bare_middle.py` cuts each of the 81 spellings that hold the record's middle back to the bare middle (the same for all of them) and lays both ends anew, each of up to L rows and either of them possibly empty. Every main path laid goes to the exact loop solver `settle` with 100,000 nodes; the open ones are settled again with 100,000,000 nodes (`decide_open.py`). A main path and its mirror image can both be laid; the working ones are counted once for both.

| Run | Tool | Letters more | Rows cut | Laid back, at most | Joins | Main paths laid | Work | Open at 100,000 nodes | Of them working at 100,000,000 | Different working main paths | Not known at 5,905 | Seconds |
|---|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| m5_s3l3 | `extend.py` | 1 | 3 at one end | 3 | all3 | 1,710 | 46 | 3 | 3 | 49 | 49 | 7 |
| m5_s5l6 | `extend.py` | 1 | 5 at one end | 6 | all3 | 52,533 | 95 | 3 | 3 | 98 | 98 | 126 |
| m5_s8l8 | `extend.py` | 1 | 8 at one end | 8 | all3 | 151,287 | 308 | 16 | 7 | 315 | 315 | 441 |
| m5_s8l10 | `extend.py` | 1 | 8 at one end | 10 | all3 | 598,606 | 518 | 16 | 7 | 525 | 525 | 2,169 |
| m5_s3l3a4 | `extend.py` | 1 | 3 at one end | 3 | all4 | 5,383 | 60 | 3 | 3 | 63 | 63 | 16 |
| m5_s5l5a4 | `extend.py` | 1 | 5 at one end | 5 | all4 | 38,981 | 74 | 3 | 3 | 77 | 77 | 98 |
| m5_s8l8a4 | `extend.py` | 1 | 8 at one end | 8 | all4 | 303,463 | 425 | 35 | 9 | 434 | 434 | 1,237 |
| m10_s3l3 | `extend.py` | 2 | 3 at one end | 3 | all3 | 3,822 | 12 | 2 | 2 | 14 | 14 | 10 |
| m10_s5l6 | `extend.py` | 2 | 5 at one end | 6 | all3 | 1,014,827 | 145 | 2 | 2 | 147 | 147 | 2,765 |
| m10_s8l8 | `extend.py` | 2 | 8 at one end | 8 | all3 | 5,062,422 | 1,012 | 75 | 45 | 1,057 | 1,057 | 12,959 |
| t0_s3l3 | `two_ends.py` | 0 | 3 at each end | 3 at each end | all3 | 1,225 | 32 | 0 | 0 | 28 | 0 | 7 |
| t0_s5l6 | `two_ends.py` | 0 | 5 at each end | 6 at each end | all3 | 35,002 | 48 | 0 | 0 | 28 | 0 | 205 |
| t0_s8l8 | `two_ends.py` | 0 | 8 at each end | 8 at each end | all3 | stopped | 28 | 9 | 0 | 28 | 0 | 7,260 |
| t5_s3l3 | `two_ends.py` | 1 | 3 at each end | 3 at each end | all3 | 26,757 | 60 | 3 | 3 | 49 | 49 | 89 |
| b0_l3 | `bare_middle.py` | 0 | both ends to the middle | 3 at each end | all3 | 107 | 4 | 0 | 0 | 3 | 0 | 1 |
| b0_l6 | `bare_middle.py` | 0 | both ends to the middle | 6 at each end | all3 | 5,684 | 15 | 0 | 0 | 12 | 0 | 23 |
| b0_l8 | `bare_middle.py` | 0 | both ends to the middle | 8 at each end | all3 | 82,978 | 49 | 0 | 0 | 28 | 0 | 342 |
| b0_l6a4 | `bare_middle.py` | 0 | both ends to the middle | 6 at each end | all4 | 7,060 | 15 | 0 | 0 | 12 | 0 | 21 |
| b5_l6 | `bare_middle.py` | 1 | both ends to the middle | 6 at each end | all3 | 921,694 | 67 | 2 | 2 | 48 | 48 | 2,369 |
| b10_l4 | `bare_middle.py` | 2 | both ends to the middle | 4 at each end | all3 | 883,859 | 95 | 2 | 2 | 68 | 68 | 2,135 |

t0_s8l8 was stopped by hand at 02:31 UTC on 29 December after about two hours: its Work and Open columns count the different main paths it had found that were not dead (28 working, 9 open), not every main path laid.

Open after the second settle: 0.

## At 5,905: both ends at once

Every main path that works in the runs at 5,905 is one of the 28 known ones: t0_s3l3 (1,225 laid, 28 working); t0_s5l6 (35,002 laid, 28 working); t0_s8l8 (stopped, 28 working among the main paths it had found); b0_l3 (107 laid, 3 working); b0_l6 (5,684 laid, 12 working); b0_l8 (82,978 laid, 28 working); b0_l6a4 (7,060 laid, 12 working). With joins of three letters a string of 5,905 at M 365 needs the record's middle and six rows more in all (Codex's question on issue 261: 31 1-cycles at value 1); the bare middle with ends of up to six rows each holds every such main path, so there is none with whole 2-cycles as loops.

## At 5,906

637 working main paths (174 hold the whole middle), 2,744 strings, 2,504 of them new (in no other file of `data/`). Finishes per main path (every finish, proved complete by `every.py`): 35 main paths 1, 35 main paths 3, 399 main paths 4, 112 main paths 5, 56 main paths 8.

| M | 315 | 320 | 325 | 330 | 335 | 340 | 345 | 350 | 355 | 360 | 365 | 370 | 375 | 380 | 385 | 390 | 395 | 400 | 405 | 410 | 415 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strings | 4 | 16 | 37 | 72 | 98 | 100 | 139 | 250 | 326 | 276 | 209 | 248 | 329 | 298 | 134 | 12 | 20 | 48 | 64 | 48 | 16 |
| New | 4 | 16 | 36 | 70 | 98 | 100 | 137 | 247 | 320 | 274 | 204 | 234 | 316 | 277 | 116 | 3 | 9 | 16 | 18 | 9 | 0 |
| Stored main paths of 5,906 before | 0 | 0 | 3 | 6 | 3 | 0 | 15 | 25 | 18 | 11 | 31 | 71 | 52 | 41 | 26 | 11 | 13 | 34 | 50 | 39 | 16 |

The last row counts the stored strings of 5,906 that read as one main path with whole 2-cycles (`data/record_range/stored_5906_main_paths.jsonl.xz`, issue 261). M 315, 320, 340 are new at 5,906. The published strings of 5,905 have M 350 to 410.

| Left end | 1-cycles | In the published strings | Main paths | Strings | New |
|---|---:|---|---:|---:|---:|
| `23` | 5 |  | 7 | 28 | 28 |
| `2[231]3` | 5 |  | 7 | 28 | 28 |
| `1[312]6[132]3` | 10 |  | 7 | 28 | 26 |
| `2[132]5[132]3` | 10 |  | 7 | 28 | 28 |
| `6[312]4` | 10 | yes | 17 | 56 | 43 |
| `65[213]4` | 15 |  | 4 | 16 | 15 |
| `66[132]3` | 15 | yes | 13 | 40 | 28 |
| `6[2431]6[132]3` | 15 |  | 7 | 28 | 21 |
| `466644` | 30 | yes | 16 | 52 | 31 |
| `1[132]36664[312]6[132]3` | 35 |  | 5 | 20 | 11 |
| `46663[213]6[312]4` | 35 |  | 11 | 40 | 32 |
| `46664[132]5[312]4` | 35 | yes | 5 | 12 | 2 |
| `46664[312]5[213]4` | 35 |  | 4 | 16 | 15 |
| `46664[312]6[132]3` | 35 | yes | 12 | 36 | 14 |
| `1[132]36664[132]56[132]3` | 40 |  | 1 | 4 | 2 |
| `2[231]346664[312]6[132]3` | 40 |  | 5 | 15 | 0 |
| `46663[213]65[213]4` | 40 |  | 15 | 48 | 28 |
| `46664[312]55[312]4` | 40 | yes | 16 | 52 | 32 |
| `4[132]2[132]36664[312]6[132]3` | 40 |  | 5 | 5 | 0 |
| `2[231]346664[132]56[132]3` | 45 |  | 5 | 15 | 0 |
| `4[132]2[132]36664[132]56[132]3` | 45 |  | 5 | 5 | 0 |

| Right end | 1-cycles | In the published strings | Main paths | Strings | New |
|---|---:|---|---:|---:|---:|
| `1` | 1 |  | 7 | 28 | 28 |
| `[231]1` | 1 |  | 7 | 28 | 28 |
| `[312]5[213]1` | 6 |  | 7 | 28 | 27 |
| `[312]6` | 6 | yes | 9 | 28 | 19 |
| `[3142]6` | 6 |  | 7 | 28 | 21 |
| `[132]55[213]1` | 11 |  | 7 | 28 | 28 |
| `[132]56` | 11 | yes | 5 | 20 | 19 |
| `[312]55[312]1` | 11 |  | 7 | 28 | 26 |
| `46663[213]1` | 26 |  | 7 | 28 | 20 |
| `46664` | 26 | yes | 10 | 32 | 21 |
| `46663[213]2[213]4` | 31 |  | 7 | 7 | 0 |
| `466643[231]2` | 31 |  | 7 | 21 | 0 |
| `[132]5[312]46663[213]1` | 31 |  | 2 | 8 | 8 |
| `[132]5[312]46664` | 31 | yes | 6 | 24 | 21 |
| `[312]5[213]46663[213]1` | 31 |  | 2 | 8 | 4 |
| `[312]5[213]46664` | 31 |  | 2 | 4 | 0 |
| `[312]6[132]36663[213]1` | 31 |  | 5 | 20 | 14 |
| `[312]6[132]36664` | 31 | yes | 8 | 28 | 22 |
| `[132]56[132]36663[213]1` | 36 |  | 6 | 24 | 16 |
| `[132]56[132]36664` | 36 | yes | 11 | 36 | 22 |
| `[312]55[312]46663[213]1` | 36 |  | 7 | 28 | 20 |
| `[312]55[312]46664` | 36 | yes | 10 | 32 | 20 |
| `[312]5[213]46663[213]2[213]4` | 36 |  | 7 | 7 | 0 |
| `[312]5[213]466643[231]2` | 36 |  | 7 | 21 | 0 |
| `[312]55[312]46663[213]2[213]4` | 41 |  | 7 | 7 | 0 |
| `[312]55[312]466643[231]2` | 41 |  | 7 | 21 | 0 |

36 of these main paths have two ends that no published string has (M 350 to 415).

The other main paths change the middle at one end and keep the rest: 140 keep 57 kept from its end, 217 keep 58 kept from its end, 98 keep 59 kept from its end, 8 keep 63 kept from its start (of its 64 rows and joins).

## At 5,907

1,099 working main paths (194 hold the whole middle), 4,375 strings, 4,351 of them new (in no other file of `data/`). Finishes per main path (every finish, proved complete by `every.py`): 77 main paths 1, 35 main paths 3, 728 main paths 4, 259 main paths 5. At 7 main paths two of the finishes give one string: the string of one is the other's read backwards, so the main path counts it once (4,389 finishes, 4,375 strings).

| M | 310 | 315 | 320 | 325 | 330 | 335 | 340 | 345 | 350 | 355 | 360 | 365 | 370 | 375 | 380 | 385 | 390 | 395 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strings | 8 | 40 | 112 | 231 | 311 | 299 | 313 | 461 | 689 | 760 | 564 | 278 | 95 | 64 | 72 | 50 | 24 | 4 |
| New | 8 | 40 | 112 | 231 | 311 | 299 | 313 | 461 | 689 | 759 | 561 | 276 | 95 | 63 | 67 | 40 | 22 | 4 |

| Left end | 1-cycles | In the published strings | Main paths | Strings | New |
|---|---:|---|---:|---:|---:|
| `14` | 5 |  | 4 | 14 | 14 |
| `1[132]13` | 5 |  | 7 | 28 | 28 |
| `1[132]1[231]3` | 5 |  | 7 | 28 | 28 |
| `1[231]4` | 5 |  | 1 | 2 | 2 |
| `23` | 5 |  | 7 | 28 | 28 |
| `2[231]3` | 5 |  | 7 | 28 | 28 |
| `1[132]5[312]4` | 10 |  | 2 | 6 | 6 |
| `1[312]6[132]3` | 10 |  | 5 | 18 | 18 |
| `2[132]5[132]3` | 10 |  | 7 | 26 | 26 |
| `51[132]13` | 10 |  | 7 | 35 | 35 |
| `6[312]4` | 10 | yes | 18 | 37 | 33 |
| `1[132]56[132]3` | 15 |  | 6 | 22 | 22 |
| `1[312]55[312]4` | 15 |  | 3 | 10 | 10 |
| `66[132]3` | 15 | yes | 18 | 37 | 35 |
| `6[312]41[132]13` | 15 |  | 5 | 5 | 5 |
| `466644` | 30 | yes | 18 | 37 | 36 |
| `46663[213]6[312]4` | 35 |  | 18 | 37 | 31 |
| `46664[312]6[132]3` | 35 | yes | 18 | 37 | 32 |
| `46663[213]65[213]4` | 40 |  | 18 | 37 | 35 |
| `46664[312]55[312]4` | 40 | yes | 18 | 37 | 33 |

| Right end | 1-cycles | In the published strings | Main paths | Strings | New |
|---|---:|---|---:|---:|---:|
| `1` | 1 |  | 6 | 22 | 22 |
| `[231]1` | 1 |  | 9 | 34 | 34 |
| `13[231]2` | 6 |  | 7 | 21 | 21 |
| `1[132]1[312]4` | 6 |  | 7 | 7 | 7 |
| `[132]4[213]1[213]1` | 6 |  | 7 | 28 | 28 |
| `[132]4[213]2` | 6 |  | 3 | 10 | 10 |
| `[132]5[312]1` | 6 |  | 5 | 18 | 18 |
| `[312]1[231]4[231]1` | 6 |  | 7 | 28 | 28 |
| `[312]5[213]1` | 6 |  | 8 | 30 | 30 |
| `[312]6` | 6 | yes | 4 | 14 | 14 |
| `1[132]1[132]54` | 11 |  | 7 | 7 | 7 |
| `[132]51[231]4[231]1` | 11 |  | 7 | 28 | 28 |
| `[132]55[213]1` | 11 |  | 4 | 14 | 14 |
| `[132]56` | 11 | yes | 3 | 13 | 13 |
| `[132]5[312]13[231]2` | 11 |  | 7 | 21 | 21 |
| `[132]5[312]1[132]1[312]4` | 11 |  | 7 | 7 | 7 |
| `[312]55[312]1` | 11 |  | 7 | 26 | 26 |
| `[312]5[213]13[231]2` | 11 |  | 7 | 21 | 10 |
| `[312]5[213]1[132]1[312]4` | 11 |  | 7 | 7 | 7 |
| `[132]55[213]13[231]2` | 16 |  | 7 | 21 | 8 |
| `[132]55[213]1[132]1[312]4` | 16 |  | 7 | 7 | 7 |
| `[132]5[312]1[132]1[132]54` | 16 |  | 7 | 7 | 7 |
| `[312]55[312]13[231]2` | 16 |  | 7 | 21 | 21 |
| `[312]55[312]1[132]1[312]4` | 16 |  | 7 | 7 | 7 |
| `[312]5[213]1[132]1[132]54` | 16 |  | 7 | 7 | 7 |
| `[132]55[213]1[132]1[132]54` | 21 |  | 7 | 7 | 7 |
| `[312]55[312]1[132]1[132]54` | 21 |  | 7 | 7 | 7 |
| `46664` | 26 | yes | 4 | 14 | 14 |
| `[132]5[312]46664` | 31 | yes | 3 | 13 | 13 |
| `[312]6[132]36664` | 31 | yes | 4 | 14 | 14 |
| `[132]56[132]36664` | 36 | yes | 4 | 14 | 14 |
| `[312]55[312]46664` | 36 | yes | 4 | 14 | 14 |

78 of these main paths have two ends that no published string has (M 340 to 395): short ends that cost a letter each at 5,906 combine here, for instance `14` with `1` at M 340.

The other main paths change the middle at one end and keep the rest: 476 keep 57 kept from its end, 427 keep 58 kept from its end, 2 keep 63 kept from its start (of its 64 rows and joins).

## How new the new strings are

`experiments/structure_census/nearest.py` (issue 77) counts the walked 2-cycles in which a string differs from the nearest string of the structure census (2,265 stored strings of 5,905 to 5,907 at that time, the 98 published ones among them), up to renaming and direction. The new strings here are close relatives of the published strings:

| Walked 2-cycles apart | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| New strings of 5,906 | 1,448 | 272 | 0 | 0 | 448 | 336 |
| New strings of 5,907 | 2,028 | 833 | 6 | 168 | 1,176 | 140 |

Their nearest strings have 5,905 letters (6,785), 5,906 letters (70). So they are new classes, not a new construction: the record's own build with other ends.

## What it shows

- One letter longer the record's middle is far less rigid than at 5,905: its menu grows from 7 left and 7 right ends to 21 and 26, and main paths that change the middle near one of its ends (its first join [4321] dropped, for the lowest M) take M down to 315.
- With the whole middle and both ends of up to 6 rows each, every working main path of 5,906 keeps one end of a published main path (the bare middle run b5_l6: 48 working main paths, all found again by the runs that change one end only).
- At 5,905 laying both ends anew at once gives nothing new, so no string of 5,905 at M 365, or with another M the published strings do not have, holds the record's middle with ends of up to 8 rows each (whole 2-cycles as loops).

## What it does not show

- Main paths further from the record: one end changed by cutting at most 8 rows and laying back at most 10, both ends at once to the end only with cuts of 3 and 5 rows and from the bare middle with ends of up to 6 rows (one letter longer) or 4 (two letters longer); a change deeper inside the middle is not reached. Three runs were stopped: the bare middle with ends of up to 8 rows one letter longer (it would have taken about ten hours), both ends at once with cuts of 5 rows one letter longer, after two hours (the 77 main paths it had found that were not dead were all found by the other runs), and both ends at once with cuts of 8 rows at 5,905 (t0_s8l8, after two hours; what it had found is in the table and gives only known main paths).
- Strings that are not one main path with whole 2-cycles as loops: `settle` and `every.py` lay only those.
- Shorter strings: nothing here is shorter than 5,905.

## Files and checks

- `data/menu/menu_runs.jsonl.gz`: every main path of every run that was not dead (run, route, rows, M, result, nodes, known; the second settle of the open ones).
- `data/menu/main_paths.jsonl.xz`: every working main path of 5,906 and 5,907: length, route, rows, M, the runs that found it, its reading (`record_middle.read`) and its finishes (the loops; for a new string its index in `new_strings.txt.xz` and its distance from the structure census, else the data file that holds the class; `same_string_as` names the earlier finish of the same main path whose string, read backwards, is this one). A main path is named by its length and its order of 1-cycles (`extend.ident`, the same for the mirror image): 9 main paths of 5,907 walk the same 1-cycles in the same order as one of 5,906, split into one more row.
- `data/menu/new_strings.txt.xz`: the new classes in canonical form, by length and then sha256.
- `data/menu/menu_summary.json`: the runs, the menu by length (ends, M, finishes per main path), the distances.
- `tests/test_two_ends.py` checks the tools on small runs; `tests/test_menu_data.py` builds every string again from its main path and loops, checks that the new ones are in no other data file, re-runs the two smallest runs, lists every finish of a sample again, settles every open main path that was decided dead again, and measures a sample of the distances again.
