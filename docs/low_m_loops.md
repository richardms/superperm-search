# One loop more or one fewer at 5,906 on the low-M side

GitHub issue 328 (30 and 31 December 2026, Claude, own container only). Tool: `experiments/price_walk/loop_wall.py` (issue 257: `sweep`, and `shed` with `--gain` and `--down`), unchanged. Data: `data/low_m_loops/`. Tests: `tests/test_low_m_loops_data.py`.

M is read here by pure loops: in the order of first visits of the permutations, a 2-cycle that takes all six of its two-letter steps is a pure loop, and M = 720 - 5 x pure loops (the reading of issue 326's table of the shortest stored length at each M). All the new strings but 3 read the same M forward and backward; those 3 read M 165 one way and 170 the other and are counted at both. Where `gather.main_path_of` reads a string as one main path with whole 2-cycles as loops, its census M is one of its readings (22 of the 65 new strings; it reads the other 43 as no such main path). The walks' own reading (`price_walk.counts`, X loops) can count more loops than the pure ones (by 0 to 2 at the starts here), so their steps of one loop are not always steps of 5 in M.

Below M 200 the stored strings of 5,906 sit at a few values of M only: 207 at M 100, 5 at M 105, 5 at M 110, 12 at M 120, 31 at M 130, 2 at M 140, 7 at M 150, 3 at M 160, 3 at M 170, 10 at M 190 (Egan's kind; those at M 170 and 190 come from the closed chains of issue 112, `data/chain_parts/`). Between them nothing of 5,906 was stored at M 115, 125, 135, 145, 155, 165 or 175 to 185. Can one region re-solve give a string with one loop fewer or one more at the same length, and fill the gaps one loop at a time? And where the lengths grow, how short do the strings at the other values of M below 220 get?

In short: **65 new strings**, 8 of them of 5,906 (2 at M 125, 1 at M 130, 1 at M 145, 4 at M 155). No sweep finds a string of 5,906 at M 115, 135 or 165 from any of the stored strings of 5,906 next to them; at M 165 regions of 40 asked for at most 5,908 letters give seven strings of 5,907 (the shortest in main's data there has 5,944). The sweeps and walks give the first strings stored at M 40, 50 and 55 and strings shorter than the shortest stored at M 65, 125, 145, 155, 165, 175, 180, 185, 195 and 205. Nothing found is shorter than 5,906 letters.

## The sweeps

`loop_wall.py sweep START 5906 80 120 OUT --loops X-1 --every 20 --seed 1 --card kmtotalizer` (shed) or `--loops X+1:` (gain), X the start's loops as the walk reads them: 36 regions of 80 1-cycles, grown with `lagrange_sweep.region_of` (seed 1) from every 20th 1-cycle, each re-solved for a string of at most 5,906 letters with at most X - 1 loops (at least X + 1), the rest of the string kept. "None" proves that the region holds no such string (joins of at most four letters).

| From | Stored strings there | Asks for | Sweeps | Regions | Found | None | Out of time | Strings found (length at M) |
|---|---:|---|---:|---:|---:|---:|---:|---|
| M 100 | 207 | one loop fewer (M 105) | 1 | 36 | 0 | 35 | 1 | - |
| M 100 | 207 | one loop more (M 95) | 1 | 36 | 0 | 34 | 2 | - |
| M 105 | 5 | one loop fewer (M 110) | 1 | 36 | 4 | 32 | 0 | 5,906 at M 110: 1 |
| M 105 | 5 | one loop more (M 100) | 1 | 36 | 2 | 33 | 1 | 5,906 at M 100: 1 |
| M 110 | 5 | one loop fewer (M 115) | 5 | 180 | 0 | 180 | 0 | - |
| M 110 | 5 | one loop more (M 105) | 1 | 36 | 6 | 30 | 0 | 5,906 at M 105: 1 |
| M 120 | 12 | one loop fewer (M 125) | 1 | 36 | 5 | 31 | 0 | 5,906 at M 125: 2 (2 new); 5,906 at M 130: 1 (1 new) |
| M 120 | 12 | one loop more (M 115) | 12 | 432 | 0 | 416 | 16 | - |
| M 130 | 31 | one loop fewer (M 135) | 31 | 1116 | 0 | 1116 | 0 | - |
| M 130 | 31 | one loop more (M 125) | 1 | 36 | 0 | 36 | 0 | - |
| M 140 | 2 | one loop fewer (M 145) | 1 | 36 | 8 | 28 | 0 | 5,906 at M 145: 1 (1 new); 5,906 at M 150: 1 |
| M 140 | 2 | one loop more (M 135) | 2 | 72 | 0 | 72 | 0 | - |
| M 150 | 7 | one loop fewer (M 155) | 7 | 252 | 39 | 210 | 3 | 5,906 at M 155: 4 (4 new) |
| M 150 | 7 | one loop more (M 145) | 1 | 36 | 3 | 33 | 0 | 5,906 at M 145: 1 (1 new) |
| M 160 | 3 | one loop fewer (M 165) | 3 | 108 | 0 | 106 | 2 | - |
| M 160 | 3 | one loop more (M 155) | 3 | 108 | 27 | 72 | 9 | 5,906 at M 155: 4 (4 new) |
| M 170 | 3 | one loop fewer (M 175) | 3 | 108 | 0 | 108 | 0 | - |
| M 170 | 3 | one loop more (M 165) | 3 | 108 | 0 | 108 | 0 | - |
| M 190 | 10 | one loop fewer (M 195) | 1 | 36 | 0 | 32 | 4 | - |
| M 190 | 10 | one loop more (M 185) | 5 | 180 | 0 | 151 | 29 | - |

One sweep a start: where Sweeps equals the stored strings there, every one of them was swept that way, as are all those next to M 115, 135 and 165 toward them.

Each new string of 5,906 was swept again both ways (the ladder):

| From | Asks for | Sweeps | Regions | Found | None | Out of time | Strings found (length at M) |
|---|---|---:|---:|---:|---:|---:|---|
| new strings at M 125 (2) | one loop fewer (M 130) | 2 | 72 | 7 | 65 | 0 | 5,906 at M 130: 1 (1 new) |
| new strings at M 125 (2) | one loop more (M 120) | 2 | 72 | 4 | 62 | 6 | 5,906 at M 120: 1 |
| new strings at M 130 (1) | one loop fewer (M 135) | 1 | 36 | 0 | 36 | 0 | - |
| new strings at M 130 (1) | one loop more (M 125) | 1 | 36 | 3 | 30 | 3 | 5,906 at M 120: 1; 5,906 at M 125: 1 (1 new) |
| new strings at M 145 (1) | one loop fewer (M 150) | 1 | 36 | 5 | 31 | 0 | 5,906 at M 150: 1 |
| new strings at M 145 (1) | one loop more (M 140) | 1 | 36 | 2 | 34 | 0 | 5,906 at M 140: 1 |
| new strings at M 155 (4) | one loop fewer (M 160) | 4 | 144 | 27 | 117 | 0 | 5,906 at M 160: 3 |
| new strings at M 155 (4) | one loop more (M 150) | 4 | 144 | 19 | 114 | 11 | 5,906 at M 150: 3 |

## Toward M 165

At M 165 the shortest string in main's data has 5,944 letters, and the sweeps of 80 above find no string of 5,906 there. These sweeps ask again with room for two letters more (`loop_wall.py sweep START 5908 SIZE 120 OUT --loops X+1: --every E --seed 1 --card kmtotalizer`, or `--loops X-1`); the last starts from the new string at M 165 and asks for a string of 5,906 with as many loops (`--loops X:X`). A stopped sweep asked the first regions of its list only.

| Sweep | From (length at M) | Asks for | Region | Every | Regions | Found | None | Out of time | Strings found |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| probe_r40_170_0_gain_5908 | 5,906 at 170 | at most 5,908 letters, a loop more | 40 | 180 | 4 | 1 | 3 | 0 | 5,907 at M 165: 1 (new) |
| probe_r60_170_0_gain_5908 (stopped) | 5,906 at 170 | at most 5,908 letters, a loop more | 60 | 180 | 3 | 0 | 0 | 3 | - |
| 170_0_gain_5908 (stopped) | 5,906 at 170 | at most 5,908 letters, a loop more | 80 | 20 | 8 | 0 | 0 | 8 | - |
| 160_0_shed_5908 (stopped) | 5,906 at 160 | at most 5,908 letters, a loop fewer | 80 | 20 | 6 | 2 | 2 | 2 | 5,908 at M 170: 1 (new) |
| r40_160_0_shed_5908 | 5,906 at 160 | at most 5,908 letters, a loop fewer | 40 | 20 | 36 | 2 | 33 | 1 | 5,908 at M 170: 2 (new) |
| r40_160_1_shed_5908 | 5,906 at 160 | at most 5,908 letters, a loop fewer | 40 | 20 | 36 | 4 | 31 | 1 | 5,908 at M 170: 4 (new) |
| r40_160_2_shed_5908 | 5,906 at 160 | at most 5,908 letters, a loop fewer | 40 | 20 | 36 | 1 | 34 | 1 | 5,908 at M 170: 1 (new) |
| r40_170_0_gain_5908 | 5,906 at 170 | at most 5,908 letters, a loop more | 40 | 20 | 36 | 5 | 29 | 2 | 5,907 at M 165: 3 (new); 5,908 at M 165/170: 1 (new) |
| r40_170_1_gain_5908 | 5,906 at 170 | at most 5,908 letters, a loop more | 40 | 20 | 36 | 5 | 29 | 2 | 5,907 at M 165: 2 (new); 5,908 at M 165/170: 1 (new) |
| r40_170_2_gain_5908 | 5,906 at 170 | at most 5,908 letters, a loop more | 40 | 20 | 36 | 5 | 29 | 2 | 5,907 at M 165: 2 (new); 5,908 at M 165/170: 1 (new) |
| after_new_33_same_loops | 5,907 at 165 | at most 5,906 letters, as many loops | 80 | 20 | 36 | 0 | 36 | 0 | - |

From M 170, regions of 60 and 80 asked for 5,908 letters ran out of time in 11 of 11; of the 220 regions of 40, 9 ran out of time and the others took 2 to 117 s. From M 160, the walk's reading of a loop fewer let in strings of 5,908 at M 170, not 165.

## The walks

`loop_wall.py shed START SIZE SECONDS OUT --slack 2 --steps N --every 20 --seed S --down [--gain] --card kmtotalizer`: each step asks the same regions (from every 20th 1-cycle, in an order drawn from the seed) for a string with at least one loop fewer (`--gain`: one more) and at most the walk's length, then one and two letters more, and takes the first found; a pass at the true length over the same regions then takes every shorter string with as many loops.

| Walk | Start (length at M) | Way | Region | Seconds | Steps | Regions | Out of time | Strings taken (length at M) |
|---|---|---|---:|---:|---:|---:|---:|---|
| shed160 | 5,906 at 160 | fewer loops | 80 | 120 | 6 | 564 | 15 | 5,908 at 170, 5,909 at 175, 5,910 at 185, 5,909 at 190, 5,910 at 205, 5,912 at 210, 5,913 at 215 |
| shed170 | 5,906 at 170 | fewer loops | 80 | 120 | 6 | 557 | 15 | 5,908 at 175, 5,908 at 180, 5,910 at 185, 5,910 at 195, 5,912 at 200, 5,914 at 205 |
| gain190_r80 (stopped) | 5,906 at 190 | more loops | 80 | 120 | 1 | 71 | 33 | - |
| gain190 | 5,906 at 190 | more loops | 60 | 180 | 4 | 298 | 29 | 5,907 at 185, 5,907 at 180, 5,908 at 175, 5,909 at 155 |
| shed190 | 5,906 at 190 | fewer loops | 80 | 120 | 6 | 441 | 22 | 5,907 at 195, 5,908 at 205, 5,908 at 205, 5,910 at 215, 5,910 at 220, 5,911 at 225 |
| gain190b (stopped) | 5,906 at 190 | more loops | 60 | 180 | 4 | 255 | 36 | 5,907 at 185, 5,908 at 180, 5,908 at 170 |
| shed30_r80 (stopped) | 5,907 at 30 | fewer loops | 80 | 120 | 1 | 16 | 5 | - |
| gain60_r80 (stopped) | 5,907 at 60 | more loops | 80 | 120 | 1 | 7 | 3 | - |
| shed60_r80 (stopped) | 5,907 at 60 | fewer loops | 80 | 120 | 1 | 10 | 4 | - |
| shed30 | 5,907 at 30 | fewer loops | 60 | 180 | 6 | 499 | 3 | 5,908 at 40, 5,909 at 45, 5,910 at 50, 5,911 at 55, 5,911 at 60, 5,913 at 65 |
| gain60 (stopped) | 5,907 at 60 | more loops | 60 | 180 | 4 | 262 | 57 | 5,908 at 55, 5,908 at 50, 5,910 at 45, 5,909 at 40 |
| shed60 | 5,907 at 60 | fewer loops | 60 | 180 | 4 | 340 | 26 | 5,909 at 65, 5,910 at 70, 5,911 at 75, 5,912 at 80 |

The walks marked stopped with regions of 80 asked at M 30 to 60 and 190, where regions of 80 took 30 to 120 s each and often ran out of time; they were stopped and walked again from the same start with regions of 60 and 180 s. gain190b (in step 4) and gain60 (in step 4) were stopped by hand on 31 December, to free cores for issue 330 and for the next runs.

## Sideways at the same loops

Three short price walks with sideways steps (`price_walk.py START 1 0 SIZE 120 STEPS SEED OUT --sideways --card kmtotalizer`, as in issue 324) from the first stored string at M 130 asked 38 regions of 40, 100 and 120 1-cycles for a string of 5,905 and, where none, for another string of 5,906 the walk had not met: none held either. At their own loops the low-M strings stand alone; they change only with a loop.

## The new strings

Each holds all 5,040 permutations and is in no other file of main's data. Shortest stored before: the shortest string at that M in main's data (outside `data/corpus`, any length up to 6,500 letters). Issue 326's table ([census of 30 December](https://github.com/richardms/superperm-search/issues/326#issuecomment-8234871281), strings of 5,905 to 5,912 letters, the project's files too) has the same length wherever it has one; at M 145, 155, 165, 175 and 180 it has none. 3 of the new strings read another M backwards; each is counted at both.

| M | Length | New | Shortest stored before |
|---:|---:|---:|---:|
| 40 | 5,908 | 1 | none |
| 40 | 5,909 | 1 | none |
| 45 | 5,909 | 1 | 5,909 |
| 45 | 5,910 | 1 | 5,909 |
| 50 | 5,908 | 1 | none |
| 50 | 5,910 | 1 | none |
| 55 | 5,908 | 1 | none |
| 55 | 5,911 | 1 | none |
| 60 | 5,911 | 1 | 5,907 |
| 65 | 5,909 | 1 | 5,910 |
| 65 | 5,913 | 1 | 5,910 |
| 70 | 5,910 | 1 | 5,909 |
| 75 | 5,911 | 1 | 5,907 |
| 80 | 5,912 | 1 | 5,907 |
| 125 | 5,906 | 2 | 5,907 |
| 130 | 5,906 | 1 | 5,906 |
| 145 | 5,906 | 1 | 5,919 |
| 155 | 5,906 | 4 | 5,914 |
| 155 | 5,909 | 1 | 5,914 |
| 165 | 5,907 | 7 | 5,944 |
| 165 | 5,908 | 3 | 5,944 |
| 170 | 5,908 | 12 | 5,906 |
| 175 | 5,908 | 2 | 5,913 |
| 175 | 5,909 | 1 | 5,913 |
| 180 | 5,907 | 1 | 5,913 |
| 180 | 5,908 | 2 | 5,913 |
| 185 | 5,907 | 2 | 5,912 |
| 185 | 5,910 | 2 | 5,912 |
| 190 | 5,909 | 1 | 5,906 |
| 195 | 5,907 | 1 | 5,912 |
| 195 | 5,910 | 1 | 5,912 |
| 200 | 5,912 | 1 | 5,912 |
| 205 | 5,908 | 2 | 5,911 |
| 205 | 5,910 | 1 | 5,911 |
| 205 | 5,914 | 1 | 5,911 |
| 210 | 5,912 | 1 | 5,910 |
| 215 | 5,910 | 1 | 5,910 |
| 215 | 5,913 | 1 | 5,910 |
| 220 | 5,910 | 1 | 5,910 |
| 225 | 5,911 | 1 | 5,910 |

## Files

- `new_strings.txt.xz`: the new strings, canonical (`region_novel.canon`), sorted.
- `sweeps.jsonl.xz`: one line a sweep: `sweep`, `group` (`first`: the first stored string at each M; `more`: the others; `ladder`: the new strings; `m165`: toward M 165), `stopped` (asked the first regions only), `start` (`class_at` [file, length, K], the K-th word of that many digits in the file, or `new` K, with `as` [map, rev]: the start is that word, reversed if rev, with symbol c renamed map[c - 1]), `start_L`, `start_X`, the settings (`target`, `size`, `seconds`, `seed`, `every`, `loops`, `fewest_loops`, `card`) and `regions` (cycle, status, seconds, nodes, budget, what decided it, joins, the string found).
- `walks.jsonl.xz`: one line a walk: `walk`, `group`, `start`, `start_counts`, the settings, `steps_asked`, `stopped` and `regions` (step, phase, slack, cycle, status, seconds, nodes, budget, what decided it, joins, the string taken).
- `sideways_tests.jsonl.xz`: the three sideways walks, as in `data/plateau_walk/walks.jsonl.xz`.
- `low_m_summary.json`: the counts.
