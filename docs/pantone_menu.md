# The Pantone side's menu: its ends laid anew at 5,906 and 5,907

GitHub issue 274 (29 December 2026, Claude, own container only). Tools: `experiments/between_ends/extend.py` (issue 50), `two_ends.py` and `finish_all.py` (issue 267) in the same folder. Data: `data/pantone_menu/`. Tests: `tests/test_pantone_menu_data.py`.

The Pantone side is the island of stored strings with M (the 1-cycles on the main path) of 600 and more, 45 to 61 walked 2-cycles from the nearest published string of 5,905 (`docs/glue.md`). At 5,906 it had 35 stored main paths (`data/record_range/stored_5906_main_paths.jsonl.xz`, issue 261) and 380 new ones from the glue of issue 273 (`data/glue/main_paths.jsonl.xz`, M 600 and more): 415 starts. As for the record in issue 267 (`docs/menu.md`), the ends of the starts were cut and laid anew: at 5,906, at 5,907 (one letter longer) and at 5,905 (one letter shorter).

In short: 1,040 working main paths of 5,906 beside the 415 starts and 13,493 of 5,907, each with exactly one finish: **14,518 new strings** (1,040 of 5,906 and 13,478 of 5,907, in no other file of `data/`). All lie 46 walked 2-cycles from the nearest published string, and every one walks the same 2-cycles as a string of a stored Pantone-side main path of 5,906: new strings, not a new structure. No Pantone-side end can be laid one letter shorter: not one main path of 5,905 is laid.

## What was run

`extend.py STARTS L DELTA JOINS 100000 1 OUT STRIP` cuts STRIP rows off one end of each start (each end in turn, the left one through the mirror image) and lays back every run of one to L rows whose value is that of the rows cut plus DELTA (DELTA -5 is one letter longer, 5 one letter shorter), that lays without meeting a 1-cycle twice; `settle` decides each main path with 100,000 nodes. `two_ends.py` does the same at both ends at once. No main path stayed open.

| Run | Tool | From | To | Rows cut | Laid back, at most | Joins | Main paths laid | Work | Dead | Different working main paths | Not among the starts | Seconds |
|---|---|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| p0_s3l3 | `extend.py` | the 415 starts | 5,906 | 3 at one end | 3 | all3 | 830 | 830 | 0 | 415 | 0 | 4 |
| p0_s5l6 | `extend.py` | the 415 starts | 5,906 | 5 at one end | 6 | all3 | 1,703 | 1,412 | 291 | 997 | 582 | 6 |
| p0_s8l8 | `extend.py` | the 415 starts | 5,906 | 8 at one end | 8 | all3 | 1,183 | 892 | 291 | 477 | 62 | 2 |
| p0_s8l10 | `extend.py` | the 415 starts | 5,906 | 8 at one end | 10 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,040 | 7 |
| p0_s10l12 | `extend.py` | the 415 starts | 5,906 | 10 at one end | 12 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,040 | 8 |
| p0_s5l5a4 | `extend.py` | the 415 starts | 5,906 | 5 at one end | 5 | all4 | 1,152 | 861 | 291 | 446 | 31 | 4 |
| t0p_s3l3 | `two_ends.py` | the 415 starts | 5,906 | 3 at each end | 3 | all3 | 415 | 415 | 0 | 415 | 0 | 2 |
| t0p_s5l6 | `two_ends.py` | the 415 starts | 5,906 | 5 at each end | 6 | all3 | 1,408 | 1,117 | 291 | 997 | 582 | 18 |
| p5_s3l3 | `extend.py` | the 415 starts | 5,907 | 3 at one end | 3 | all3 | 8,758 | 4,980 | 3,778 | 4,980 | 4,980 | 12 |
| p5_s5l6 | `extend.py` | the 415 starts | 5,907 | 5 at one end | 6 | all3 | 25,248 | 11,165 | 14,083 | 11,165 | 11,165 | 29 |
| p5_s8l8 | `extend.py` | the 415 starts | 5,907 | 8 at one end | 8 | all3 | 28,293 | 8,472 | 19,821 | 8,472 | 8,472 | 27 |
| p5_s8l10 | `extend.py` | the 415 starts | 5,907 | 8 at one end | 10 | all3 | 33,889 | 12,632 | 21,257 | 12,632 | 12,632 | 70 |
| p5_s5l5a4 | `extend.py` | the 415 starts | 5,907 | 5 at one end | 5 | all4 | 22,605 | 9,240 | 13,365 | 9,240 | 9,240 | 49 |
| d5_s3l3 | `extend.py` | the 1,455 of 5,906 | 5,905 | 3 at one end | 3 | all3 | 0 | 0 | 0 | 0 | 0 | 2 |
| d5_s5l6 | `extend.py` | the 1,455 of 5,906 | 5,905 | 5 at one end | 6 | all3 | 0 | 0 | 0 | 0 | 0 | 2 |
| d5_s8l8 | `extend.py` | the 1,455 of 5,906 | 5,905 | 8 at one end | 8 | all3 | 0 | 0 | 0 | 0 | 0 | 2 |
| d5_s8l10 | `extend.py` | the 1,455 of 5,906 | 5,905 | 8 at one end | 10 | all3 | 0 | 0 | 0 | 0 | 0 | 2 |
| d10_s3l3 | `extend.py` | the 13,493 of 5,907 | 5,905 | 3 at one end | 3 | all3 | 0 | 0 | 0 | 0 | 0 | 16 |
| d10_s5l6 | `extend.py` | the 13,493 of 5,907 | 5,905 | 5 at one end | 6 | all3 | 0 | 0 | 0 | 0 | 0 | 16 |
| d10_s8l8 | `extend.py` | the 13,493 of 5,907 | 5,905 | 8 at one end | 8 | all3 | 0 | 0 | 0 | 0 | 0 | 16 |
| u5_s3l3 | `extend.py` | the 13,493 of 5,907 | 5,906 | 3 at one end | 3 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,455 | 26 |
| u5_s5l6 | `extend.py` | the 13,493 of 5,907 | 5,906 | 5 at one end | 6 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,455 | 29 |
| u5_s8l8 | `extend.py` | the 13,493 of 5,907 | 5,906 | 8 at one end | 8 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,455 | 32 |
| u5_s8l10 | `extend.py` | the 13,493 of 5,907 | 5,906 | 8 at one end | 10 | all3 | 2,161 | 1,870 | 291 | 1,455 | 1,455 | 41 |

## At 5,906

The ends of the starts are rigid for 3 rows: cut 3 rows, only the 415 starts come back. Cuts of 5, 8 and 10 rows give 1,040 new working main paths (1,455 with the starts); cuts of 10 rows with ends of up to 12 rows give exactly the same 1,455 as cuts of 8 with ends of up to 10, and every other run at 5,906 gives some of them. Both ends at once add nothing, and the 13,493 main paths of 5,907 laid back one letter shorter give the same 1,455 again.

| M | 645 | 650 | 655 | 660 | 665 | 670 |
|---|---:|---:|---:|---:|---:|---:|
| New main paths | 1 | 149 | 417 | 365 | 104 | 4 |
| New strings | 1 | 149 | 417 | 365 | 104 | 4 |

M 665 and 670: no main path of 5,906 in `data/record_range` (issue 261) or `data/glue` (issue 273) has these.

## At 5,907

13,493 working main paths, M 620 to 665, each with one finish: 13,493 strings, 13,478 of them new. Stored already: 2 in `data/band/band_runs.jsonl.gz`; 11 in `data/corpus/gathered/strings_5907.txt`; 2 in `data/third_hop/new_strings.txt.xz`.

| M | 620 | 625 | 630 | 635 | 640 | 645 | 650 | 655 | 660 | 665 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Main paths | 4 | 68 | 550 | 1,624 | 2,778 | 3,455 | 3,050 | 1,595 | 357 | 12 |
| New strings | 2 | 66 | 545 | 1,619 | 2,777 | 3,455 | 3,050 | 1,595 | 357 | 12 |

## One letter shorter

From all 1,455 Pantone-side main paths of 5,906 (cuts of 3, 5 and 8 rows, ends of up to 10 rows) one letter shorter, and from all 13,493 of 5,907 two letters shorter (cuts of 3, 5 and 8 rows): not one main path of 5,905 is laid. The Pantone side's ends give no value back: within these cuts no end lays one letter shorter, whether it works or not.

## How new

Walked 2-cycles apart (best renaming and direction, `experiments/structure_census`): from the nearest published string of 5,905, at 5,906 1,040 at 46, at 5,907 13,478 at 46; from the nearest string of the 35 stored Pantone-side main paths of 5,906, at 5,906 1,040 at 0, at 5,907 13,478 at 0. So the menu keeps the 2-cycles that the Pantone side walks and changes only how the ends walk them.

## Files

- `pantone_menu_summary.json`: the starts, every run (tool, starts, length, cut, ends laid back at most, joins, main paths laid, works, dead, open, different working main paths, those not among its starts, seconds), the counts by length (working main paths, new main paths, finishes, new strings by M, their distances), the main paths of 5,905 (none), the strings stored elsewhere.
- `main_paths.jsonl.xz`: every new working main path (`L`, `route`, `rows`, `M`, `runs` that found it) with every finish: `loops` and `new` (line of `new_strings.txt.xz`), `apart` and `apart_pantone`, or `stored_in` (the data file that holds the string already).
- `new_strings.txt.xz`: the 14,518 new strings, one class a line (canonical form), 5,906 first, each length sorted by sha256.
