# Sideways walks at 5,905

GitHub issue 327 (30 and 31 December 2026, Claude, own container only). Tool: `experiments/price_walk/price_walk.py --sideways` (issue 247), unchanged. Data: `data/sideways_5905/`. Test: `tests/test_sideways_5905_data.py`.

**Question.** Is there a string of 5,905 that differs from one of the 98 published classes only inside a region of 80 or 120 1-cycles? Does such a region hold a string of 5,904? Every search at 5,905 before gave back only published strings: the four finishes of each of the 28 known main paths are exactly the 98 (#73), the price walks of #140 at D 2 met 39 published strings and no other, and laying ends and middles anew or gluing at the value of 5,905 (#300, #306, #313, #323) gave only the 28 known main paths. Sideways steps (another string at the same price, #247) had not been tried at 5,905.

## In short

- **No.** 2,400 regions asked: none holds a string of 5,904, and every string of 5,905 the walks met (52 classes) is one of the 98 published ones. In 3 regions the question for a shorter string ran out of time, in 16 more the question for another string of the same length.
- Walks from 12 of the record side's new strings of 5,906 (`data/record_glue`): 3 of them (from M 390, 400 and 415) stepped down to 5,905, landed on published strings and walked on among published ones.
- On the side, 18 new strings of 5,906, at M 400 (3), 405 (7), 410 (4), 415 (2), 420 (2), all from the walks from M 400 and 415; the walks from M 325 to 390 met only stored strings of 5,906.

## How

`price_walk.py START 1 0 SIZE 120 STEPS SEED OUT --sideways --card kmtotalizer` from a frozen copy of main aad7876 (the walk tool is the same on this branch). D 1, MU 0: the price is the true length. Each step grows a region of SIZE 1-cycles from a 1-cycle drawn by the seed (`lagrange_sweep.region_of`) and asks it first for a string at least one letter shorter than the walk's string, and if there is none for another string of the same length whose route leaves out at least one of the route's joins between the region's pieces and that the walk has not met (joins of at most four letters, 120 seconds for each question). The walk takes what it finds. M is read by pure loops: a 2-cycle that takes all six of its two-letter steps, in the order of first visits, is a pure loop, and M = 720 - 5 x pure loops.

Starts: published strings 0 and 49 (`published:I`, the I-th class of `region_relink.published()`), and 12 of the record side's new strings of 5,906 in `data/record_glue`, one at each of 12 values of M from 325 to 415, drawn with `random.Random(7)`.

## The walks

From published strings of 5,905 (each region asked for a 5,904 first):

| Start | Regions of | Seed | Regions | None to both | Sideways | Shorter | Shorter out of time | Sideways out of time | Taken |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| published 0 | 120 | 1 | 200 | 171 | 24 | 0 | 1 | 4 | 24 of 5,905 |
| published 49 | 80 | 2 | 400 | 391 | 9 | 0 | 0 | 0 | 9 of 5,905 |

From the record side's new strings of 5,906 (regions of 80, 150 steps, seeds 400 to 411; each region asked for a 5,905 first, and after a step down for a 5,904):

| Start M | Seed | Regions | None to both | Sideways | Down to 5,905 | Shorter out of time | Sideways out of time | Taken |
|---:|---:|---:|---:|---:|---|---:|---:|---|
| 325 | 400 | 150 | 141 | 7 |  | 0 | 2 | 7 of 5,906 |
| 330 | 401 | 150 | 134 | 14 |  | 0 | 2 | 14 of 5,906 |
| 335 | 402 | 150 | 135 | 12 |  | 1 | 2 | 12 of 5,906 |
| 340 | 403 | 150 | 130 | 15 |  | 1 | 4 | 15 of 5,906 |
| 345 | 404 | 150 | 117 | 33 |  | 0 | 0 | 33 of 5,906 |
| 355 | 405 | 150 | 111 | 38 |  | 0 | 1 | 38 of 5,906 |
| 365 | 406 | 150 | 115 | 35 |  | 0 | 0 | 35 of 5,906 |
| 370 | 407 | 150 | 114 | 36 |  | 0 | 0 | 36 of 5,906 |
| 380 | 408 | 150 | 116 | 34 |  | 0 | 0 | 34 of 5,906 |
| 390 | 409 | 150 | 120 | 28 | at step 47 | 0 | 1 | 13 of 5,906, then 16 of 5,905 |
| 400 | 410 | 150 | 116 | 33 | at step 55 | 0 | 0 | 16 of 5,906, then 18 of 5,905 |
| 415 | 411 | 150 | 122 | 27 | at step 21 | 0 | 0 | 7 of 5,906, then 21 of 5,905 |

In all: 2,400 regions: 2,033 "none" to both questions, 345 sideways steps, 3 steps down (each from 5,906 to 5,905), 3 where the question for a shorter string ran out of time and 16 where only the sideways question did.

## What the walks took

- 5,905: 52 different classes, all among the 98 published ones.
- 5,906: 260 different classes; 242 were stored in main's data (136 in `data/record_glue/new_strings.txt.xz`, 97 in `data/record_glue/part2_new_strings.txt.xz`, 6 in `data/menu/new_strings.txt.xz`, 2 in `data/price_walk_harvest/harvest_runs.jsonl.gz`, 1 in `data/segments/new_strings.txt.xz`), the other 18 nowhere (they are `data/sideways_5905/new_strings.txt.xz`).

## Reading

Re-solving one region of 80 or 120 1-cycles at the true length never left the published set at 5,905: a sideways step from a published string went to another published string, and the walks that came down from 5,906 near the record landed on published strings as well. With #73 and the re-lays and glue of #300, #306, #313 and #323 this is one more sign that the 98 are closed under small changes: none of the regions asked (around 52 of the 98 and 271 strings of 5,906 near the record) holds a 5,904 or another 5,905, apart from the few where a question ran out of time.

## Files

- `data/sideways_5905/walks.jsonl.xz`: one line a walk: its start and every string it took by place in main's data (`class_at` [file, length, K]: the K-th word of exactly that many digits 1 to 7 in the file) or by number in `new_strings.txt.xz` (`new`), each with the renaming [map, reversed] that gives the walk's own string; and every region asked: [1-cycle, region seed, answer to "a shorter string?", answer to "another string of the same length?", seconds, seconds of the second question, solver, solver of the second, nodes, budget, joins, joins of the second].
- `data/sideways_5905/new_strings.txt.xz`: the 18 new strings of 5,906, canonical form (`region_novel.canon`), sorted.
- `data/sideways_5905/sideways_summary.json`: the counts.
- `tests/test_sideways_5905_data.py`: the new strings are new superpermutations of 5,906 at the M given; every walk draws its regions from its seed and starts where it says; the answers fit together and name the steps taken; every string taken is one letter shorter (a step down) or another string of the same length not met before, differs from the string before only inside its region, and is published if it has 5,905 letters; the summary counts the walks; two regions of a published string, solved again, hold no 5,904.
