# Rows of 2 and every four-letter join: complete lists of 5,904 without symmetry

Issue [#146](https://github.com/richardms/superperm-search/issues/146) (26 December 2026, Claude, own container only). Lister `experiments/every_path/allpaths.py` (unchanged), filter `experiments/every_path/wider_new.py` (new option `--drop`), data in `data/rows_of_two/`, tests in `tests/test_rows_of_two_data.py`. No string came out.

## In short

- **Rows of 2 to 54 rows: no string of 5,904.** Every main path of value 20 or more with rows of 6, 5, 4, 3 and 2 and the joins 321, 312, 231, 132, 213 and [4321], up to 54 rows, is dead. Of the 489,339 different main paths that pass the first test, 356,001 are exactly the list of [the wider make](wider_make.md) (#135), row by row, and the other 133,338 have at least one row of 2. Our exact search proves 133,312 of them dead within 935 steps (median 3) and the SAT finisher the other 26, each within 0.11 seconds.
- **Every four-letter join to 50 rows: no string of 5,904.** With all 23 four-letter joins as well, 655 more main paths up to 50 rows pass the first test. They use 8 of the 22 four-letter joins that no list here had; all 655 are dead.
- So within these lengths the two things the earlier lists left out, rows of 2 and the other four-letter joins, give nothing. Rows of 2 add 37% to the main paths that pass the first test (65% to the steps); the other four-letter joins add 2% more.

## 1 What is listed

[Every path](every_path.md) (#109) listed the record's make (rows of 6, 4 and 3, joins 321 and [4321]) and [the wider make](wider_make.md) (#135) added rows of 5 and the other three-letter joins. The strings of 5,906 of the record's kind end with rows of 1 or 2, and of the four-letter joins the lists had only [4321]; the other 22 were in no complete list of main paths, so both were worth a list. Rows of 1 stay out: a row of one 1-cycle bars its own 2-cycle, which the first test does not know.

```
python experiments/every_path/allpaths.py 54 20 all3,4321 65432 r2_54_pN.jsonl N 16    # N = 0 .. 15
python experiments/every_path/allpaths.py 50 20 all4 65432 a4_50_pN.jsonl N 4          # N = 0 .. 3
python experiments/every_path/wider_new.py r2_54_new.jsonl r2_54_p*.jsonl --drop wider
python experiments/every_path/wider_new.py a4_50_new.jsonl a4_50_p*.jsonl --drop rows2
python experiments/long_palindromes/decide.py d2_54_new.jsonl 1 1000 30 r2_54_new.jsonl  # our search, then SAT
```

`all4` is the five three-letter joins and all 23 four-letter joins (every order of 1234 but 1234 itself). `wider_new.py` keeps the smaller text of each mirror pair, checks that every mirror image is there, and drops the main paths of an earlier make: `--drop wider` those with no row of 2 (rows of 6, 5, 4 and 3, joins of three letters and [4321]), `--drop rows2` those that also may have rows of 2, so that only main paths with a four-letter join other than [4321] stay.

| list | steps | core-seconds | listed | pass the first test | different | palindromes | of the earlier make | new |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| rows of 2, to 54 rows | 41,566,263,295 | 10,659 | 36,092,876 | 978,650 | 489,339 | 28 | 356,001 | 133,338 |
| every join and rows of 2, to 50 rows | 864,485,971 | 470 | 822,292 | 60,769 | 30,391 | 13 | 29,736 | 655 |

"Listed" and "pass" count each main path in both reading directions, a palindrome once. All new main paths have value exactly 20 (the list has 12 main paths of value 25 at 54 rows, the same as #135's, and none passes).

## 2 Rows of 2

| rows | listed | pass | pass in #135 | new | dead |
|---|---:|---:|---:|---:|---:|
| 40 | 6 | 4 | 4 | 0 | |
| 41 | 14 | 6 | 6 | 0 | |
| 42 | 58 | 22 | 18 | 2 | 2 |
| 43 | 212 | 64 | 64 | 0 | |
| 44 | 734 | 164 | 136 | 14 | 14 |
| 45 | 2,086 | 368 | 340 | 14 | 14 |
| 46 | 7,570 | 1,195 | 1,003 | 96 | 96 |
| 47 | 21,950 | 2,572 | 2,112 | 230 | 230 |
| 48 | 66,457 | 6,481 | 5,207 | 637 | 637 |
| 49 | 182,348 | 14,702 | 11,770 | 1,466 | 1,466 |
| 50 | 514,491 | 33,881 | 26,381 | 3,750 | 3,750 |
| 51 | 1,344,440 | 66,650 | 50,958 | 7,846 | 7,846 |
| 52 | 3,525,731 | 133,122 | 98,389 | 17,368 | 17,368 |
| 53 | 8,761,967 | 250,298 | 182,588 | 33,855 | 33,855 |
| 54 | 21,664,800 | 469,121 | 333,002 | 68,060 | 68,060 |
| all | 36,092,876 | 978,650 | 711,978 | 133,338 | 133,338 |

In every row count the passers of this list minus those of #135 are exactly twice the new main paths less the new palindromes, so the part without rows of 2 is #135's list again; its 356,001 different main paths are #135's number. The 54-row list took 3 hours of one core in 16 parts (three at a time); deciding the new ones took 5 minutes of one core.

- 119,948 new main paths have one row of 2, 12,905 two, 478 three and 7 four. 4 are palindromes, for example `6664666466266466646646664664666466466646626646664666` (52 rows).
- The two shortest are `666646646664666466466626664664666466646666` and `666646664664666266646646664666466466646666` (42 rows).
- Rows of 2 change the largest value a main path of a given length can have only once up to 54 rows: at 50 rows it is 24, not 23. The two main paths that reach it are one mirror pair, `66664666466646646664666466466626664664666466646666`; 24 is no value a finish can use (it must be a multiple of 5) and both fail the first test.

## 3 Every four-letter join

| rows | listed | pass | pass with rows of 2 only | new | dead |
|---|---:|---:|---:|---:|---:|
| 40 to 44 | 1,028 | 260 | 260 | 0 | |
| 45 | 2,116 | 374 | 368 | 3 | 3 |
| 46 | 7,698 | 1,201 | 1,195 | 3 | 3 |
| 47 | 22,406 | 2,632 | 2,572 | 30 | 30 |
| 48 | 68,119 | 6,589 | 6,481 | 54 | 54 |
| 49 | 188,160 | 15,072 | 14,702 | 185 | 185 |
| 50 | 532,765 | 34,641 | 33,881 | 380 | 380 |
| all | 822,292 | 60,769 | 59,459 | 655 | 655 |

The new main paths use these four-letter joins (main paths with the join): [4312] 380, [4231] 176, [2431] 28, [3241] 28, [4132] 21, [3214] 11, [4213] 8, [1432] 3. The other 14 appear in no main path of value 20 up to 50 rows that passes the first test. 652 new main paths have one such join and 3 have two; 38 also have a row of 2. Our exact search proves 646 dead within 798 steps and the SAT finisher the other 9.

## 4 What this says

Up to 54 rows with rows of 2, and up to 50 rows with every join, no main path of value 20 has a finish. A string of 5,904 built as one main path with loops needs a longer main path, rows of 1, or joins of five letters, which no list here has. The work grows about 2.7 times a row, so the list with rows of 2 to 58 rows would take about 165 core-hours; the record's own lengths (62 to 74 rows) are out of reach for complete lists, as in [#143](record_lengths.md).

## 5 Files

| File in `data/rows_of_two/` | What |
|---|---|
| `counts_value20_rows_of_two_to_54_rows.json` | the list with rows of 2: arguments, steps, seconds, the largest value by rows (`gain`), `counts` as [rows, value, listed, pass], totals, new main paths by rows, verdicts by tool |
| `verdicts_value20_rows_of_two_42_to_54_rows.jsonl.gz` | one line for each of the 133,338 new main paths: `route`, `rows`, `value`, `palindrome`, `tool` (settle or sat), `result`, `steps`, `seconds` (and `conflicts` for SAT) |
| `counts_value20_every_join_to_50_rows.json` | the same for the list with every four-letter join |
| `verdicts_value20_every_join_45_to_50_rows.jsonl.gz` | one line for each of its 655 new main paths |

The tests (`tests/test_rows_of_two_data.py`) list both makes again to 45 and 44 rows and compare row by row, check the totals and the match with #135's list, check every stored main path for its make, value and mirror order, and decide a few again.
