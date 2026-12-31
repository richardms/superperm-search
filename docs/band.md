# The band of M 420 to 600: strings between the record's kind and Pantone's

GitHub issue 257 (28 December 2026, Claude, own container only). Tools: `experiments/price_walk/price_walk.py --loops` and `experiments/price_walk/loop_wall.py` (both new here). Data: `data/band/`. Tests: `tests/test_price_walk_loops.py`, `tests/test_band_data.py`.

On the scale of issue 50 the main path of a string holds M = 720 - 5 X of the 1-cycles, X the loops (`docs/empty_middle.md`). No stored string of 5,905 to 5,912 letters had M from 420 to 600: below the band the highest was 415 (the record's kind), above it the lowest 605 (Pantone's kind and the middle of issues 242 to 251). Was the band empty because no short string lies there, or because no search went there? Walks paid to give up loops (from the record) or to take loops on (from the Pantone side) went in, and found strings at 29 values of M in it. Near its ends they are short: 5,907 letters at M 420 beside the record's strings, 5,909 at M 600 (M 610 read the other way) beside Pantone's. Toward the middle they grow: the shortest found with M 470 to 530 have 5,919 to 5,934 letters. The strings from the two sides overlap in M but keep their builds: none was found from both sides, and the symbol that hops most hops 353 to 416 times in those from the record's side, 498 to 532 times in those from the Pantone side.

| Letters | Classes stored | M 420 to 600 | Read backwards | Highest M below | Lowest M above |
|---:|---:|---:|---:|---:|---:|
| 5,905 | 98 | 0 | 0 | 410 |  |
| 5,906 | 958 | 0 | 0 | 415 | 635 |
| 5,907 | 3,528 | 0 | 0 | 410 | 620 |
| 5,908 | 1,869 | 0 | 0 | 405 | 605 |
| 5,909 | 550 | 0 | 0 | 310 | 630 |
| 5,910 | 771 | 0 | 0 | 315 | 685 |
| 5,911 | 107 | 0 | 0 | 285 |  |
| 5,912 | 71 | 0 | 0 | 265 | 720 |

A string that holds some permutation twice has a second reading: its main path is taken from the first occurrences (`region.route_of`), and read backwards other occurrences come first, so X and M can change. M in this table is that of the canonical reading (`region_novel.canon`), as in the earlier notes; "read backwards" counts the classes whose M is in the band the other way. Of the 7,952 stored classes 8 read differently, none near the band.

## Tools

- `price_walk.py --loops HI` or `--loops LO:HI`: a price walk (issue 140) whose strings keep X at most HI and at least LO: one cardinality constraint on the joins of two letters or more between the region's pieces, the settled string checked again. With D 1, MU 0 a descent at the true length that stays inside a window of M.
- `loop_wall.py sweep START TARGET ...`: for each region grown from every EVERY-th 1-cycle, is there a string of at most TARGET letters whose loops lie in a window that leaves the start's own out (`resolve` with `sideways` and a slack)? "none" proves there is none that differs from the start only inside the region, with joins of at most four letters.
- `loop_wall.py shed`: a walk that gives up one loop a step (with `--gain`, takes one on) at the least slack in letters: each step asks the regions, in an order drawn from the seed, at slack 0, then 1, then 2, and takes the first string found; with `--down` a pass at the true length that keeps the loops follows each step.

Prices: a join of k letters costs D k + MU max(0, k - 2), so a string spelled tightly costs 5,765 D + D X + (D + MU) Y (Y: the letters of joins beyond two). In the strict walks with MU = 1 - D, giving up k loops allows at most (D - 1) k - 1 added letters in total: (D - 1) k would only tie the old price. In particular, giving up exactly one loop allows one extra letter at D 3 and two at D 4.

## Runs

All with `--card kmtotalizer`; regions grown with `lagrange_sweep.region_of`. Lengths and M in this table are as the walk read its strings.

| Run | What | Start | Regions | Found | "none" | Out of time | Ended at |
|---|---|---|---:|---:|---:|---:|---|
| `entry_letters_free` | walk, D 1, MU -1 (only loops cost), regions of 80 | published string 0 (5,905) | 1 | 1 | 0 | 0 | 6,087, M 440 (stopped after its first step: with letters free it went to 6,087 letters) |
| `record_d3_k80` | walk, D 3, MU -2 (one loop given up allows at most 1 added letter), regions of 80 | published string 0 (5,905) | 2 | 0 | 0 | 2 | the start (stopped: regions of 80 ran out of time) |
| `record_d4_k80` | walk, D 4, MU -3 (one loop given up allows at most 2 added letters), regions of 80 | published string 0 (5,905) | 1 | 0 | 0 | 1 | the start (stopped: regions of 80 ran out of time) |
| `record_d3` | walk, D 3, MU -2 (one loop given up allows at most 1 added letter), regions of 40 | published string 0 (5,905) | 400 | 14 | 349 | 37 | 5,934, M 530 |
| `record_d4` | walk, D 4, MU -3 (one loop given up allows at most 2 added letters), regions of 40 | published string 0 (5,905) | 30 | 4 | 16 | 10 | 5,918, M 445 (stopped after 30 regions; it took the same steps as record_d3 at first) |
| `pantone_d1m2` | walk, D 1, MU 2 (a letter of heavy joins buys up to 2 loops), regions of 80 | `data/oscillation/new_strings.txt.xz` line 4 | 400 | 1 | 396 | 3 | 5,917, M 535 |
| `pantone_d1m3` | walk, D 1, MU 3 (a letter of heavy joins buys up to 3 loops), regions of 80 | string 0 that `pantone_d1m2` took | 102 | 12 | 86 | 4 | 5,960, M 215 (stopped after 100 regions, below the band) |
| `down_430` | walk, D 1, MU 0 (the true length), regions of 80, X 24 to 60 (M 420 to 600) | string 2 that `record_d3` took | 400 | 1 | 398 | 1 | 5,910, M 420 |
| `down_535` | walk, D 1, MU 0 (the true length), regions of 80, X 24 to 60 (M 420 to 600) | string 0 that `pantone_d1m2` took | 400 | 2 | 395 | 3 | 5,915, M 590 |
| `down_mid_455` | walk, D 1, MU 0 (the true length), regions of 80, X 50 to 56 (M 440 to 470) | string 5 that `record_d3` took | 400 | 5 | 392 | 3 | 5,913, M 440 |
| `down_mid_535` | walk, D 1, MU 0 (the true length), regions of 80, X 34 to 40 (M 520 to 550) | string 0 that `pantone_d1m2` took | 400 | 1 | 393 | 6 | 5,916, M 550 |
| `wall_415_5908` | sweep, at most 5,908 letters with X at most 60 (M 420 or more) | string 1 that `record_d3` took | 72 | 12 | 57 | 3 | 5,907 at M 420, 5,908 at M 420 |
| `wall_415_5909` | sweep, at most 5,909 letters with X at most 60 (M 420 or more) | string 1 that `record_d3` took | 3 | 0 | 3 | 0 | nothing (stopped after 3 regions: the sweep at 5,908 had found strings already) |
| `shed_record` | shedding walk (a loop fewer a step, slack up to 2) | published string 0 (5,905) | 1,077 | 7 | 1,049 | 21 | 5,912, M 435 after 7 steps (stopped at 20:19 UTC in step 8, at slack 0) |
| `gain_m635` | shedding walk (a loop more a step, slack up to 2) | `data/sideways/new_strings.txt.xz` line 27 | 608 | 5 | 577 | 26 | 5,908, M 610 after 5 steps (stopped at 20:19 UTC in step 6, at slack 0) |
| `gain_5908` | shedding walk (a loop more a step, slack up to 2) | `data/oscillation/new_strings.txt.xz` line 4 | 345 | 2 | 332 | 11 | 5,910, M 595 after 2 steps (stopped at 20:19 UTC in step 3, at slack 0) |

## The shortest string found at each M of the band, by side

A run is on the record's side when it began at a published string of 5,905 or at a string such a run took, on the Pantone side when it began at a stored string of Pantone's kind (the 5,908 of M 605 of issue 249, the 5,906 of M 635 of issue 247) or at a string such a run took. A class stands at the M of each of its two readings. Each cell: letters (the M of the other reading, where it differs), the number of symbols that never hop (`docs/never_hop.md`), the three largest hop counts, sorted, and the run.

| M | From the record's side | From the Pantone side |
|---:|---|---|
| 420 | 5,907: 1 never; 66, 90, 415; `wall_415_5908` |  |
| 425 | 5,908: 1 never; 66, 90, 412; `shed_record` | 5,931 (M 445 the other way): 1 never; 16, 113, 521; `pantone_d1m3` |
| 430 | 5,910: 1 never; 66, 92, 411; `shed_record` | 5,931 (M 450 the other way): 2 never; 16, 113, 527; `pantone_d1m3` |
| 435 | 5,912: 1 never; 65, 92, 411; `shed_record` |  |
| 440 | 5,913: 1 never; 63, 90, 413; `down_mid_455` |  |
| 445 | 5,915: 1 never; 64, 90, 412; `down_mid_455` | 5,929 (M 465 the other way): 2 never; 16, 113, 524; `pantone_d1m3` |
| 450 | 5,916: 1 never; 63, 90, 412; `down_mid_455` | 5,929 (M 470 the other way): 2 never; 16, 115, 521; `pantone_d1m3` |
| 455 | 5,918: 1 never; 61, 90, 415; `record_d3` |  |
| 460 | 5,918: 1 never; 61, 90, 415; `record_d3` |  |
| 465 |  | 5,929 (M 445 the other way): 2 never; 16, 113, 524; `pantone_d1m3` |
| 470 |  | 5,929 (M 450 the other way): 2 never; 16, 115, 521; `pantone_d1m3` |
| 475 | 5,923: 1 never; 61, 86, 415; `record_d3` |  |
| 480 | 5,923: 1 never; 61, 86, 415; `record_d3` |  |
| 485 | 5,923: 1 never; 61, 86, 415; `record_d3` | 5,924 (M 505 the other way): 2 never; 14, 117, 514; `pantone_d1m3` |
| 505 | 5,928: 1 never; 61, 89, 412; `record_d3` | 5,924 (M 485 the other way): 2 never; 14, 117, 514; `pantone_d1m3` |
| 510 | 5,928: 1 never; 61, 88, 412; `record_d3` |  |
| 520 |  | 5,919 (M 540 the other way): 2 never; 14, 117, 510; `pantone_d1m3` |
| 525 | 5,933: 1 never; 61, 88, 410; `record_d3` |  |
| 530 | 5,934: 1 never; 62, 84, 409; `record_d3` |  |
| 535 |  | 5,917 (M 555 the other way): 2 never; 10, 117, 510; `pantone_d1m2` |
| 540 |  | 5,919 (M 520 the other way): 2 never; 14, 117, 510; `pantone_d1m3` |
| 550 |  | 5,916 (M 570 the other way): 2 never; 7, 115, 511; `down_mid_535` |
| 555 |  | 5,917 (M 535 the other way): 2 never; 10, 117, 510; `pantone_d1m2` |
| 560 |  | 5,916 (M 580 the other way): 2 never; 7, 115, 509; `down_535` |
| 570 |  | 5,916 (M 550 the other way): 2 never; 7, 115, 511; `down_mid_535` |
| 580 |  | 5,916 (M 560 the other way): 2 never; 7, 115, 509; `down_535` |
| 590 |  | 5,915: 4 never; 8, 117, 504; `down_535` |
| 595 |  | 5,910 (M 605 the other way): 4 never; 8, 116, 501; `gain_5908` |
| 600 |  | 5,909 (M 610 the other way): 4 never; 5, 116, 503; `gain_5908` |

## What it shows

- **From the record's side the band starts a few letters up.** The shedding walk from published string 0 (M 400) took 7 steps: 5,905 at M 405, 5,905 at M 410, 5,906 at M 415, 5,907 at M 420, 5,908 at M 425, 5,910 at M 430, 5,912 at M 435. Each step that needed a letter more had asked every region at fewer letters first: step 3: 72 of 72 regions "none"; step 4: 72 of 72 regions "none"; step 5: 72 of 72 regions "none"; step 6: 142 of 144 regions "none", 2 out of time; step 7: 125 of 144 regions "none", 19 out of time.
- **M 420 lies at 5,907 letters next to the record's strings.** Around the 5,907 of M 415 that `record_d3` took, 12 of 72 regions hold a string of at most 5,908 letters with M 420 or more (5 of 5,907 and 7 of 5,908), 57 "none", 3 out of time.
- **The record's side goes on into the band.** From 5,907 at M 420 to 5,934 at M 530: 22 loops given up for 27 letters (1.2 a loop). The shortest strings of it at each M keep 1 symbol that never hops, as every published string of 5,905 does; over all 37 classes found from this side, the symbol that hops most hops 353 to 416 times.
- **The Pantone side comes down into the band.** From 5,909 at M 600 to 5,931 at M 425: 35 loops taken on for 22 letters (0.6 a loop). Its shortest strings at each M have 1, 2 or 4 symbols that never hop; over all 23 classes found from this side, the symbol that hops most hops 498 to 532 times.
- **The sides overlap in M.** Where both have a string at the same M: M 425: 5,908 from the record's side, 5,931 from the Pantone side; M 430: 5,910 from the record's side, 5,931 from the Pantone side; M 445: 5,915 from the record's side, 5,929 from the Pantone side; M 450: 5,916 from the record's side, 5,929 from the Pantone side; M 485: 5,923 from the record's side, 5,924 from the Pantone side; M 505: 5,928 from the record's side, 5,924 from the Pantone side. The hop counts of the two sides do not overlap (above), so the walks did not turn one build into the other.
- **Readings.** 18 of the 57 new strings read with another M backwards: 17 of the 22 from the Pantone side and 1 of the 35 from the record's, by 10, 15, 20, 30, 35 and 40. On the Pantone side the M of a string is good only to that much: the 5,931 at M 425 has M 445 the other way, the 5,909 at M 600 has 610.
- **Walks that take a loop on a step, from the Pantone side** (`--gain`, the slack of each step in brackets when it was more than nothing): from the 5,906 of M 635 (`gain_m635`, 608 regions): 5,907 at M 630 (slack 1), 5,907 at M 625, 5,907 at M 620, 5,908 at M 615 (slack 1), 5,908 at M 610; at its own length 68 of 72 regions "none" for the first step, 4 out of time; from the 5,908 of M 605 (`gain_5908`, 345 regions): 5,909 at M 600 (slack 1), 5,910 at M 595 (slack 1); at its own length 69 of 72 regions "none" for the first step, 3 out of time.
- **At six symbols, where every shortest string is known, all of them lie low on the scale.** The published list of the strings of 872 letters (`data/known/n6_minimal_872_all45116.txt.xz`, 22,560 classes up to renaming and direction) on the same scale, M6 = 120 - 4 X: 21,144 at M6 20, 470 at M6 28, 19 at M6 32, 9 at M6 36, 807 at M6 40, 16 at M6 44, 21 at M6 48, 2 at M6 52, 72 at M6 60. None has more than 60 of the 120 1-cycles on its main path, and none reads otherwise backwards.

New strings: 57 classes (1 of 5,906, 6 of 5,907, 9 of 5,908, 1 of 5,909, 3 of 5,910, 3 of 5,912, 1 of 5,913, 1 of 5,914, 2 of 5,915, 3 of 5,916, 4 of 5,917, 3 of 5,918, 1 of 5,919, 3 of 5,923, 1 of 5,924, 2 of 5,928, 2 of 5,929, 2 of 5,931, 1 of 5,933, 1 of 5,934, 1 of 5,941, 1 of 5,946, 1 of 5,951, 1 of 5,959, 2 of 5,960 and 1 of 6,087), in `data/band/new_strings.txt.xz`; the strings found that other data files hold are given there by reference.
