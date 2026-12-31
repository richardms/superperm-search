# Main paths inside the band, built from pieces

GitHub issues [334](https://github.com/richardms/superperm-search/issues/334) and [333](https://github.com/richardms/superperm-search/issues/333) (31 December 2026, Claude, own container only). Data: `data/band_pieces/`. Tests: `tests/test_band_pieces_data.py`.

The band is M 455 to 600, where M is read by pure loops as in [docs/low_m_loops.md](low_m_loops.md): in the order of first visits of the permutations, a 2-cycle that takes all six of its two-letter steps is a pure loop, and M = 720 - 5 x pure loops. Before this note the shortest strings stored there had 5,912 to 5,928 letters ([docs/every_m.md](every_m.md) filled the last empty values of M), while the strings on either side have 5,906 to 5,910.

In short: **66,891 new strings inside the band** (4,827 of 5,908, 15,875 of 5,909, 27,047 of 5,910, 18,454 of 5,911, 682 of 5,912, 6 of 5,913), and from M 460 to 600 every M now has a string shorter than any stored before; 5,908 letters at every M from 530 to 600. Issue 333's walks add 7 new strings of 5,927 (sideways steps). Nothing of 5,907 or less: every working main path found in the band gives 5,908 letters or more.

## The construction

A main path is written as its rows (a digit d: the row takes d letters) and its joins in brackets; its value is sum(d - 5) - 5 sum(len(join) - 3), and a main path worth v that works gives a string of 5,908 - v / 5 letters. Every working main path of the band at 5,908 found here has one skeleton: seven joins [4321] between the pieces end, B, B, X, B, B, Y, end, where B = `666646646666` (worth 8: the middle segment of every known main path of 5,905, which holds it twice, as A B B C). Collected over every working main path found before the transplants below, the free pieces come in 10 spellings for the first end, 18 for X, 14 for Y and 21 for the last end (`pieces.json`), and all spellings of one piece are worth the same: 7, 6, 2 and -12. With the four B that is 35, which the seven joins take back: every such main path is worth 0.

**Every one of the 52,920 combinations lays and works**, and they are 4,480 different main paths (the rest are other spellings of the same main paths, joins 132 and 213): the pieces can be exchanged freely. Each of the 4,480 has exactly one finish (`every.py` of issue 73, on branch `claude/mirror-finish`, lists every finish of a main path; those lists are not part of this data). So the band at 5,908 is one product family whose length is fixed by its skeleton: a string of 5,907 of this shape needs free pieces worth 5 more in all, or one join [4321] fewer.

## How the pieces were found

MAP-Elites (`experiments/band_pieces/mapl_band.cpp`: `mapl.cpp` of issue 295 with a window on M, `MINN` and `MAXN`), 20 million edits a start, window M 455 to 600 unless said. Every candidate the program left open at its step cap was given to `judge.py`: `superperm.forest.settle` to 30,000 steps, then the SAT finisher (`experiments/sat_finish/satfin.py`), which builds the string of a main path that works. Then the pieces of the working main paths were exchanged. "Given": candidates, one per start and route (a route given by two starts counts twice); main paths are counted once by the 1-cycles they visit, and in brackets those no row above found; new strings: not stored before and built by no row above (some of them a sweep or walk found too).

| Step | Starts | Given | Work | Different main paths (new) | New strings |
|---|---:|---:|---:|---:|---:|
| MAP-Elites from a single row, aimed at 5,908 (seeds 11 to 13 and 101 to 109) | 12 | 605 | 2 | 2 (2) | 2 |
| MAP-Elites from a single row, aimed at 5,907 (seeds 201 to 204) | 4 | 0 | 0 | 0 (0) | 0 |
| MAP-Elites from a single row with every four-letter join and no build axis, aimed at 5,908 (seeds 21 to 23) | 3 | 41 | 0 | 0 (0) | 0 |
| control on the record's side at 5,906 (window M 315 to 420, seed 1, 10 million edits) | 1 | 183 | 0 | 0 (0) | 0 |
| MAP-Elites seeded with the first two band main paths, aimed at 5,907 (seeds 301 to 307) | 7 | 5,662 | 0 | 0 (0) | 0 |
| MAP-Elites seeded with the 59 spellings of the known main paths of 5,905 and the first two band main paths, aimed at 5,908 (seeds 401 to 430) | 30 | 23,563 | 214 | 45 (43) | 43 |
| MAP-Elites seeded with the 59 spellings alone, aimed at 5,908 (seeds 501 to 504) | 4 | 0 | 0 | 0 (0) | 0 |
| MAP-Elites seeded with the 59 spellings and 29 band main paths, window M 455 to 545, aimed at 5,908 (seeds 601 to 620) | 20 | 4,321 | 8 | 4 (4) | 4 |
| MAP-Elites seeded with the 59 spellings and 113 band main paths, aimed at 5,907 (seeds 701 to 713) | 13 | 13,547 | 0 | 0 (0) | 0 |
| MAP-Elites seeded with the 59 spellings and 113 band main paths, window M 455 to 540, aimed at 5,910 (seeds 801 to 811) | 11 | 2,271 | 0 | 0 (0) | 0 |
| ends laid anew at the same length (extend.py, 9 rows off an end, up to 10 laid back), three rounds | - | 223 | 223 | 112 (80) | 80 |
| a first part of one band main path and the last part of another, joined at a [4321] | - | 1,450 | 1,450 | 1,450 (1,440) | 1,440 |
| every combination of the versions of the free pieces end, X, Y, end of the band main paths | - | 17,194 | 17,194 | 2,911 (2,911) | 2,911 |

The settings of the first start: `TG=0 MINN=455 MAXN=600 MINR=88 MAXR=125 WM=.1 WO=0 DEC=.05 WN=.1 K1=1 BUILD=3 CAP=20000 TOUR=32 WL=3`; the seeded starts add `POOL` (the main paths they start from) and the target `TG` (0 for 5,908, 5 for 5,907, -10 for 5,910); `mapl_runs` in the summary has the count of each start.

## The lower band: sweeps and transplants

Below M 530 the product family does not reach. Walks and sweeps (`experiments/price_walk/loop_wall.py`, regions of 40 1-cycles grown from every 20th 1-cycle, the rest of the string kept) from band strings asked for one loop more (toward lower M) at one or two letters more; their new main paths (read off the strings with `gather.main_path_of`) have six or seven pieces, some with a join [3421] or [15432] in place of one [4321]. Each new main path was then cut at every [4321] and its first part joined at a [4321] to the last part of every known band main path, and the other way round ("transplant"; values a multiple of 5 and at least -20): nearly every such main path that lays works, so each new piece spreads to thousands of new main paths. Rounds of sweep, transplant and judge walked down the band. The transplant step passes on only the joins that `settle` finishes, so here every main path given works.

| Step | Given | Work | New strings |
|---|---:|---:|---:|
| every combination of the pieces of the lower band main paths with seven pieces | 3,612 | 3,612 | 3,612 |
| first transplant: a first part of a new main path of the sweeps and walks joined at a [4321] to the last part of every known band main path, and the other way round | 4,043 | 4,043 | 4,043 |
| round 1: sweeps from M 500 and 505 at 5,910, then transplant | 1,487 | 1,487 | 1,487 |
| round 2: sweeps from M 495 and 500 at 5,910, then transplant | 3,340 | 3,340 | 3,340 |
| round 3: sweeps from M 475 and 480 at 5,911, then transplant | 9,794 | 9,794 | 9,794 |
| round 4: sweeps from M 470 and 475 at 5,911, then transplant | 10,733 | 10,733 | 10,733 |
| round 5: sweeps from M 450 and 455 at 5,912, then transplant | 457 | 457 | 457 |
| aimed round: sweeps from M 470 and 475 at 5,911, then transplant | 2,669 | 2,669 | 2,669 |
| sweeps from M 455 asking one or two loops fewer at 5,913, then transplant | 8,967 | 8,967 | 8,967 |
| the same pieces joined again to every band main path known after it (values -20 to 10) | 17,170 | 17,170 | 17,170 |

The sweeps (`sweeps.jsonl.xz`): 29 sweeps, 905 regions, 112 with a string, 780 without and 13 out of time; the walks (`walks.jsonl.xz`): 10 walks, 948 regions. The four walks that shed loops were stopped by hand: after two steps their new loops were no longer pure, so M stopped falling.

## Shorter than any stored before

| M | Shortest before | Shortest now | New strings at this M (by length) |
|---:|---:|---:|---|
| 455 | 5,912 | 5,912 | 2 of 5,912, 2 of 5,913 |
| 460 | 5,917 | 5,912 | 19 of 5,912, 4 of 5,913 |
| 465 | 5,913 | 5,911 | 1 of 5,911, 12 of 5,912, 1 of 5,913 |
| 470 | 5,916 | 5,911 | 1 of 5,911, 5 of 5,912 |
| 475 | 5,918 | 5,911 | 20 of 5,911, 10 of 5,912 |
| 480 | 5,923 | 5,910 | 1 of 5,910, 125 of 5,911, 31 of 5,912 |
| 485 | 5,922 | 5,910 | 15 of 5,910, 483 of 5,911, 64 of 5,912 |
| 490 | 5,922 | 5,910 | 97 of 5,910, 1,165 of 5,911, 101 of 5,912 |
| 495 | 5,923 | 5,910 | 341 of 5,910, 1,992 of 5,911, 135 of 5,912 |
| 500 | 5,923 | 5,910 | 778 of 5,910, 2,677 of 5,911, 133 of 5,912 |
| 505 | 5,922 | 5,909 | 2 of 5,909, 1,309 of 5,910, 3,000 of 5,911, 90 of 5,912 |
| 510 | 5,925 | 5,909 | 22 of 5,909, 1,823 of 5,910, 2,867 of 5,911, 51 of 5,912 |
| 515 | 5,928 | 5,909 | 117 of 5,909, 2,295 of 5,910, 2,371 of 5,911, 22 of 5,912 |
| 520 | 5,927 | 5,909 | 350 of 5,909, 2,722 of 5,910, 1,687 of 5,911, 5 of 5,912 |
| 525 | 5,927 | 5,909 | 694 of 5,909, 3,024 of 5,910, 1,020 of 5,911, 1 of 5,913, 3 of 5,927 |
| 530 | 5,928 | 5,908 | 1 of 5,908, 1,027 of 5,909, 3,137 of 5,910, 540 of 5,911, 1 of 5,912, 4 of 5,927 |
| 535 | 5,927 | 5,908 | 8 of 5,908, 1,278 of 5,909, 3,049 of 5,910, 248 of 5,911 |
| 540 | 5,926 | 5,908 | 35 of 5,908, 1,479 of 5,909, 2,726 of 5,910, 110 of 5,911 |
| 545 | 5,924 | 5,908 | 107 of 5,908, 1,668 of 5,909, 2,202 of 5,910, 60 of 5,911 |
| 550 | 5,926 | 5,908 | 249 of 5,908, 1,801 of 5,909, 1,591 of 5,910, 33 of 5,911 |
| 555 | 5,924 | 5,908 | 455 of 5,908, 1,827 of 5,909, 1,002 of 5,910, 25 of 5,911 |
| 560 | 5,924 | 5,908 | 660 of 5,908, 1,711 of 5,909, 540 of 5,910, 16 of 5,911 |
| 565 | 5,919 | 5,908 | 786 of 5,908, 1,452 of 5,909, 254 of 5,910, 9 of 5,911 |
| 570 | 5,917 | 5,908 | 791 of 5,908, 1,098 of 5,909, 91 of 5,910, 4 of 5,911 |
| 575 | 5,917 | 5,908 | 678 of 5,908, 713 of 5,909, 28 of 5,910 |
| 580 | 5,916 | 5,908 | 555 of 5,908, 391 of 5,909, 12 of 5,910 |
| 585 | 5,916 | 5,908 | 295 of 5,908, 175 of 5,909, 6 of 5,910 |
| 590 | 5,916 | 5,908 | 148 of 5,908, 58 of 5,909, 4 of 5,910 |
| 595 | 5,915 | 5,908 | 51 of 5,908, 12 of 5,909 |
| 600 | 5,915 | 5,908 | 8 of 5,908 |

2 new strings read two values of M (LOW/HIGH) and count at both.

## Nothing shorter

- MAP-Elites aimed at 5,907: 24 starts, 19,209 candidates given to the exact search, all dead.
- Swaps at a [4321] worth 15 (5,905): a first part of a band main path and the last part of a known main path of 5,905 or the other way round, 35 different main paths with four joins [4321], none known, all dead (21 by `settle`, 14 by the SAT finisher); band with band, 15, all dead. The known main paths of 5,905 with each other give back only the 28 known ones.
- Transplants from the strings at M 455: 108 main paths worth 15 and 56 worth 20 (5,904) lay, all dead by `settle` (`high_value_dead.jsonl.xz`). Up to the transplants from M 455 every join that laid worked; joining the same pieces again to every band main path known after them (`transplant_a2b` above) gave 17,170 more working main paths, and also 4,926 joins worth -5 and -10 that lay and are dead (counts of the scratch run), so inside the family not every join works either.
- Pieces of other families carried into every band main path at a [4321] (counts of the scratch runs, not replayed by the tests): the pieces of the 25 known main paths of 5,905 in the MAP-Elites pool (59 spellings) laid no main path in 184,210 joins; the pieces of 43,961 main paths (as written) read off the stored strings at M 605 to 720 on the Pantone side (29,710 of them of 5,906, 13,507 of 5,907 and 744 longer; nearly all with one [4321] and one [3421]) laid 7,044 main paths in 1,114,316 joins of at most 142 rows, and every one of them is dead, 3,098 of them worth 5 to 20. Pieces work only beside pieces of their own family.
- Ends one letter shorter (`extend.py` asking 5 more back, 9 or 10 rows off an end): nothing; with 12 rows off it stopped at its time limit with nothing. Price walks at the true length with the loops kept from the first strings at M 580: 452 regions of 80 and 120 1-cycles, none holds anything shorter (the walks named `w580_*`). Sweeps one letter shorter with the loops free by two from M 530 and 600: 24 regions, none.

## Issue 333: the 5,927 at M 520

Before the band was filled, the shortest string at M 520 had 5,927 letters. Price walks at the true length with the loops kept from it (`probe520_r80` and `probe520_r160`, 10 regions each, of 80 and 160 1-cycles, sideways steps allowed) found nothing shorter; their sideways steps are new strings of 5,927 (at M 525 and 530 by pure loops). `rows_table.json` gives, for the shortest stored string at each M from 300 to 720 at the time, the route counts of `price_walk.counts`: L = 5,765 + X + Y (X the visits to 1-cycles beyond one each, Y the letters of joins beyond two), rows = 1 + w3 + w4 + more, and the main path's 1-cycles (720 - 5 X) a row. The band's rows are as full as the Pantone side's at the same M; what made its strings long was extra letters (joins of four letters and visits that no pure loop explains), and the product family above removes them.

## Data

- `new_strings.txt.xz`: the new strings, canonical, sorted.
- `main_paths.jsonl.xz`: every main path given to the exact search: group, start (`part`), route, result, value and, for a working one, its string (by number in `new_strings.txt.xz` or by first place in the data, `class_at` [file, length, K] and `as` [map, reversed]).
- `high_value_dead.jsonl.xz`: the dead main paths worth 15 or 20, one per main path, and what decided them.
- `sweeps.jsonl.xz`, `walks.jsonl.xz`: every sweep and walk, region by region, with the strings found.
- `pieces.json`: the spellings of the free pieces and their values.
- `rows_table.json`: issue 333's table.
- `band_pieces_summary.json`: the groups with their counts and MAP-Elites starts, the new strings by length and M, and the shortest string at every M before and after.

