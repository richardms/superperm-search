# Census of the stored strings of 5,905 to 5,907 by structure (issue 77)

Made by `experiments/structure_census/census.py`. Walked 2-cycles: at least 4 of the 6 two-letter steps (a loop, or a row of 5 or 6 of the main path). Two strings are compared under all 5,040 renamings and both directions. Classes: strings linked by a chain of strings that are that close.

## How many really different strings

| length | strings | the same walked 2-cycles | at most 4 apart | share 90% | share 75% | share half |
|---|---|---|---|---|---|---|
| 5,905 | 98 | 8 | 8 | 1 | 1 | 1 |
| 5,906 | 522 | 263 | 49 | 38 | 35 | 6 |
| 5,907 | 1645 | 1552 | 324 | 39 | 39 | 9 |

## By source

New structures: classes of the same walked 2-cycles that hold no string of an earlier source (sources in this order). Apart: walked 2-cycles apart from the nearest string of an earlier source.

| source | length | strings | structures | new structures | apart: least | median | most |
|---|---|---|---|---|---|---|---|
| published 5,905 | 5,905 | 98 | 8 | 8 |  |  |  |
| Egan 5,906 | 5,906 | 83 | 81 | 81 | 75 | 85 | 96 |
| published 5,907 (Jupiter) | 5,907 | 1 | 1 | 1 | 65 | 65 | 65 |
| corpus | 5,906 | 3 | 3 | 3 | 4 | 4 | 4 |
| corpus | 5,907 | 1409 | 1409 | 1409 | 8 | 43 | 58 |
| issue 48 symmetric chains | 5,907 | 3 | 3 | 3 | 59 | 72 | 79 |
| issue 49 annealer harvest | 5,906 | 119 | 4 | 3 | 0 | 1 | 1 |
| issue 49 annealer harvest | 5,907 | 74 | 8 | 7 | 0 | 0 | 2 |
| issue 50 record-type | 5,906 | 70 | 8 | 8 | 1 | 11 | 22 |
| issue 70 mirror pairs | 5,906 | 5 | 3 | 1 | 0 | 0 | 66 |
| issue 70 mirror pairs | 5,907 | 59 | 54 | 54 | 62 | 71 | 76 |
| issue 73 crossing and flips | 5,906 | 168 | 167 | 167 | 4 | 8 | 24 |
| issue 73 crossing and flips | 5,907 | 75 | 73 | 73 | 2 | 8 | 24 |
| issue 73 complete lists | 5,906 | 70 | 6 | 0 | 0 | 0 | 0 |
| issue 75 re-readings | 5,906 | 4 | 3 | 0 | 0 | 0 | 0 |
| issue 75 re-readings | 5,907 | 24 | 20 | 5 | 0 | 0 | 1 |

## Families (classes that share half)

| length | strings | structures | walked | apart from the nearest 5,905 | sources | main paths |
|---|---|---|---|---|---|---|
| 5,905 | 98 | 8 | 122 to 126 |  | published 5,905 98 | 28 known |
| 5,906 | 256 | 11 | 121 to 123 | 0 to 22 | issue 49 annealer harvest 116; issue 50 record-type 70; issue 73 complete lists 70 | 70 known |
| 5,906 | 254 | 247 | 136 to 138 | 75 to 96 | issue 73 crossing and flips 168; Egan 5,906 78; issue 75 re-readings 4; corpus 3; issue 70 mirror pairs 1 | 8 known |
| 5,906 | 6 | 2 | 134 to 134 | 75 to 75 | issue 70 mirror pairs 4; Egan 5,906 2 | 3 known: `66466466466644666466466466`, `6646646646663[213]66[132]3666466466466`, `6646646646664[312]55[312]4666466466466` |
| 5,906 | 4 | 1 | 138 to 138 | 87 to 87 | issue 49 annealer harvest 3; Egan 5,906 1 | 1 known: `666646664466646666` |
| 5,906 | 1 | 1 | 136 to 136 | 88 to 88 | Egan 5,906 1 | 1 known: `6664664666446664664666` |
| 5,906 | 1 | 1 | 138 to 138 | 87 to 87 | Egan 5,906 1 | 1 known: `666466646646664666` |
| 5,907 | 1606 | 1538 | 122 to 142 | 0 to 95 | corpus 1409; issue 73 crossing and flips 73; issue 70 mirror pairs 51; issue 49 annealer harvest 49; issue 75 re-readings 22; published 5,907 (Jupiter) 1; issue 48 symmetric chains 1 | 29 known |
| 5,907 | 25 | 1 | 138 to 138 | 87 to 87 | issue 49 annealer harvest 25 | 0 known |
| 5,907 | 4 | 4 | 138 to 138 | 84 to 84 | issue 70 mirror pairs 3; issue 73 crossing and flips 1 | 1 known: `6663[312]65[213]46666[4321]66664[132]56[312]3666` |
| 5,907 | 3 | 3 | 136 to 136 | 86 to 87 | issue 70 mirror pairs 2; issue 73 crossing and flips 1 | 1 known: `66646[312]366636[312]4[312]636663[312]64666` |
| 5,907 | 2 | 2 | 139 to 140 | 83 to 84 | issue 70 mirror pairs 1; issue 75 re-readings 1 | 2 known: `66[312]3666366636663[312]66`, `66[312]366636663666` |
| 5,907 | 2 | 1 | 138 to 138 | 84 to 84 | issue 70 mirror pairs 1; issue 75 re-readings 1 | 2 known: `5664664666[4321]6664664665`, `5664664666[4321]666466466` |
| 5,907 | 1 | 1 | 138 to 138 | 80 to 80 | issue 48 symmetric chains 1 | 0 known |
| 5,907 | 1 | 1 | 140 to 140 | 92 to 92 | issue 48 symmetric chains 1 | 0 known |
| 5,907 | 1 | 1 | 136 to 136 | 85 to 85 | issue 70 mirror pairs 1 | 1 known: `66664[312]46636[312]4[312]63664[312]46666` |

## The structures of 5,905

Apart: walked 2-cycles in which two structures differ (the same for every pair of their strings).

| structure | strings | main paths | walked | loops | rows of 6 | apart from 1 | apart from 2 | apart from 3 | apart from 4 | apart from 5 | apart from 6 | apart from 7 | apart from 8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 25 | 15 | 122 | 64 | 58 | 0 | 8 | 5 | 13 | 13 | 5 | 10 | 18 |
| 2 | 25 | 15 | 122 | 64 | 58 | 8 | 0 | 13 | 5 | 5 | 13 | 18 | 10 |
| 3 | 10 | 10 | 124 | 69 | 55 | 5 | 13 | 0 | 16 | 8 | 8 | 5 | 13 |
| 4 | 10 | 10 | 124 | 69 | 55 | 13 | 5 | 16 | 0 | 8 | 8 | 13 | 5 |
| 5 | 10 | 10 | 124 | 69 | 55 | 13 | 5 | 8 | 8 | 0 | 16 | 13 | 5 |
| 6 | 10 | 10 | 124 | 69 | 55 | 5 | 13 | 8 | 8 | 16 | 0 | 5 | 13 |
| 7 | 4 | 3 | 126 | 72 | 54 | 10 | 18 | 5 | 13 | 13 | 5 | 0 | 8 |
| 8 | 4 | 3 | 126 | 72 | 54 | 18 | 10 | 13 | 5 | 5 | 13 | 8 | 0 |

Largest difference between two strings of 5,905: 18 walked 2-cycles; least number shared: 108.
