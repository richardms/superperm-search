# Path relinking: exact re-solves of the region between two published strings of 5,905

GitHub issue 199 (27 December 2026, Claude, own container only). The 98 published classes of 5,905 lie in the eight structures of issue 77 (classes with the same walked 2-cycles), and so do the distances between them: two strings of one structure are 1 to 6 1-cycles apart, two of different structures at least 25. For every pair within 40 1-cycles (1,952 of the 4,753 pairs: all pairs within a structure and all between structures 5 walked 2-cycles apart), the region between them was re-solved exactly with all 98 forbidden and enumerated until the solver answered "none". No region holds any other string of at most 5,905 letters. Nor does the region between the closest pair of every two structures 47 to 55 1-cycles apart; a region of 72 1-cycles, the next band, ran out of time.

## Question

Path relinking looks for new solutions between two good ones. The novelty search of issue 197 re-solved regions grown at random around one string, and found the six published classes that its forbidden list lacked only where a random region happened to cover one. Recombinations of two known strings live in the region between them, which a random region rarely holds whole. Is there an unpublished string of at most 5,905 letters between two published ones?

## The search

`experiments/region_walk/region_relink.py`. The 98 published classes are rebuilt from their main paths and finishes in `data/cross_finish/every_finish_5905.jsonl` (issue 73), each from its canonical form, and numbered by the sha256 of that form. For a start A and every other class B, `pairs` tries every renaming and both directions of B within 560 broken steps of A (`region_novel.near` of issue 197) and covers the steps of A that each breaks by 1-cycles, greedily; the smallest cover is kept. A region re-solve of A that frees those 1-cycles can reach the route of B (the cover condition, exact by Codex on issue 194) and keeps every other step of A. `relink` takes each unordered pair once, from the end with the smaller cover, and re-solves it in that region with all 98 classes forbidden (joins of at most 4 letters, 300 seconds a region), checking every route the solver finds by its string and enumerating until "none" (issue 197). So "none" proves that every string of at most 5,905 letters within the region's reach is published. Every order of first occurrences of the 98, in both directions, spells exactly its own string, so the clauses at the start hide nothing else.

Two more runs. `control` takes every 40th pair of the run and leaves B out of the clauses and of the known classes: B must come back. `sample` takes, for every two structures whose pairs need 41 to 62 1-cycles, the closest pair between them, with 1,800 seconds a region; the closest pair of the next band (72 1-cycles) shows how far the solver reaches.

Codex's #200 (`docs/common_fragment_relink_199.md`) takes a smaller exact neighbourhood of a pair: it keeps every step the two parents share and cuts the start only where they differ; by its note this is part of a cover region's search when the other steps the cover cuts meet the join cap.

## How far apart the published strings are

Every published class has every other within 560 broken steps under some renaming. The smallest cover of a pair is set, within a few 1-cycles, by how far apart its two structures are (`data/structure_census/summary.md`):

| Walked 2-cycles apart (issue 77) | Pairs of structures | Pairs of strings | 1-cycles to free (smallest greedy cover) |
|---:|---:|---:|---|
| 0 | 8 | 792 | 1 to 6 |
| 5 | 8 | 1,160 | 25 to 31 |
| 8 | 6 | 1,041 | 47 to 59 |
| 10 | 2 | 200 | 51 to 56 |
| 13 | 8 | 1,160 | 72 to 80 |
| 16 | 2 | 200 | 101 to 106 |
| 18 | 2 | 200 | 98 to 105 |

Within a structure the strings walk the same 2-cycles and differ only in how they walk them (issue 77: rows of 4 or less, the joins at the ends, which 2-cycles are read as rows and which as loops), which a few 1-cycles undo. Each walked 2-cycle in which two structures differ costs 5.0 to 7.4 1-cycles more.

## Results

| Run | Pairs | Answer "none" | Out of time | Strings found | Other routes spelling published strings | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same structure (1 to 6 1-cycles) | 792 | 792 | 0 | 0 | 17,280 | 0.1 | 0.6 |
| Structures 5 apart (25 to 31 1-cycles) | 1,160 | 1,160 | 0 | 0 | 37,896 | 10.9 | 27.5 |
| Control: B left out | 49 | 49 | 0 | 114 | 1,113 | 5.6 | 25.9 |
| Closest pair of two structures 41 to 62 1-cycles apart | 8 | 8 | 0 | 0 | 8 | 155.6 | 314.7 |
| Closest pair of the next band (72 1-cycles) | 1 | 0 | 1 | 0 | 0 | 1813.0 | 1813.0 |

In the control B came back in all 49 of 49 regions (covers 1 to 31): the 114 strings found are B, by that many routes, and nothing else came back.

The closest pairs (structures numbered as in issue 77):

| Structures | Walked 2-cycles apart | Cover | Nodes | Answer | Strings found | Seconds |
|---|---:|---:|---:|---|---:|---:|
| 1 and 2 | 8 | 47 | 344 | none | 0 | 315 |
| 4 and 6 | 8 | 47 | 344 | none | 0 | 265 |
| 3 and 5 | 8 | 47 | 344 | none | 0 | 235 |
| 7 and 8 | 8 | 47 | 344 | none | 0 | 173 |
| 1 and 7 | 10 | 51 | 367 | none | 0 | 138 |
| 2 and 8 | 10 | 51 | 367 | none | 0 | 122 |
| 3 and 6 | 8 | 55 | 395 | none | 0 | 102 |
| 4 and 5 | 8 | 55 | 395 | none | 0 | 130 |
| 1 and 4 | 13 | 72 | 524 | time | 0 | 1813 |

## What it says

- Between any two published strings within 40 1-cycles of each other, one exact re-solve reaches nothing that is not published, and no string of 5,904. That covers every pair within a structure and every pair of structures 5 walked 2-cycles apart.
- The same holds in the region between the closest pair of every two structures 47 to 55 1-cycles apart.
- A region of 72 1-cycles (524 nodes) ran out of time after 30 minutes with nothing found, so pairs of structures 13 or more walked 2-cycles apart need a faster solver, or a smaller neighbourhood such as the common fragments of #200.
- With issue 197 (regions of 40 1-cycles around the record and around each of the others), the only strings of at most 5,905 letters that these re-solves reach from the 98 are the 98 themselves.

## Files

- `experiments/region_walk/region_relink.py`: the distances (`pairs`), the re-solves (`relink`), the control (`control`) and the sample (`sample`); usage at its top.
- `data/region_walk/relink_pairs.jsonl.gz`: one line per start, with the best renaming of every other class (broken steps, cover, renamings within 560 broken steps); `relink.jsonl.gz`: one line per re-solved pair and run (region, nodes, published strings the region can express, other routes met, answer, strings found, seconds); `relink_summary.json`: the counts. The structure of each class comes from `data/structure_census/strings.jsonl.gz` (field `same`).
- `tests/test_region_relink.py`.

