# Glue main paths of different families as words of rows

GitHub issue 273 (29 December 2026, Claude, own container only). Tools: `experiments/glue/glue.py` and `experiments/glue/judge.py` (this issue), the SAT finisher `experiments/sat_finish/sat_list.py` (issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/glue/`. Tests: `tests/test_glue.py`, `tests/test_glue_data.py`.

The stored strings of 5,906 and 5,907 fall into three islands, by M (the 1-cycles on the main path) and by their distance in walked 2-cycles from the nearest published string of 5,905 (the measure of issue 77, best renaming and direction): Egan's kind and others, M below 200 and 62 or more apart; the record's side, M 300 to 449 and 0 to 22 apart; the Pantone side, M 600 and more and 45 to 61 apart. Nothing stored at any length up to 5,959 lies 23 to 44 apart, and of the stored strings of 5,906 and 5,907 that read as one main path with whole 2-cycles none has M from 200 to 299 or from 450 to 599 (`docs/band.md` has the second gap for 5,905 to 5,912; the tables are in [the issue](https://github.com/richardms/superperm-search/issues/273), measured with `experiments/structure_census` on 29 December). Can main paths that are part one island, part another, be finished?

In the tested glue runs no new structural hybrid was found. Some cross-island glued paths do work (see the table below), but their finished strings remain in the existing structural families. At 5,905 and 5,906 no archived undecided glued main path of 43 rows or more remains open; the 1,348 that stay open at 5,906 have at most 42 rows and M at most 230: short main paths of the wall's kind (issues 135 and 151). 150 of them, of 36 rows or more, have M from 200 to 230, inside the gap; the SAT finisher left them open within 30 seconds to 5 minutes. Inside the islands gluing gives 392 new working main paths of 5,906 and **428 new strings of 5,906** (in no other file of `data/`): 380 on the Pantone side, the same 2-cycles as a stored Pantone-side string, and 48 of the record's type, 1 walked 2-cycle from a published string. No new structure.

## The idea

A main path is a word of rows (a row of d 1-cycles of one 2-cycle) and joins, and the word is relative: laid from any permutation it gives a main path. So the first i rows of a word A, a join, and the rows of a word B from row j on make a word again. It is a main path if it lays without meeting a 1-cycle twice; its value is the sum of its parts (a row of d 1-cycles is worth d - 5, a join of four letters -5), and a value of 15, 10, 5 or 0 means a string of 5,905, 5,906, 5,907 or 5,908 once loops finish it. `glue.py` lists every such main path of two lists of words (both readings of each word, every cut, the five joins of three letters as glue, at least 8 rows from each word) with a value from the least asked up to 15 that is a multiple of 5; `judge.py` takes each main path once per value (by the 1-cycles it visits in order, with its mirror image) and gives it to the exact loop solver `settle` with 100,000 nodes; the open ones of 36 rows or more went to the SAT finisher.

The archived runs used the original judge, which deduplicated by order alone, not by value. One order can occur at different values (the regression in `tests/test_glue.py` demonstrates this using actual glue outputs). The original author subsequently checked all nine original glue streams against both keys ([issue 273, 29 December](https://github.com/richardms/superperm-search/issues/273#issuecomment-8179837934)): every run has the same distinct count with either key, and the input counts agree with the archived summary (18,343,098 gluings, 20,820 distinct paths run by run). No paths were reported skipped, so the archived counts are unchanged. The corrected key is required for future mixed-value runs. Capped or untested paths are not exclusions.

## Words

- the record: the 91 spellings of the 28 known main paths of 5,905 (`extend.known_routes(5905)`);
- the stored main paths of 5,906 of issue 261 (`data/record_range/stored_5906_main_paths.jsonl.xz`) by M: the Pantone side (600 and more, 35), Egan's kind (below 200, 272) and the record type (300 to 449, 465; issue 50 and later).

## What was run

| Glued | First rows from | Last rows from | Glued main paths | Different | 5,904 | 5,905 | 5,906 | 5,907 | 5,908 |
|---|---|---|---:|---:|---|---|---|---|---|
| record+record | the record (91) | the record (91) | 2,801,232 | 363 |  | 28 work (all known), 14 dead | 14 open, 128 dead | 179 open |  |
| record+pantone | the record (91) | Pantone side (35) | 280,112 | 619 |  | 13 dead | 32 open, 251 dead | 146 open, 177 dead |  |
| record+egan | the record (91) | Egan's kind (272) | 1,767,290 | 786 | 77 dead | 7 open, 133 dead | 171 open, 160 dead | 224 open, 14 dead |  |
| pantone+pantone | Pantone side (35) | Pantone side (35) | 428,050 | 640 |  | 12 dead | 384 work, 57 open, 118 dead | 69 dead |  |
| pantone+egan | Pantone side (35) | Egan's kind (272) | 799,818 | 952 |  | 194 dead | 35 work, 378 open, 223 dead | 9 open, 113 dead |  |
| egan+egan | Egan's kind (272) | Egan's kind (272) | 2,476,901 | 389 |  | 44 open, 18 dead | 294 open, 31 dead | 2 open |  |
| rec6+pantone | record type of 5,906 (465) | Pantone side (35) | 1,298,617 | 4,961 |  | 68 dead | 43 work, 165 open, 956 dead | 1,306 open, 2,423 dead |  |
| rec6+egan | record type of 5,906 (465) | Egan's kind (272) | 8,476,868 | 12,053 | 98 dead | 12 open, 1,331 dead | 925 open, 4,250 dead | 2,981 open, 2,456 dead |  |
| record+pantone at 5,908 | the record (91) | Pantone side (35) | 14,210 | 57 |  |  |  |  | 2 open, 55 dead |

At 5,905 only the 28 known main paths of the record work again (from the record with itself). The 35 working main paths of the Pantone side and Egan's kind are the 35 stored Pantone-side main paths again: their last 9 rows are also the end of one of Egan's main paths.

## The SAT finisher

Runs (`sat_list.py`, any finish with whole loops; each verdict counted once, in the first run that holds it, since a run's output can start with lines copied from an earlier run): `all_sat` (56 cases, 60 seconds each), `big_sat` (4 cases, each decided within a second), `mid10_sat` (125 cases, 60 seconds each), `mid15_sat` (22 cases, 300 seconds each), `r6e10_sat` (520 cases, 30 seconds each), `r6e15_sat` (8 cases, each decided within a second), `r6p10_sat` (51 cases, 30 seconds each), `rp_sat` (22 cases, 120 seconds each), `rp_sat_try` (2 cases, 120 seconds each), `rr_sat` (14 cases, each decided within a second). A main path met in two glue runs is counted in each.

| Worth | Rows | Open after settle | SAT: dead | SAT: open | Not given to it |
|---|---|---:|---:|---:|---:|
| 5,905 | under 36 | 22 | 0 | 2 | 20 |
| 5,905 | 36 or more | 41 | 39 | 2 | 0 |
| 5,906 | under 36 | 1,170 | 2 | 54 | 1,114 |
| 5,906 | 36 or more | 866 | 686 | 180 | 0 |
| 5,907 | under 36 | 2,839 | 0 | 0 | 2,839 |
| 5,907 | 36 or more | 2,008 | 0 | 0 | 2,008 |
| 5,908 | 36 or more | 2 | 0 | 0 | 2 |

Open main paths under 36 rows are the short main paths that neither `settle` nor the SAT finisher decides (issues 135 and 151), and the SAT finisher was not given most of them; it was not given the 4,847 open ones worth 5,907 either. The 24 worth 5,905 that stay open all come from egan+egan. 8 of them are dead in stored data, as main paths of issue 151's wall (`data/wall`) or issue 155's wider make (`data/wider_wall`): 3 decided elsewhere, 2 by the group-size test, 2 by the SAT finisher within 5 seconds, 1 in the wall; 13 are open there too (9 in the wider make's 877 open groups, 4 in the wall), and 3 are in neither.

### The low-M hill (30 December follow-up)

For `165 <= M <= 205`, the [follow-up in issue 273](https://github.com/richardms/superperm-search/issues/273#issuecomment-8225189229) quotes 2,657 rows that were open **after settle**. Of these, the published archive already records 109 SAT-dead rows:

| Length | Open after settle | SAT dead | SAT open | Not sent to SAT | Still open in this archive |
|---|---:|---:|---:|---:|---:|
| 5,905 | 31 | 8 | 3 | 20 | 23 |
| 5,906 | 750 | 101 | 141 | 508 | 649 |
| 5,907 | 1,875 | 0 | 0 | 1,875 | 1,875 |
| 5,908 | 1 | 0 | 0 | 1 | 1 |
| **Total** | **2,657** | **109** | **144** | **2,404** | **2,548** |

These are archived route occurrences counted run by run, not distinct completion problems or a global unresolved count. The same follow-up reports a new sample of ten of the 1,875 previously untested 5,907 rows: two dead and eight still open. Those individual receipts are not in the archive, so this table describes only the published archive; no further exclusions are credited here.

## New main paths and strings of 5,906

427 different working main paths of 5,906: 35 stored ones (the Pantone side's) and 392 new ones. Every finish of each (`finish_all.py`, all complete): 428 strings, all new.

| M | 370 | 375 | 385 | 390 | 395 | 645 | 650 | 655 | 660 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New main paths | 1 | 2 | 1 | 4 | 4 | 103 | 193 | 81 | 3 |
| New strings | 4 | 8 | 4 | 16 | 16 | 103 | 193 | 81 | 3 |

- Pantone side (M 645 to 660): 380 main paths with one finish each. No stored main path of 5,906 had M 655 or 660 (`data/record_range`).
- Record type (M 370 to 395): 12 main paths, 4 finishes each: record-type starts with a Pantone-side end glued on.
- Walked 2-cycles apart from the nearest published string of 5,905: 48 at 1, 380 at 46. From the nearest string of the 35 stored Pantone-side main paths: 380 at 0, 18 at 46, 18 at 50, 6 at 51, 3 at 53, 3 at 55.

## Files

- `glue_summary.json`: the words, every run (the words, least and most value, rows kept at least, glued main paths, different ones, the count of each result by length, the open ones by size and SAT verdict), the SAT runs, the working main paths of 5,906, the new strings by M and their distances.
- `glued.jsonl.xz`: every different glued main path of every run that `settle` did not prove dead: `run`, the words `a` and `b` (line numbers in the lists above), `ra` and `rb` (1: read backwards), `i` (rows kept from a), `j` (first row taken from b), `join`, `value`, `length`, `rows`, `route`, `result` and `nodes` of `settle`, `known` (one of the 28 known main paths of 5,905), `sat` (each SAT verdict: run, result, seconds) and `sat_result`.
- `main_paths.jsonl.xz`: the new working main paths (`L`, `route`, `rows`, `M`, `runs`) with every finish: `loops` and `new` (line of `new_strings.txt.xz`), `apart` and `apart_pantone`.
- `new_strings.txt.xz`: the 428 new strings of 5,906, one class a line (canonical form), sorted by sha256.
