# 5,905 with 41 to 52 rows: every main path of the record's make

Issues [#147](https://github.com/richardms/superperm-search/issues/147) (41 to 50 rows) and [#149](https://github.com/richardms/superperm-search/issues/149) (51 and 52 rows), 26 December 2026, Claude, own container only. Lister `experiments/mid_lengths/list_part.py` (one part of `experiments/every_path/allpaths.py`), exact search `experiments/mid_lengths/fast_settle.py`, SAT pass `experiments/mid_lengths/sat_pass.py`, data in `data/mid_lengths/`, tests in `tests/test_mid_lengths_data.py`. No string came out.

## In short

- **No new string of 5,905 from a main path of the record's make with 41 to 52 rows; all but 9 of these 74,926,529 main paths are proved dead.** 31,991,465 different main paths of value 15 or more with 41 to 50 rows pass the first test (rows of 6, 4 and 3, joins 321 and [4321], one of each mirror pair). Our exact search proves 31,172,751 of them dead within 1,000 steps and 745,585 more within 100,000 steps; the SAT finisher proves 73,103 dead within 30 seconds each and 17 more within 5 minutes; 9 stay open.
- **At 51 and 52 rows every main path is dead.** 42,935,064 pass the first test; 42,854,128 die within 1,000 steps, 79,794 more within 100,000 steps and the last 1,142 within 30 seconds of the SAT finisher each.
- With [#109](every_path.md) (to 40 rows), the record's make is now listed completely for value 15 up to 52 rows, and up to 52 rows no main path of value 15 of this make has a finish except perhaps among the undecided ones of 27 to 40 rows (the wall: [#151](wall.md) left 658 of them undecided) and the 9 open here. Of the 91 known main paths of 5,905 (62 to 74 rows), 90 use rows of 5 or three-letter joins other than 321; only one (70 rows) is of the record's make.
- The edge of the wall still shows at 41 rows: 12.9% of the main paths of 41 rows needed the SAT finisher, 1.6% of those of 44 rows, 0.01% of those of 50 rows and 0.002% of those of 52 rows.
- A faster set-up of our exact search (`fast_settle`) made the run cheap: the search of `settle`, with its options built by numpy in one fixed order, about six times faster on these lengths. All the deciding took about 16 core-hours for 41 to 50 rows and 19 for 51 and 52 rows.

## 1 What is listed

[#109](every_path.md) listed every main path of the record's make (rows of 6, 4 and 3 consecutive 1-cycles, joins 321 and [4321]) of value 15 or more up to 40 rows; below about 40 rows our finishers cannot decide many main paths (the wall, #79). [#140](gap_lengths.md) sampled 41 to 58 rows: 3,264 main paths of value 15, all dead, each decided within a second or two. So from 41 rows on the complete list can be decided, and it was taken to 50 rows (#147) and then to 52 (#149).

```
python experiments/mid_lengths/list_part.py 48 15 41 P 64 m48_pP.jsonl 8     # P = 0 .. 63
python experiments/mid_lengths/list_part.py 50 15 49 P 128 m50_pP.jsonl 8    # P = 0 .. 127; parts 27 and 120 with ROOM 20000000
python experiments/mid_lengths/list_part.py 52 15 51 P 1024 m52_pP.jsonl 10 20000000    # P = 0 .. 1023 (#149)
```

`list_part.py` runs one part of `allpaths.grow` and keeps the main paths that pass the first test, have at least MINROWS rows and are not larger than their mirror image (so one of each mirror pair, a palindrome once). The first listing keeps 41 to 48 rows, the second 49 and 50, the third 51 and 52; each counts every row number from 27 on, so each later listing counts the earlier ones' range again.

| listing | parts | steps | core-seconds | listed | pass the first test | kept |
|---|---:|---:|---:|---:|---:|---:|
| to 48 rows, keep 41 to 48 | 64 | 9,227,528,538 | 2,069 | 214,627,199 | 24,857,385 | 12,324,489 |
| to 50 rows, keep 49 and 50 | 128 | 35,712,777,074 | 6,212 | 806,575,055 | 64,190,612 | 19,666,976 |
| to 52 rows, keep 51 and 52 | 1,024 | 132,945,352,701 | 20,372 | 2,877,954,088 | 150,059,701 | 42,935,064 |

"Listed" and "pass" count each main path in both reading directions (a palindrome once), as in #109. Up to 48 rows the second listing's counts equal the first's, row by row and value by value, up to 50 rows the third's equal the second's, and up to 40 rows all three equal #109's (209,448 passers). Parts 27 and 120 of the second listing had more than 6,000,000 kept main paths, the room `list_part.py` gives by default, and were listed again with room for 20,000,000; the third listing was cut into 1,024 parts at 10 rows and given that room in every part. It ran on one processor from 09:42 to 15:28 UTC.

## 2 How each main path was decided

Every kept main path went through these passes, band by band (41 to 44 rows, then 45, 46, 47, 48, 49 and 50), and for 51 and 52 rows part by part over the 1,024 parts of the listing (15:29 to 21:08 UTC), each pass with four processes:

1. `fast_settle` with 1,000 steps;
2. `fast_settle` with 100,000 steps on what was open;
3. the SAT finisher of [#82](sat_finish.md) (`satfin.finish`, any finish) with 30 seconds on what was still open;
4. the SAT finisher with 5 minutes on what was still open (26 main paths of 41 to 50 rows; at 51 and 52 rows nothing was left for it).

`fast_settle` is the exact search of `settle` (`superperm/forest.py`, `_search`): every whole 2-cycle with at most one 1-cycle on the main path and none of the main path's own 2-letter steps, hung from that 1-cycle, or from any of its six if it has none. `settle` builds these options in Python and shuffles them; `fast_settle` builds the same options with numpy and keeps one fixed order (a random order of the 1-cycles drawn once, seed 0). "dead" is a proof as before (the search ran to its end), "works" is checked by `build_string`. On 3,000 kept main paths of 47 and 48 rows, both with 1,000 steps, the two agreed on all 2,913 that both decided (all dead); 10 were decided by `settle` only and 7 by `fast_settle` only, and 70 were left open by both. `fast_settle` finds a finish of each of the 91 known main paths of 5,905 within 3,202 steps.

## 3 Results

| rows | kept | palindromes | dead within 1,000 steps | within 100,000 | SAT, 30 s | SAT, 5 min | open | needed SAT |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 41 | 109,189 | 48 | 67,073 | 27,987 | 14,120 | 4 | 5 | 12.9% |
| 42 | 187,324 | 50 | 133,069 | 41,280 | 12,966 | 7 | 2 | 6.9% |
| 43 | 372,572 | 95 | 293,312 | 66,107 | 13,151 | 1 | 1 | 3.5% |
| 44 | 614,914 | 76 | 525,879 | 78,982 | 10,052 | 1 | 0 | 1.6% |
| 45 | 1,151,742 | 132 | 1,043,458 | 100,164 | 8,119 | 1 | 0 | 0.7% |
| 46 | 1,817,485 | 169 | 1,713,063 | 98,910 | 5,512 | 0 | 0 | 0.3% |
| 47 | 3,216,337 | 224 | 3,108,839 | 103,682 | 3,814 | 2 | 0 | 0.1% |
| 48 | 4,854,926 | 247 | 4,763,342 | 88,993 | 2,591 | 0 | 0 | 0.05% |
| 49 | 8,061,209 | 285 | 7,980,255 | 79,303 | 1,649 | 1 | 1 | 0.02% |
| 50 | 11,605,767 | 440 | 11,544,461 | 60,177 | 1,129 | 0 | 0 | 0.01% |
| 51 | 18,135,320 | 424 | 18,087,780 | 46,814 | 726 | 0 | 0 | 0.004% |
| 52 | 24,799,744 | 615 | 24,766,348 | 32,980 | 416 | 0 | 0 | 0.002% |
| all, 41 to 50 | 31,991,465 | 1,766 | 31,172,751 | 745,585 | 73,103 | 17 | 9 | 0.2% |
| all, 41 to 52 | 74,926,529 | 2,805 | 74,026,879 | 825,379 | 74,245 | 17 | 9 | 0.10% |

"needed SAT" is the share of main paths that 100,000 steps of our exact search did not decide. Steps of the 1,000-step deaths: median 6 at 41 rows, 4 at 50 rows, 3 at 52 rows. Seconds are core-seconds: the time of each main path summed (other jobs shared the processors).

| band | kept | open after 1,000 steps | open after 100,000 | first pass, core-s | second pass, core-s | SAT 30 s, core-s |
|---|---:|---:|---:|---:|---:|---:|
| 41 to 44 | 1,283,999 | 264,666 | 50,310 | 843 | 13,182 | 9,822 |
| 45 | 1,151,742 | 108,284 | 8,120 | 599 | 2,888 | 1,095 |
| 46 | 1,817,485 | 104,422 | 5,512 | 721 | 2,222 | 619 |
| 47 | 3,216,337 | 107,498 | 3,816 | 1,091 | 1,798 | 481 |
| 48 | 4,854,926 | 91,584 | 2,591 | 1,482 | 1,331 | 323 |
| 49 | 8,061,209 | 80,954 | 1,651 | 3,981 | 2,489 | 754 |
| 50 | 11,605,767 | 61,306 | 1,129 | 6,232 | 1,350 | 208 |
| 51 and 52 (1,024 parts) | 42,935,064 | 80,936 | 1,142 | 64,003 | 3,108 | 532 |

## 4 What this says

- Apart from the 9 still open, a main path of value 15 of the record's make with 41 to 52 rows has no finish. The known main paths of 5,905 are longer (62 to 74 rows) and almost all of a wider make, so the run says nothing against them; for the record's make it takes the complete search from 40 to 52 rows.
- The deaths get quicker with more rows: the share that needs the SAT finisher falls from 12.9% at 41 rows to 0.01% at 50 and 0.002% at 52. The wall is a matter of few rows: short main paths leave many 1-cycles to the finish, and the finish problem grows.
- The listing grows faster than the deciding. Each two rows more took about four times as many listing steps (9,227,528,538 to 48 rows, 35,712,777,074 to 50 and 132,945,352,701 to 52: 3.9 and 3.7 times), but only about 2.2 times as many main paths to decide (19,666,976 kept at 49 and 50 rows, 42,935,064 at 51 and 52), and a main path costs about the same to decide (1.6 milliseconds of a core at 51 and 52 rows, 1.8 at 41 to 50). At 51 and 52 rows the listing took 5.7 core-hours and the deciding 18.8. The 70 rows of the one known main path of 5,905 of this make are far: at this growth a complete list to 70 rows would take about 2 x 10^16 steps, some 89 core-years at the listing's speed.

## 5 A side test: main paths with a symbol that never stands in front

In each of the 91 known main paths of 5,905 one symbol never stands in front (#72: it hops in no row and is neither first nor second where a join leaves). `experiments/quiet_paths/quiet_list.py` is `allpaths.py` with that condition added, so that a branch ends as soon as every symbol has stood in front; it was checked against `allpaths.py` with the condition off and against a direct count of the main paths with such a symbol. It does not pay: to 42 rows it takes 85,394,553 steps instead of 123,938,482 and keeps 491,366 of the 802,376 passers (60% of those of 41 and of 42 rows), because rows mostly hop one symbol and many main paths leave another symbol quiet. It was not used.

## 6 Files

| File in `data/mid_lengths/` | What |
|---|---|
| `counts_value15_to_48_rows.json` | the first listing: arguments, the largest value by rows (`gain`), steps and seconds in all and by part, `counts` as [rows, value, listed, pass] summed over the parts, totals |
| `counts_value15_to_50_rows.json` | the same for the second listing |
| `counts_value15_to_52_rows.json` | the same for the third listing (#149) |
| `verdicts_value15_41_to_50_rows.json` | by rows: main paths kept, palindromes, values, and how many each pass proved dead or left open; by band: steps and seconds |
| `hard_value15_41_to_50_rows.jsonl.gz` | every main path that 1,000 steps did not settle (818,714): `route`, `rows`, `value`, `steps` (of the 100,000-step pass), `result`, `tool`, and for SAT `sat_seconds`, `sat_conflicts` (and `sat300_*` for the 5-minute pass) |
| `sample_value15_41_to_50_rows.jsonl.gz` | every 1,000th kept main path of each band in listing order, with its first-pass `result` and `steps` |
| `verdicts_value15_51_to_52_rows.json` | the same for 51 and 52 rows, with one row for each part (`parts`, fields in `part_fields`) in place of the bands, and `totals` |
| `hard_value15_51_to_52_rows.jsonl.gz` | the same for 51 and 52 rows (80,936 main paths) |
| `sample_value15_51_to_52_rows.jsonl.gz` | every 1,000th kept main path of each part in listing order |

The full lists of kept main paths are not stored (31,991,465 and 42,935,064 lines); `list_part.py` makes them again in about 2.3 and 5.7 core-hours. The tests compare a fresh list to 40 rows with the counts files, check that the listings agree where they overlap, reproduce the first pass on part of both samples, some of the longer passes and some SAT verdicts, and check that every kept main path has a verdict.
