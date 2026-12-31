# A string at every M

GitHub issue [330](https://github.com/richardms/superperm-search/issues/330) (31 December 2026, Claude, own container only). Tool: `experiments/price_walk/loop_wall.py` (issue 257: `sweep`, and `shed` with `--gain` and `--down`), unchanged. Data: `data/every_m/`. Tests: `tests/test_every_m_data.py`.

M is read by pure loops, as in [docs/low_m_loops.md](low_m_loops.md): in the order of first visits of the permutations, a 2-cycle that takes all six of its two-letter steps is a pure loop, and M = 720 - 5 x pure loops. A string whose reversal reads another M counts at both (2 of the new strings do; they are given as LOW/HIGH).

Before this note, every superpermutation of 5,905 to 6,500 letters in the repository's data (`data/corpus` and the notes of issues 327 and 328 included; nothing longer is stored) read one of 132 values of M from 5 to 720. No string at all was stored at M 35, 455, 475, 485, 520, 530, 540, 550, 560, 575, 585 and 600: 12 values, M 35 and 11 from M 455 to 600. At some other M only long strings were stored: 5,912 letters at M 200, 5,946 letters at M 480, 5,941 letters at M 500, 6,087 letters at M 510, 5,931 letters at M 515 and 5,934 letters at M 555.

In short: **153 new strings**, and now a string is stored at every M from 5 to 720. The first strings at the 12 empty values of M have 5,908 letters at M 35, 5,912 letters at M 455, 5,918 letters at M 475, 5,922 letters at M 485, 5,927 letters at M 520, 5,928 letters at M 530, 5,926 letters at M 540, 5,926 letters at M 550, 5,924 letters at M 560, 5,917 letters at M 575, 5,916 letters at M 585 and 5,915 letters at M 600. Strings shorter than any stored before at 10 more values of M: 5,912 to 5,908 at M 200, 5,946 to 5,923 at M 480, 5,923 to 5,922 at M 490, 5,941 to 5,923 at M 500, 5,923 to 5,922 at M 505, 6,087 to 5,925 at M 510, 5,931 to 5,928 at M 515, 5,928 to 5,927 at M 525, 5,928 to 5,927 at M 535 and 5,934 to 5,924 at M 555.

## How

`loop_wall.py sweep START TARGET 40 120 OUT --loops X-1 --every 60 --seed 1 --card kmtotalizer` (a loop fewer, toward the M above) or `--loops X+1:` (a loop more, toward the M below), X the start's loops as the walk counts them: 12 regions of 40 1-cycles, grown with `lagrange_sweep.region_of` (seed 1) from every 60th 1-cycle, each re-solved for a string of at most TARGET letters with loops in the window, the rest of the string kept; TARGET is the start's length plus two. The start is the shortest stored string at the M beside the one aimed at (on both sides where there is one), or a new string found here. The walk's count of loops can exceed the pure loops (at the starts of these sweeps by 0 to 8, and by 17 at M 515 and 32 at M 480), so a string found with one loop fewer by the walk's count can land several M away; every string found is read by pure loops. Two sweeps down ask for a string one letter shorter with the same loops (`--loops X:X`, TARGET the start's length minus one).

Regions of 40, because regions of 60 and 80 asked for a string two letters longer ran out of time at M 165 (docs/low_m_loops.md). Here the regions of 40 that answered took 0 to 105 s.

## Where no string was stored

| M | Shortest new string | New strings there | Found by |
|---:|---:|---:|---|
| 35 | 5,908 | 4 | `m35_from30_shed`, `m35_from40_gain` |
| 455 | 5,912 | 3 | `m455_from450_shed` |
| 475 | 5,918 | 1 | `m475_from470_shed` |
| 485 | 5,922 | 12 | `m480_from485_gain` |
| 520 | 5,927 | 11 | `m515_from520_gain` |
| 530 | 5,928 | 6 | `m530_from535_gain` |
| 540 | 5,926 | 2 | `m540_from545_gain` |
| 550 | 5,926 | 7 | `m550_from545_shed` |
| 560 | 5,924 | 3 | `m550_from545_shed` |
| 575 | 5,917 | 3 | `m575_from570_shed` |
| 585 | 5,916 | 10 | `m585_from580_shed` |
| 600 | 5,915 | 7 | `m600_from595_shed` |

## Shorter than any stored before

| M | Shortest before | Shortest now | Found by |
|---:|---:|---:|---|
| 200 | 5,912 | 5,908 | `m200_from205_gain` |
| 480 | 5,946 | 5,923 | `m480_from485_gain` |
| 490 | 5,923 | 5,922 | `m485_from490_gain` |
| 500 | 5,941 | 5,923 | `m500_from505_gain` |
| 505 | 5,923 | 5,922 | `m500_from505_gain` |
| 510 | 6,087 | 5,925 | `m510_from505_shed` |
| 515 | 5,931 | 5,928 | `m515_from520_gain` |
| 525 | 5,928 | 5,927 | `m520_from525_gain` |
| 535 | 5,928 | 5,927 | `m530_from535_gain` |
| 555 | 5,934 | 5,924 | `m550_from545_shed` |

## The sweeps

| Sweep | From (length at M) | Asks for | Found | None | Out of time | Strings found (length at M) |
|---|---|---|---:|---:|---:|---|
| m200_down_new200 | 5,908 at 200 (new) | at most 5,907 letters, as many loops | 0 | 12 | 0 | - |
| m200_from195_shed | 5,907 at 195 (low_m_loops) | at most 5,909 letters, a loop fewer | 0 | 12 | 0 | - |
| m200_from205_gain | 5,908 at 205 (low_m_loops) | at most 5,910 letters, a loop more | 4 | 5 | 3 | 5,908 at M 200: 1; 5,909 at M 205: 2 |
| m35_from30_shed | 5,907 at 30 (mirror_finish) | at most 5,909 letters, a loop fewer | 12 | 0 | 0 | 5,908 at M 35: 1; 5,909 at M 35: 1; 5,908 at M 40: 2; 5,909 at M 40: 8 |
| m35_from40_gain | 5,908 at 40 (low_m_loops) | at most 5,910 letters, a loop more | 5 | 6 | 1 | 5,908 at M 30: 1; 5,909 at M 30: 1; 5,908 at M 35: 1; 5,910 at M 35: 1; 5,910 at M 40: 1 |
| m455_down_new455 | 5,912 at 455 (new) | at most 5,911 letters, as many loops | 0 | 12 | 0 | - |
| m455_from450_shed | 5,910 at 450 (band_walk) | at most 5,912 letters, a loop fewer | 1 | 10 | 1 | 5,912 at M 455: 1 |
| m455_from460_gain | 5,917 at 460 (band) | at most 5,919 letters, a loop more | 4 | 6 | 2 | 5,917 at M 455: 2; 5,918 at M 460: 1; 5,919 at M 460: 1 |
| m475_from470_shed | 5,916 at 470 (band) | at most 5,918 letters, a loop fewer | 3 | 9 | 0 | 5,917 at M 470: 1; 5,918 at M 475: 1 |
| m475_from480_gain | 5,946 at 480 (band) | at most 5,948 letters, a loop more | 2 | 6 | 4 | 5,948 at M 480: 1; 5,948 at M 485: 1 |
| m480_from475_shed | 5,918 at 475 (new) | at most 5,920 letters, a loop fewer | 0 | 12 | 0 | - |
| m480_from485_gain | 5,923 at 485 (new) | at most 5,925 letters, a loop more | 6 | 6 | 0 | 5,923 at M 480: 1; 5,922 at M 485: 1; 5,923 at M 485: 1; 5,925 at M 485: 2; 5,924 at M 490: 1 |
| m485_from480_shed | 5,946 at 480 (band) | at most 5,948 letters, a loop fewer | 10 | 2 | 0 | 5,948 at M 480: 1; 5,945 at M 485: 1; 5,946 at M 485: 2; 5,947 at M 485: 1; 5,948 at M 485: 1; 5,946 at M 490: 2; 5,947 at M 490: 1; 5,946 at M 495: 1 |
| m485_from490_gain | 5,923 at 490 (band) | at most 5,925 letters, a loop more | 7 | 5 | 0 | 5,923 at M 485: 2; 5,922 at M 490: 1; 5,923 at M 490: 1; 5,924 at M 490: 1; 5,925 at M 490: 1 |
| m500_from495_shed | 5,923 at 495 (band) | at most 5,925 letters, a loop fewer | 1 | 11 | 0 | 5,925 at M 500: 1 |
| m500_from505_gain | 5,923 at 505 (band) | at most 5,925 letters, a loop more | 7 | 5 | 0 | 5,923 at M 500: 3; 5,922 at M 505: 1; 5,923 at M 505: 1; 5,925 at M 505: 1 |
| m510_from505_shed | 5,923 at 505 (band) | at most 5,925 letters, a loop fewer | 1 | 11 | 0 | 5,925 at M 510: 1 |
| m510_from515_gain | 5,931 at 515 (band) | at most 5,933 letters, a loop more | 5 | 7 | 0 | 5,933 at M 510: 1; 5,933 at M 515/520: 1; 5,933 at M 520: 1 |
| m515_from510_shed | 5,925 at 510 (new) | at most 5,927 letters, a loop fewer | 0 | 9 | 3 | - |
| m515_from520_gain | 5,928 at 520 (new) | at most 5,930 letters, a loop more | 6 | 6 | 0 | 5,928 at M 515: 1; 5,927 at M 520: 1; 5,928 at M 520: 1; 5,930 at M 520: 1; 5,929 at M 525: 1 |
| m520_from515_shed | 5,931 at 515 (band) | at most 5,933 letters, a loop fewer | 7 | 5 | 0 | 5,931 at M 520: 2; 5,933 at M 520: 1; 5,931 at M 525: 2; 5,931 at M 530: 1; 5,931 at M 535: 1 |
| m520_from525_gain | 5,928 at 525 (band) | at most 5,930 letters, a loop more | 7 | 5 | 0 | 5,928 at M 520: 3; 5,927 at M 525: 1; 5,928 at M 525: 1; 5,930 at M 525: 1 |
| m530_from525_shed | 5,928 at 525 (band) | at most 5,930 letters, a loop fewer | 1 | 11 | 0 | 5,930 at M 530: 1 |
| m530_from535_gain | 5,928 at 535 (band) | at most 5,930 letters, a loop more | 8 | 4 | 0 | 5,928 at M 530: 3; 5,929 at M 530: 1; 5,927 at M 535: 1; 5,928 at M 535: 1; 5,930 at M 535: 2 |
| m540_from535_shed | 5,928 at 535 (band) | at most 5,930 letters, a loop fewer | 1 | 11 | 0 | 5,930 at M 540: 1 |
| m540_from545_gain | 5,924 at 545 (band) | at most 5,926 letters, a loop more | 4 | 8 | 0 | 5,926 at M 540: 1; 5,925 at M 545: 1; 5,926 at M 545: 2 |
| m550_from545_shed | 5,924 at 545 (band) | at most 5,926 letters, a loop fewer | 8 | 4 | 0 | 5,926 at M 550: 1; 5,924 at M 555: 2; 5,925 at M 555: 1; 5,926 at M 555: 1; 5,924 at M 560: 1; 5,926 at M 560: 2 |
| m550_from555_gain | 5,934 at 555 (band) | at most 5,936 letters, a loop more | 9 | 3 | 0 | 5,933 at M 545: 1; 5,934 at M 545: 1; 5,934 at M 550: 1; 5,935 at M 550: 2; 5,936 at M 550/555: 1; 5,936 at M 550: 2 |
| m560_from555_shed | 5,934 at 555 (band) | at most 5,936 letters, a loop fewer | 0 | 11 | 1 | - |
| m560_from565_gain | 5,919 at 565 (band) | at most 5,921 letters, a loop more | 3 | 7 | 2 | 5,920 at M 565: 1; 5,921 at M 570: 1 |
| m575_from570_shed | 5,917 at 570 (band) | at most 5,919 letters, a loop fewer | 8 | 4 | 0 | 5,917 at M 575: 3; 5,917 at M 580: 3; 5,919 at M 585: 1; 5,917 at M 590: 1 |
| m575_from580_gain | 5,916 at 580 (band) | at most 5,918 letters, a loop more | 5 | 7 | 0 | 5,917 at M 580: 1; 5,918 at M 580: 2; 5,918 at M 585: 1 |
| m585_from580_shed | 5,916 at 580 (band) | at most 5,918 letters, a loop fewer | 9 | 3 | 0 | 5,916 at M 580: 1; 5,916 at M 585: 6; 5,918 at M 585: 1 |
| m585_from590_gain | 5,916 at 590 (band) | at most 5,918 letters, a loop more | 5 | 7 | 0 | 5,917 at M 585: 1; 5,917 at M 590: 1; 5,918 at M 590: 2 |
| m600_from595_shed | 5,915 at 595 (band) | at most 5,917 letters, a loop fewer | 10 | 2 | 0 | 5,915 at M 600: 5; 5,917 at M 600: 2; 5,915 at M 605: 1; 5,917 at M 605: 2 |
| m600_from605_gain | 5,908 at 605 (oscillation) | at most 5,910 letters, a loop more | 4 | 8 | 0 | 5,910 at M 605: 2; 5,910 at M 610: 1 |

36 sweeps, 432 regions: 163 found a string, 252 hold none and 17 ran out of time. "From" names the folder of `data/` that holds the start, or `new` for a string of this note. "Strings found" counts different strings (two regions can find the same one); every one of them is new.

## The walks

`loop_wall.py shed START 40 120 OUT --slack 2 --steps 8 --every 60 --seed S --down [--gain] --card kmtotalizer`: each step asks the 12 regions (from every 60th 1-cycle, in an order drawn from the seed) for a string with at least one loop fewer (with `--gain`, one more) by the walk's count and at most 0, then 1, then 2 letters more, takes the first found, and then asks the same regions for a shorter string with no more loops (with `--gain`, no fewer). A walk ends when a step finds nothing. Both walks head for the M where only strings of 5,910 were stored (M 210 to 230): `gap_from_200` from the new string of 5,908 at M 200, shedding loops; `gap_from_280` from a stored string of 5,907 at M 280, gaining loops.

| Walk | From (length at M) | Steps | Regions | Strings taken (length at M) | Ended |
|---|---|---:|---:|---|---|
| gap_from_200 | 5,908 at 200 (new) | 3 | 86 | 5,908 at 205, 5,910 at 215 | step 3 found nothing |
| gap_from_280 | 5,907 at 280 (gap_walk) | 4 | 129 | 5,908 at 270, 5,908 at 265, 5,910 at 265, 5,912 at 265 | stopped by hand in step 4 |

## The shortest string at every M

Before: the data outside `data/every_m` (corpus too); after: with the new strings. Only the M where the two differ are listed; at every other M the shortest stored string is the same.

| M | Before | After |
|---:|---:|---:|
| 35 | none | 5,908 |
| 200 | 5,912 | 5,908 |
| 455 | none | 5,912 |
| 475 | none | 5,918 |
| 480 | 5,946 | 5,923 |
| 485 | none | 5,922 |
| 490 | 5,923 | 5,922 |
| 500 | 5,941 | 5,923 |
| 505 | 5,923 | 5,922 |
| 510 | 6,087 | 5,925 |
| 515 | 5,931 | 5,928 |
| 520 | none | 5,927 |
| 525 | 5,928 | 5,927 |
| 530 | none | 5,928 |
| 535 | 5,928 | 5,927 |
| 540 | none | 5,926 |
| 550 | none | 5,926 |
| 555 | 5,934 | 5,924 |
| 560 | none | 5,924 |
| 575 | none | 5,917 |
| 585 | none | 5,916 |
| 600 | none | 5,915 |

## Files

- `new_strings.txt.xz`: the new strings, canonical forms (`region_novel.canon`), sorted, one a line; in no file of `data/` before (corpus too).
- `sweeps.jsonl.xz`: one line a sweep: `sweep`, `toward` (the M aimed at), `start` (`class_at` [file, length, K], the K-th word of that many digits in the file, renamed by `as` [map, reversed]; or `new` and the number in `new_strings.txt.xz`), `start_L` and `start_X` (length and loops by the walk's count), the settings (`target`, `size`, `seconds`, `seed`, `every`, `loops`, `fewest_loops`, `card`), and `regions`: [first 1-cycle, answer, seconds, nodes, budget, solver, joins, the string found or null].
- `walks.jsonl.xz`: one line a walk: `walk`, `start`, `start_counts`, the settings, `steps_asked`, `stopped`, and `regions`: [step, phase (`shed` or `down`), slack, first 1-cycle, answer, seconds, nodes, budget, solver, joins, the string taken or null].
- `every_m_summary.json`: the counts, the new strings by length and M, and the shortest stored string at every M before and after.

## Checks

`tests/test_every_m_data.py` reads every file of `data/` outside this folder again and finds the shortest superpermutation at every M before and after, and the twelve empty values; checks that the new strings are superpermutations stored nowhere else; that every sweep asked the regions it says, for what it says, and that every string found keeps the rest of its start letter for letter; replays both walks from their seeds; checks the summary; and asks two of the quickest "none" regions again with 300 s.
