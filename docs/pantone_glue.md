# The Pantone side glued with itself at 5,906, and the climb to census M 715

GitHub issue 309 (30 December 2026, Claude, own container only). Tools: `experiments/glue/glue.py` (issue 273), `experiments/glue/glue_parts.py` (issue 305), the exact loop solver `settle`, the SAT finisher (`experiments/sat_finish/sat_list.py`, issue 82) and `experiments/cross_finish/every.py` (issue 73). Data: `data/pantone_glue/`. Tests: `tests/test_pantone_glue_data.py`.

`docs/glue_5905.md` glued the Pantone side's 1,455 stored main paths of 5,906 (census M 635 to 670, `data/glue_5905/pantone_words.jsonl.xz`) with each other at the values of 5,905 and 5,904. Here they are glued at the value of 5,906 itself (10), and then the climb: the highest working main paths glued with each other again, three times.

In short: **25,909 new strings of 5,906**, census M 650 to 715. The first 15 parts of the glue give 12,513 of them (census M 650 to 680); the climb gives 13,396 more and reaches census M 715. Before this note the shortest stored strings at census M 675 and above had 5,907 or 5,908 letters (5,906 at 670, 5,907 at 675, 5,908 at 680, 5,907 at 685, 5,907 at 690, 5,907 at 695, 5,907 at 700, 5,907 at 705, 5,908 at 710, 5,908 at 715, 5,908 at 720); 13,560 of the new strings lie there. Nothing works above M 715, and no glue of the highest main paths lays at the values of 5,905 or 5,904. All new strings walk the same 2-cycles as a stored string of the Pantone side, up to renaming and direction (issue 77's measure: 0 walked 2-cycles apart), so they are new strings of the Pantone side's own construction, not a new family.

## What was run

Every run: `glue_parts.py A B 10 10 8 10 OUT` glues the first words ten at a time (part P: first words 10P to 10P+9, both readings) with every last word (both readings), every cut, the five joins of three letters as glue, at least 8 rows from each word, worth exactly 10 (5,906 letters once loops finish it), and keeps each main path (`glue_parts.profile`: value, 1-cycles in order, allowed pure loops) once, in the first part that meets it. The runs used a copy of `glue_parts.py` that keeps the profiles as sha256 digests to save memory (on a test of two parts both gave the same files but for the seconds; the tests glue two parts again with `glue.py`). Then `settle` with 10,000 nodes on every main path, the SAT finisher with 120 s on every one that `settle` left open, and every different working route finished every way (`every.py`, 50 million nodes; every list is complete), each spelling on its own.

The words of each run:

* **pantone**: the 1,455 words with each other, first words 0 to 149 only (parts 0 to 14 of 146; the other parts run on). Codex's independent replay of these 15 parts on issue 309 found the same 66,006,825 gluings, 14,640 main paths and 12,513 new strings (and 19,622 different routes over the 15 parts; the table below adds up the different routes of each part, so it counts a route met in two parts twice).
* **climb1**: the pantone run's working main paths with M of 675 and more (458: 442 at 675 and 16 at 680, the highest it has), glued with each other.
* **climb2**: climb1's working main paths with M of 695 and more among its parts 0 to 13 (144: 132 at 695, 10 at 700, 2 at 705; these were the parts finished when the climb went on, judged first at M 685 and more), glued with each other.
* **climb3**: climb2's working main paths with M of 705 and more (128: 110 at 705, 16 at 710, 2 at 715), glued with each other.
* **higher**: the working main paths with M 705 to 715 of climb1's parts 0 to 13, climb2 and climb3 (264 different routes), glued with each other at the values of 5,905 and 5,904 (15 to 20): no gluing lays at all (27 parts).

| Run | First words | Last words | Parts | Gluings | Routes (each part's, added up) | Main paths | Work | Working M | Dead by `settle` | Open | Dead by SAT | Still open | New strings |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| pantone: the words with each other (first 15 parts) | 150 | 1,455 | 15 | 66,006,825 | 76,459 | 14,640 | 13,968 | 635 to 680 | 534 | 138 | 114 | 24 | 12,513 |
| climb1: the 458 highest of pantone | 458 | 458 | 46 | 65,186,152 | 252,510 | 15,460 | 14,692 | 645 to 705 | 677 | 91 | 70 | 21 | 9,292 |
| climb2: the 144 highest of climb1 | 144 | 144 | 15 | 6,614,576 | 32,413 | 4,739 | 4,388 | 680 to 715 | 269 | 82 | 65 | 17 | 2,510 |
| climb3: the 128 highest of climb2 | 128 | 128 | 13 | 5,353,496 | 25,235 | 3,281 | 3,072 | 690 to 715 | 177 | 32 | 21 | 11 | 1,594 |

The SAT finisher saw 174 different open main paths (an open main path can come up in two runs): 150 dead, 24 still open, 0 working. Every main path that does not work is short: M 140 to 385 in the pantone run and at most 405 in the climb, against M 635 to 680 for the working ones; the ones still open have 26 to 36 rows, where the SAT finisher seldom decides.

## The new strings

A finish's class is new when no file of `data/` stores it (`stored_strings`); each new class is counted for the first run that finished it. By census M (`gather.main_path_of` of the string and of its reverse, the lower M):

| Census M | Shortest stored before | New strings |
|---:|---:|---:|
| 650 | 5,906 | 231 |
| 655 | 5,906 | 1,413 |
| 660 | 5,906 | 3,745 |
| 665 | 5,906 | 4,230 |
| 670 | 5,906 | 2,730 |
| 675 | 5,907 | 3,824 |
| 680 | 5,908 | 3,280 |
| 685 | 5,907 | 2,426 |
| 690 | 5,907 | 1,828 |
| 695 | 5,907 | 1,338 |
| 700 | 5,907 | 662 |
| 705 | 5,907 | 172 |
| 710 | 5,908 | 28 |
| 715 | 5,908 | 2 |

From the climb alone: 294 at 670, 3,382 at 675, 3,264 at 680, 2,426 at 685, 1,828 at 690, 1,338 at 695, 662 at 700, 172 at 705, 28 at 710, 2 at 715.

## What it says

The Pantone side's main paths of 5,906 climb by glue: each step glues the highest working main paths with each other and finds working ones up to 10 higher, from M 670 (the stored words) to 680 (the first 15 parts), 705 (climb1), 715 (climb2) and no further (climb3: its highest are 715 again). At the top, the main paths of M 715 leave one pure loop of five 1-cycles; a main path of M 720 would leave none. Glued at the values of 5,905 and 5,904 the highest main paths lay nothing at all. So the climb gives many new strings of 5,906 where only longer ones were stored, all of the Pantone side's own construction, and no way down to 5,905.

## Files

* `runs.json`: the summary line of every part of each run (`pantone` parts 0 to 14, `climb1`, `climb2`, `climb3`, `higher`): `words`, `glued` (every reading, cut and join of a first word with every reading and cut of a last word that lays at the value, before any main path is taken once), `routes` (different routes), `new_orders`, `new_paths` (profiles no earlier part met) and `seconds`.
* `seeds.json`: the words of the climb's runs as path numbers of `main_paths.jsonl.xz`, in the order glued (a word's place there is its `a` and `b`).
* `main_paths.jsonl.xz`: the 38,120 main paths, each profile of each run once: `path`, `run`, `part`, the glue fields `a`, `ra`, `b`, `rb`, `i`, `j`, `join` (the first i rows of first word a, read backwards if ra, the join, the rows of last word b, backwards if rb, from row j on; in the pantone run a and b are lines of `data/glue_5905/pantone_words.jsonl.xz`, in the climb places in its `seeds.json` list), `value`, `route`, `M`, `rows`, `settle`, `nodes`, and for the open ones `sat` and `sat_seconds`.
* `finishes.jsonl.xz`: for each working main path, `path` and every finish (`loops`, and `k`: the line of its class in `new_strings.txt.xz`, or null for a class stored elsewhere).
* `new_strings.txt.xz`: the 25,909 new classes of 5,906, sorted; `new_census_M.json`: the census M of each, in the same order.
* `pantone_glue_summary.json`: the counts above (a run's `routes` adds up the different routes of its parts); `frontier_before` (the shortest stored length at each census M of 600 and more before this note, from the census of every stored class when packed) with a witness for each (`[file, length, k]`: the k-th word of that many letters 1 to 7 in the file's texts); `walked_as_a_word` (the new strings that walk the 2-cycles of a stored Pantone-side string of 5,906 up to renaming and direction: all of them).
