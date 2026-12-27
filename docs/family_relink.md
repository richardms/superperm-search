# Relinking inside Egan's family: exact re-solves between two of Egan's strings of 5,906

GitHub issue 202 (27 December 2026, Claude, own container only). Egan's 83 classes of 5,906 (`data/known/egan_7_5906_all83.txt`) are a family of their own: issue 77 found nothing between them and the 98 published classes of 5,905, and here no published class lies within 560 broken steps of any of them. Inside the family 269 of the 3,403 pairs lie within 560 broken steps, 65 of them within 55 1-cycles. The region between the two strings of each of those 65 pairs was re-solved exactly, asking for any string of at most 5,905 letters with all 98 published classes forbidden: 64 regions answered "none" and one ran out of time, and no string came back. Asked for strings of 5,906 instead, the same regions gave 55 other classes, all of them already in the repository's data.

## Question

The 98 published classes of 5,905 are one construction (issue 77), and our exact re-solves find nothing else of at most 5,905 letters near them: not in regions grown at random around each (issue 197), nor in the region between two of them (issue 199). Egan's strings of 5,906 are built another way. A string of 5,905 between two of them would start a second family of 5,905; strings of 5,906 between them would show how far Egan's family reaches.

## The search

`experiments/region_walk/family_relink.py`, on `region_relink.py` (issue 199) and `region_novel.py` (issue 197). `pairs` reads the 83 classes, numbers them by the sha256 of their canonical forms, and measures from each start every other class of the family and every published class of 5,905 as in issue 199: every renaming and both directions within 560 broken steps, the steps that each breaks covered greedily by 1-cycles, the smallest cover kept. `relink` takes each unordered pair within 55 1-cycles once, from the end with the smaller cover, and re-solves the start in that region (joins of at most 4 letters, 1,800 seconds a region), enumerating until "none". Three runs:

- `egan_5905`: at most 5,905 letters, the 98 published classes forbidden. "none" proves that no route of the region (joins of at most 4 letters) spells an unpublished string of 5,905 letters or less.
- `egan_5906`: at most 5,906 letters, the 98 and all 83 of Egan's classes forbidden, at most 50 strings a region.
- `egan_control`: every 4th pair at 5,906 with the other parent, B, left out of the clauses and of the known classes, at most 200 strings a region: B must come back.

Codex's PR #205 (`docs/egan_common_fragments_202.md`) tries the common-fragment neighbourhoods of #200 on these pairs, in fixed canonical orientations.

## How far apart Egan's strings are

Smallest greedy cover of each pair within 560 broken steps:

| 1-cycles to free | Pairs |
|---|---:|
| 2 | 2 |
| 18 to 24 | 5 |
| 36 | 1 |
| 46 to 52 | 57 |
| 62 to 66 | 13 |
| 80 to 96 | 42 |
| 108 to 128 | 28 |
| 140 to 172 | 40 |
| 190 to 216 | 38 |
| 228 to 282 | 43 |

Eight classes have no other within reach; 20 classes have 17 to 22 others within reach each, the rest at most 7.

## Results

| Run | Pairs | Answer "none" | Out of time | Strings found | Other routes spelling known strings | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| At most 5,905 letters | 65 | 64 | 1 | 0 | 0 | 22.7 | 1838.2 |
| At most 5,906 letters | 65 | 65 | 0 | 110 | 0 | 25.2 | 590.3 |
| Control: B left out | 17 | 17 | 0 | 45 | 0 | 25.6 | 530.5 |

Out of time at 5,905: the pair 33 and 78 (48 1-cycles, 351 nodes). The Lagrangian bound of issue 206 proves this region "none"; that work is recorded there.

At 5,906 the regions gave 55 classes other than Egan's 83 (110 finds in all, some class found from several pairs): 55 are spelled out in a data file of the repository, 55 named there by their sha256, and none is new.

In the control B came back in 17 of 17 regions (covers 2 to 52).

## What it says

- No two of Egan's strings within 55 1-cycles of each other have a string of 5,905 or less in the region between them, except that one region ran out of time.
- Egan's family is spread out: 191 of the 269 pairs within reach need 80 or more 1-cycles freed, and the other 3,134 pairs lie beyond 560 broken steps. Such regions are beyond what our solver decides in half an hour (issue 199: 72 1-cycles ran out of time), so relinking as done here reaches only the closest pairs.

## Files

- `experiments/region_walk/family_relink.py`: `pairs FAMILY WORKER WORKERS OUT` and `relink FAMILY PAIRS WORKER WORKERS MAXC TARGET SECONDS MOST OUT [--hide] [--step K]`.
- `data/region_walk/egan_pairs.jsonl.gz`: one line per start, every other class of the family (`family`) and every published class (`published`) within 560 broken steps, with broken steps, cover and renamings within reach; `egan_relink.jsonl.gz`: one line per region and run; `egan_relink_summary.json`: per run the settings and counts, and the check of the strings of 5,906 against the data.
- `tests/test_family_relink.py`.
