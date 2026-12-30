# The record side's own main paths of 5,906 glued with each other

GitHub issue 305 (30 December 2026, Claude, own container only). Tools: `experiments/glue/glue.py` (issue 273), `experiments/glue/glue_parts.py` and `experiments/glue/settle_parts.py` (new), `experiments/glue/glue_seeded.py` (new in part 2), the SAT finisher (`experiments/sat_finish/sat_list.py`, issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/record_glue/` (part 2: the files `part2_*`). Tests: `tests/test_glue_parts.py` and `tests/test_glue_seeded.py` (the tools), `tests/test_record_glue_data.py` and `tests/test_record_glue_part2_data.py` (the data).

Issue 273 (`docs/glue.md`) glued main paths as words of rows: the first i rows of one word, a join of three letters, and the rows of another word from row j on. It glued the 28 known main paths of 5,905 with each other, and the 465 stored main paths of 5,906 of the record's type it had (issue 261) only with the words of the Pantone side and of Egan's kind. The stored main paths of 5,906 of the record's side were never glued with each other. Here the 856 of them stored now (census M 315 to 415) are glued with each other.

In short: 74,830,458 gluings give 4,444 different main paths of 5,906 (M 195 to 475); 2,064 of them work (M 315 to 415), and their 9,569 strings hold **6,386 new strings of 5,906** (census M 325 to 415), in no other file of `data/`, from 1,366 of the working main paths. None is shorter than the shortest stored string at its census M; 725 are as short (M 325, 330, 335, 340, 345, 365, 415). Glued at the values of 5,905 and 5,904, the same words give 240 different main paths, all worth 15 (5,905): the 28 known main paths of 5,905 work and the other 212 are dead; not one is worth 20.

Part 2 (below): the record side's 2,368 stored main paths of 5,907 glued with the same words, and part 1's 2,064 working main paths glued again with them, give **3,506 more new strings of 5,906** (census M 325 to 395), none shorter than the shortest stored string at its census M.

## What was run

The words: one main path (`extend.ident`) for each main path of the stored classes of 5,906 with census M from 300 to 599 (the census: `gather.main_path_of` of a string and of its reverse, the lower M), the census reading of its first class by sha256, by M and route: 856 words, M 315 to 415 (none of 5,906 has census M from 420 to 599).

`glue_parts.py A A 10 10 8 50 OUT` glues the words 50 at a time (part P: words 50P to 50P+49, both readings) with every word (both readings), every cut, the five joins of three letters as glue, at least 8 rows from each word, worth exactly 10 (5,906 letters once loops finish it), and keeps each main path once, in the first part that meets it. `settle_parts.py OUT 10000 2 SETTLED` gives each to the exact loop solver `settle` with 10,000 nodes; the open ones went to the SAT finisher with 30 s, and those still open with 300 s. `finish_all.py` listed every finish of every working main path (`every.py`, 50 million nodes): 2,064 lists complete.

| Step | Main paths | Work | Dead | Open |
|---|---:|---:|---:|---:|
| `settle`, 10,000 nodes | 4,444 | 668 | 2,215 | 1,561 |
| SAT finisher, 30 s | 1,561 | 1,396 | 143 | 22 |
| SAT finisher, 300 s | 22 | 0 | 15 | 7 |

## By M

| M | Main paths | Working | New strings (census M) | Shortest stored before |
|---|---:|---:|---:|---:|
| 195 to 310 | 740 | 0 | 0 | |
| 315 | 57 | 1 | 0 | 5,906 |
| 320 | 37 | 4 | 0 | 5,906 |
| 325 | 34 | 18 | 47 | 5,906 |
| 330 | 51 | 44 | 131 | 5,906 |
| 335 | 54 | 46 | 90 | 5,906 |
| 340 | 39 | 33 | 20 | 5,906 |
| 345 | 66 | 57 | 119 | 5,906 |
| 350 | 166 | 157 | 518 | 5,905 |
| 355 | 254 | 242 | 864 | 5,905 |
| 360 | 220 | 203 | 657 | 5,905 |
| 365 | 170 | 123 | 314 | 5,906 |
| 370 | 238 | 136 | 333 | 5,905 |
| 375 | 383 | 255 | 853 | 5,905 |
| 380 | 405 | 309 | 1,135 | 5,905 |
| 385 | 301 | 209 | 788 | 5,905 |
| 390 | 258 | 82 | 321 | 5,905 |
| 395 | 274 | 31 | 60 | 5,905 |
| 400 | 237 | 34 | 64 | 5,905 |
| 405 | 166 | 40 | 48 | 5,905 |
| 410 | 109 | 28 | 20 | 5,905 |
| 415 | 73 | 12 | 4 | 5,906 |
| 420 to 475 | 112 | 0 | 0 | |

M of a main path is its 1-cycles; the census M of a string can be lower than the M of the main path it was finished from (the reverse can read lower).

## At the values of 5,905 and 5,904

`glue_parts.py A A 15 20 8 100 OUT_HI`, settle with 100,000 nodes: 30,232,338 gluings, 240 different main paths, all worth 15. The 28 that work are the known main paths of 5,905 (`extend.known_routes(5905)`), and their 98 strings are stored; the other 212 are dead.

## Files

- `record_glue_summary.json`: the words (by M, the folders that held their classes), the glue (joins, value, rows from each word, words a part, parts, gluings, different routes, main paths), the verdicts of `settle` and the SAT finisher (both tries), the working main paths by M, the finish lists, strings, new strings by census M, `frontier_before` (the shortest stored string at each census M, from every file of `data/` on main), `new_below_frontier` and `new_as_short_as_frontier` ([M, strings]), and `higher` (the run at values 15 and 20).
- `words.jsonl.xz`: every word: number, route, M, the number of stored classes of its main path, where each is (`class_at`: file, length and place among the words of that length in the file; `held_at`: the first, by sha256, whose census reading the route is) and `held_in` (every file outside `data/corpus` that holds one).
- `main_paths.jsonl.xz`: every glued main path once: number, the glue (`a`, `ra`: the word of the first rows and 0 forwards or 1 backwards; `i`: rows kept from it; `join`; `b`, `rb`: the word of the last rows; `j`: its first row taken), value, route, M, rows, `settle` and its nodes, the SAT finisher's verdict and seconds, and the second try's.
- `finishes.jsonl.xz`: every working main path: its number, route, `every` (complete: the list is proved whole), the number of finishes, and the loops of each finish that gives a new string with the string's line in `new_strings.txt.xz`.
- `new_strings.txt.xz`: the new strings of 5,906 (canonical forms, sorted), not added to `data/corpus/`; `new_census_M.json`: the census M of each, in the same order.
- `higher_main_paths.jsonl.xz`: the main paths glued at values 15 and 20, with the fields above, `known` (a known main path of 5,905) and, for those that work, the finish list and how many of its strings are stored.

## How to run it again

```
python experiments/glue/glue_parts.py words.txt words.txt 10 10 8 50 parts
python experiments/glue/settle_parts.py parts 10000 2 settled.jsonl
python experiments/sat_finish/sat_list.py open.jsonl sat.jsonl 30 2   # the open ones of settled.jsonl
python experiments/between_ends/finish_all.py finishes.jsonl settled.jsonl sat.jsonl
```

The scratch runs used copies of these tools (the same steps and order): the glue in 18 parts of 50 words, 56 minutes in all on one core of a busy machine, settle and the SAT finisher with 2 processes each.

## Part 2: the words of 5,907, and a second generation

Two more glues at value 10 (5,906 letters), with the settings of part 1 (both readings of every word, every cut, the five joins of three letters, at least 8 rows from each word, each profile kept once), `settle` with 10,000 nodes and the SAT finisher with 30 s (no second try with 300 s here).

- **The record side's main paths of 5,907 (first rows) with the 856 words of 5,906 (last rows).** The words of 5,907: one for each main path of the stored classes of 5,907 with census M from 300 to 599 in main f19b7ae (before the notes of issues 299 and 303 stored more), chosen as the words of 5,906 were: 2,368 words (9,838 classes), M 300 to 420. 2,366 lay at 5; two, at M 402 and 407 (strings of `data/tsp_chain`), lay at 17. `glue_parts.py W7 W6 10 10 8 50 OUT`: 133,381,280 gluings, 224,262 routes, 12,231 main paths (4,304 of them part 1's). 2,168 work (2,056 of them part 1's working main paths); their 10,143 strings hold **606 new strings**, all from the 112 working main paths that are not part 1's.
- **A second generation: part 1's working main paths (first rows) glued again with the 856 words (last rows)**, so that a main path can be made of three pieces of stored main paths. `glue_seeded.py GEN1 W6 SEED 10 10 8 50 OUT` with GEN1 part 1's 2,064 working main paths in their order and SEED part 1's 4,444 main paths, whose profiles are not kept again: 187,984,480 gluings, 247,030 routes, 1,783 new main paths. 736 work; their 3,444 strings are **all new**.

| Run | Parts | Gluings | Routes | Main paths | `settle`: work, dead, open | SAT, 30 s: work, dead, open | Working | Strings | New strings |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| 5,907 x 5,906 | 48 | 133,381,280 | 224,262 | 12,231 | 688, 9,130, 2,413 | 1,480, 561, 372 | 2,168 | 10,143 | 606 |
| Second generation | 42 | 187,984,480 | 247,030 | 1,783 | 221, 1,041, 521 | 515, 6, 0 | 736 | 3,444 | 3,444 |

Together: 13,909 different main paths (105 in both runs; 9,605 not part 1's), 2,805 working (749 not among part 1's working main paths; 99 work in both runs), and **3,506 new strings of 5,906** (544 come from both runs), in no file of `data/` outside `data/record_glue` and not among part 1's 6,386. Census M 325 to 395: none is shorter than the shortest stored string at its census M, and 728 are as short (M 325, 330, 335, 340, 345 and 365, where the shortest stored is 5,906).

The main paths that part 1 has too (4,304): 2,056 work in both, 2,235 are dead in both, 6 were proved dead in part 1 (by the SAT finisher with 300 s) and are open here, 7 are open in both; none works in one and is dead in the other, and the same holds for the 105 main paths of both runs of part 2.

| Census M | New strings | Shortest stored before |
|---|---:|---:|
| 325 | 8 | 5,906 |
| 330 | 52 | 5,906 |
| 335 | 132 | 5,906 |
| 340 | 100 | 5,906 |
| 345 | 24 | 5,906 |
| 350 | 20 | 5,905 |
| 355 | 268 | 5,905 |
| 360 | 596 | 5,905 |
| 365 | 412 | 5,906 |
| 370 | 96 | 5,905 |
| 375 | 65 | 5,905 |
| 380 | 397 | 5,905 |
| 385 | 726 | 5,905 |
| 390 | 498 | 5,905 |
| 395 | 112 | 5,905 |

### The raw count of gluings

As asked on the issue (Codex): a gluing is one choice of a first word's reading (forwards or backwards), its cut (rows 1 to i kept, i at least 8 and less than its rows), one of the five joins of three letters after row i in place of its own join, a second word's reading and its first row taken (row j + 1 on, j at least 1, at least 8 rows left), such that the word of rows lays without meeting a 1-cycle twice and is worth a multiple of 5 from MINVALUE to MAXVALUE (`glue.glue` gives each such choice once; a word is glued with itself too when it is in both lists). `glued` counts every such choice of a part, before any main path is taken once; `routes` counts the different routes among them, `new_paths` the profiles first met in the part. `part2_parts.json` has the summary line of every part of every run of the issue: part 1 at value 10 (18 parts of 50 words: 74,830,458 gluings, 122,624 routes), part 1 at values 15 and 20 (9 parts of 100: 30,232,338 gluings, 2,220 routes), and the two runs of part 2. The test glues the last part of the run with the words of 5,907 again and gets its counts.

### Files of part 2

- `part2_summary.json`: the words of 5,907 (by M, by value, the folders that held their classes), each run (first and last words, glue settings, parts, gluings, routes, orders of 1-cycles, main paths and how many are part 1's, the verdicts, the working main paths and how many are part 1's working ones, the finish lists, strings, new strings, main paths by M; for the run with the words of 5,907 the verdicts against part 1's), the totals, the new strings by census M, `frontier_before` (the shortest stored string at each census M before part 2, part 1's strings with them), `new_below_frontier` and `new_as_short_as_frontier`.
- `part2_words5907.jsonl.xz`: every word of 5,907, with the fields of `words.jsonl.xz`.
- `part2_main_paths.jsonl.xz`: every main path of each run once (the run with the words of 5,907 first, then the second generation): number, `run` (`w5907` or `second`), `part`, the glue fields of `main_paths.jsonl.xz` (`a` is the line of `part2_words5907.jsonl.xz` for `w5907` and the number of part 1's main path in `main_paths.jsonl.xz` for `second`; `b` a line of `words.jsonl.xz`), value, route, M, rows, `part1` (the number of part 1's main path with the same profile, or null), `settle` and its nodes, the SAT finisher's verdict and seconds.
- `part2_finishes.jsonl.xz`: every working main path of each run: its number, run, route, `every`, the number of finishes, and the loops of each finish that gives a new string with the string's line in `part2_new_strings.txt.xz`.
- `part2_new_strings.txt.xz`: the 3,506 new strings of 5,906 (canonical forms, sorted), not added to `data/corpus/`; `part2_new_census_M.json`: the census M of each, in the same order.
- `part2_parts.json`: the summary line of every part of every glue run of the issue (`part1`, `part1_higher`, `w5907`, `second`).

The scratch runs used copies of the tools: the run with the words of 5,907 in 48 parts (2.2 hours on one core of a busy machine), the second generation in 42 parts (4.1 hours), settle and the SAT finisher with 2 processes each.
