# Every mirror-symmetric main path of the record's kind, up to 75 rows

Work for [issue #102](https://github.com/richardms/superperm-search/issues/102), 24 and 25 December 2026.

One of the 91 known main paths of 5,905 is its own mirror image and uses nothing but rows of 6, 4 and 3 and the joins 321 and [4321]:

`4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664` (70 rows, value 15).

[Issue 94](https://github.com/richardms/superperm-search/issues/94) listed every mirror-symmetric main path of that kind up to 55 rows; none can be finished. This note pushes the complete list to 75 rows, past the record's own length, and tests every main path on it.

In short:

- **In its kind the record is alone.** Up to 75 rows there are 2,599,506 palindromes of value 15 or more that use only rows of 6, 4, 3 and the joins 321 and [4321]. 27,887 pass the first test, and the exact finisher proves every one of them dead except the known main path of 70 rows.
- **With the ends of the other known palindromes it is the same.** If each half may close with an end part of up to 12 rows that uses the joins [213], [132], 312, 231 and rows of 5, the list has 6,815,243 main paths and 82,057 pass the first test. Exactly 13 can be finished. They are the 13 known palindromes of 5,905, which all have the same middle and differ only near the ends.
- **Nothing at 5,904.** The wider list holds 7,768 palindromes of value 20 and 1,949 of value 25. 45 of them pass the first test, and the finisher needs at most 40 steps to prove each dead.
- **Longer lists of this kind would add next to nothing.** The share that passes the first test falls from 67% at 40 rows to 0.2% at 74, and the number that pass is past its peak (6,339 at 64 rows, 3,574 at 74): long main paths of this kind leave 1-cycles that no whole 2-cycle can bring in.
- 14 short main paths of value 15 (27 to 37 rows) stay undecided, the same ones as in issues 82 and 94.
- **One step down, at 5,906, it is the same.** 2,358,915 palindromes of value 10; 62,834 pass the first test; from 46 rows up all 57,105 are proved dead. Four short ones (18 to 26 rows) are known main paths of 5,906, and 1,561 of 18 to 44 rows are not decided.

Words as in `docs/route_training_set.md` and `docs/mirror_finish.md`: a row is 1 to 6 consecutive 1-cycles of one 2-cycle, rows are joined by steps of three or more letters, the value of a main path is its 1-cycles less 5 x (rows + letters of joins beyond three), and a main path of value V with a finish (a set of whole 2-cycles that brings in every other 1-cycle) is a string of 5908 - V / 5 letters. A main path is its own mirror image if `superperm.routes.mirror(text) == text`; this note calls it a palindrome.

## 1. The lister (`lister.py`)

It is the search of `experiments/mirror_finish/list_paths.py`, written for numba:

- A palindrome has one of two centres: a join that reads the same backwards (321 or [4321] here), or the middle of a row of 6, 4 or 2. One half is grown row by row from the centre; a 1-cycle is refused if it or its mirror image is already used.
- A branch is left when even rows of 6 on every row that is left could not bring the value to the least value asked for.
- Every main path whose value is a multiple of 5 and at least that value is counted, at every length up to KMAX rows in a half (so up to 2 x KMAX rows with a join in the centre and 2 x KMAX + 1 with a row in the centre).
- **The first test is inside.** A whole 2-cycle can bring in 1-cycles only if at most one of its six 1-cycles is on the main path. If some 1-cycle off the main path lies in no such 2-cycle, nothing finishes the main path. Only main paths that pass are written out.
- The search can be cut into parts (at row 5 of the half) that run side by side.

It walks about 3 million rows a second on one core (1.7 million with the end parts described below). The Python lister needed 173 seconds for the list of issue 94 (27 rows in a half, value 10 and more); this one needs 15.

Checks (`tests/test_long_palindromes.py`):

- On four short lists, with different rows and joins, it gives exactly the main paths, the values and the number of steps of the Python lister, and the parts together give the whole list.
- On the list of issue 94 it gives the same 138,936 main paths, and its first test fails exactly the main paths that the exact finisher `settle` had proved dead without a single step (all 50,851 stored verdicts agree).
- A main path that fails the first test is dead for `settle` (60 cases in the test).

**End parts.** Twelve other known main paths of 5,905 are palindromes too. They have the same middle as the one above and differ only near the two ends, where they use the joins [213], [132] and 312 and rows of 5, for example `46664[132]55[213]46666[4321]...[4321]66664[132]55[213]46664`. To take them in without letting the list explode, each half may close with an *end part*: it begins at the first join out of a second set of joins, has at most a given number of rows and at most a given number of those joins, and only there further rows (5) may be used. `ends=213,132,312,231:5:12:4` means: end parts of at most 12 rows with at most 4 of the joins [213], [132], 312, 231, rows of 5 allowed there. The lister with end parts was checked against the Python lister run with all those joins and rows everywhere, filtered to the same family (four settings).

**What did not help.** A 1-cycle off the main path that no whole 2-cycle can bring in must be walked by the main path itself. I let the search leave a branch as soon as such a 1-cycle and its mirror image were both further away than the rows left (a table of the fewest rows from every permutation to every 1-cycle). It finds the same main paths, but saves under 1% of the steps and costs more than that, because nearly all steps of the search are in its last few rows, where everything is still within reach. It is not in the tool.

## 2. Deciding a main path (`decide.py`)

Each main path that passes the first test goes to `settle` (`superperm/forest.py`), the exact search for a set of whole 2-cycles: "dead" is a proof, "works" comes with the loops and a checked string. Main paths of 56 rows and more are easy for it: the median is 2 steps, 99% need at most 54, and one needed more than 100,000 (1.7 million). Short main paths are the hard ones, as in every earlier issue.

## 3. Results

### 3.1 Rows of 6, 4, 3 and the joins 321, [4321]

Up to 37 rows in a half, value 15 and more: 7,264,348,703 steps of the search, 40 minutes of one core.

| rows | value | main paths | pass the first test | proved dead | can be finished | not decided |
|---|---:|---:|---:|---:|---:|---:|
| 27 to 55 | 15 | 28,574 | 5,869 | 5,855 | 0 | 14 |
| 27 to 55 | 20 | 64 | 10 | 10 | 0 | 0 |
| 56 to 70 | 15 | 1,116,926 | 19,398 | 19,397 | 1 | 0 |
| 56 to 70 | 20 | 2,331 | 28 | 28 | 0 | 0 |
| 56 to 70 | 25 | 471 | 2 | 2 | 0 | 0 |
| 71 to 75 | 15 | 1,448,111 | 2,578 | 2,578 | 0 | 0 |
| 71 to 75 | 20 | 1,952 | 0 | 0 | 0 | 0 |
| 71 to 75 | 25 | 1,077 | 2 | 2 | 0 | 0 |
| all | | 2,599,506 | 27,887 | 27,872 | 1 | 14 |

The one that can be finished is the known main path of 70 rows; `settle` finds a finish at once and the string has 5,905 letters. That is the check of the whole run: the list is made without any knowledge of it.

"Proved dead" is `settle` run to its end for all but 58 short main paths (52 rows at most), which `settle` left open after ten million steps; those 58 were proved dead by the SAT finisher in issues 82 and 94 (`source` in the data file). The 14 not decided are the ones those issues left open too.

### 3.2 The same with end parts

`ends=213,132,312,231:5:12:4`, up to 37 rows in a half, value 15 and more: 10,520,687,746 steps, 105 minutes of one core. The list contains the list of 3.1.

| rows | value | main paths | pass the first test | proved dead | can be finished | not decided |
|---|---:|---:|---:|---:|---:|---:|
| 27 to 55 | 15 | 77,087 | 16,314 | 16,300 | 0 | 14 |
| 27 to 55 | 20 | 75 | 10 | 10 | 0 | 0 |
| 56 to 70 | 15 | 2,977,411 | 56,753 | 56,749 | 4 | 0 |
| 56 to 70 | 20 | 3,908 | 29 | 29 | 0 | 0 |
| 56 to 70 | 25 | 520 | 2 | 2 | 0 | 0 |
| 71 to 75 | 15 | 3,751,028 | 8,945 | 8,936 | 9 | 0 |
| 71 to 75 | 20 | 3,785 | 2 | 2 | 0 | 0 |
| 71 to 75 | 25 | 1,429 | 2 | 2 | 0 | 0 |
| all | | 6,815,243 | 82,057 | 82,030 | 13 | 14 |

The 13 that can be finished:

| rows | main path |
|---:|---|
| 62 | `6[312]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]6` |
| 64 | `65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[132]56` |
| 64 | `66[132]36666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66663[213]66` |
| 70 | `4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664` |
| 72 | `46663[213]6[312]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]6[132]36664` |
| 72 | `46664[132]5[312]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]5[213]46664` |
| 72 | `46664[312]5[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[132]5[312]46664` |
| 72 | `46664[312]6[132]36666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66663[213]6[312]46664` |
| 74 | `46663[213]65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[132]56[132]36664` |
| 74 | `46663[213]66[132]36666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66663[213]66[132]36664` |
| 74 | `46664[132]55[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[132]55[213]46664` |
| 74 | `46664[132]56[132]36666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66663[213]65[213]46664` |
| 74 | `46664[312]55[312]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]55[312]46664` |

These are exactly the 13 of the 91 known main paths of 5,905 that are their own mirror image (compared text by text with the main paths in `data/cross_finish/every_finish_5905.jsonl`). All have the middle `6666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666` and differ in the rows before and after it. The known ends need at most 7 rows and 2 of the other joins in a half; the list allows 12 and 4.

Besides the 72 short main paths of 3.1, 15 more (37 to 44 rows) were left open by `settle` after ten million steps; the SAT finisher proved all 15 dead in 94 seconds together.

### 3.3 Value 10: main paths of 5,906

The same list as 3.1 with value 10 let in (`lister.py 37 10 321,4321 643`): 24,547,937,839 steps, 130 minutes of one core. The palindromes of value 10 alone:

| rows | main paths | pass the first test | proved dead | can be finished | not decided |
|---|---:|---:|---:|---:|---:|
| 18 to 29 | 73 | 69 | 1 | 4 | 64 |
| 30 to 37 | 952 | 754 | 143 | 0 | 611 |
| 38 to 45 | 8,932 | 4,906 | 4,020 | 0 | 886 |
| 46 to 59 | 235,730 | 36,931 | 36,931 | 0 | 0 |
| 60 to 74 | 2,113,228 | 20,174 | 20,174 | 0 | 0 |
| all | 2,358,915 | 62,834 | 61,269 | 4 | 1,561 |

- **From 46 rows up every palindrome of value 10 is dead**: 57,105 pass the first test and none can be finished. 8,355 of the verdicts are those of issue 94 (its list went to 55 rows), the rest is `settle` with 100,000 steps; the 114 that it left open went to `settle` with ten million steps (96 dead) and then to the SAT finisher (the last 18, of 46 to 52 rows, dead in 38 seconds together).
- The four that can be finished are known main paths of 5,906 with a finish on file (`data/mirror_finish/verdicts.jsonl.gz`): `666466646646664666` (18 rows), `666366466646646664663666` and `666646646636636646646666` (24 rows), `66466466466644666466466466` (26 rows).
- 1,561 of 18 to 44 rows are not decided: `settle` stopped at 100,000 steps and nothing longer was run on them. For 1,146 of them the mirror-pair search of issues 70 and 86 has proved that no finish is its own mirror image; for any finish they are behind the wall that every earlier issue met at these lengths.

So at value 10 the picture is the same as at value 15, one step down: what can be finished is short (18 to 26 rows here), and the long palindromes of the record's make are all dead, although 57,105 of them pass the first test.

## 4. What this says

- The 13 known palindromes of 5,905 are one middle with different ends, and no other middle of this kind works: not shorter, not longer up to 75 rows, and not with any end part of up to 12 rows. So the record's family is not a sample from a larger family of mirror-symmetric main paths of the same make. A second family would have to differ in kind: not its own mirror image, or with other joins of four letters, or with rows of 5 or the other joins in its middle.
- Value 20 and 25 are not rare on paper (9,717 palindromes in the wider list), but nearly all of them strand 1-cycles: only 45 pass the first test, and none of those comes near a finish.
- The first test decides almost everything at these lengths. By rows, in the wider list:

| rows | main paths | pass the first test | share |
|---:|---:|---:|---:|
| 40 | 63 | 42 | 67% |
| 48 | 1,848 | 658 | 36% |
| 56 | 27,010 | 3,595 | 13% |
| 64 | 226,262 | 6,339 | 2.8% |
| 70 | 809,118 | 5,392 | 0.67% |
| 74 | 1,660,805 | 3,574 | 0.22% |

  The list grows about 2 times for every two rows, the part that passes the first test shrinks from 64 rows on. The known main paths (62 to 74 rows) sit where a main path is as dense as it can be while every 1-cycle off it can still be brought in.

## 5. Limits

- Only main paths that are their own mirror image, with a join or the middle of a row of 6, 4 or 2 in the centre.
- Only the rows and joins named with each list. A palindrome of 5,905 that needs a row of 5 or one of the other joins outside its end parts, or another join of four letters, is not on these lists.
- Finishes are sets of whole 2-cycles, as in all published strings of 5,905.
- 1,561 palindromes of value 10 (18 to 44 rows) are not decided (3.3).
- 14 short main paths of value 15 (27 to 37 rows) are not decided. They are the ones that issue 82 left open after 10 or 15 minutes of the SAT finisher each (`data/sat_finish/mirror_value15_any_finish.jsonl.gz`); none of them has a finish that is its own mirror image (`data/mirror_finish/verdicts.jsonl.gz`).

## 6. Files and commands

- `experiments/long_palindromes/lister.py`, `decide.py`, `collect.py`, `summary.py`.
- `data/long_palindromes/counts_*.json`: how many main paths were listed and how many pass the first test, by rows and value. `verdicts_*.jsonl.gz`: one line for every main path that passes the first test (route, rows, value, result, tool, steps; `source` if the verdict is the SAT finisher's from an earlier issue).
- `tests/test_long_palindromes.py`.

```
cd experiments/long_palindromes
for p in 0 1 2 3; do python lister.py 37 15 321,4321 643 pure_p$p.jsonl $p 4 & done; wait      # 10 minutes on 4 cores
python decide.py decided.jsonl 4 1e7 0 pure_p*.jsonl                                           # settle, 10 million steps
python collect.py pure ../../data/long_palindromes decided.jsonl pure_p0.jsonl pure_p1.jsonl pure_p2.jsonl pure_p3.jsonl
python summary.py decided.jsonl pure_p*.jsonl.counts.json
python lister.py 37 15 321,4321 643 ends_p0.jsonl 0 4 ends=213,132,312,231:5:12:4              # with end parts
python lister.py 37 10 321,4321 643 ten_p0.jsonl 0 16                                          # value 10 and more
python collect.py pure_value10 ../../data/long_palindromes decided.jsonl ten_p*.jsonl value=10
```

Needs numba; `decide.py` needs PySAT only when it is given seconds for the SAT finisher.

## 7. Added on 25 December: every four-letter join (ten of sixteen parts), and value 10 with one symbol barred

Two runs that were started after the sections above and stopped when other work took the machine. Neither changes the picture.

**Every four-letter join.** The list of 3.1 with all 23 joins of four letters allowed instead of [4321] alone (`lister.py 33 15 321,1243,...,4321 643 OUT PART 16`: value 15 and more, 33 rows in a half). Ten of the sixteen parts were listed: 16,510,792,300 steps, 612,452 palindromes, 20,463 pass the first test (29 of value 20 and 2 of value 25 among them). 14,268 of those have no four-letter join but [4321] and are in the list of 3.1 already. The other 6,195 are new:

- 6,143 are dead (`settle`, 100,000 steps);
- 52 are open after that (32 to 53 rows, and three of 66 rows). None of the 52 has a finish that is its own mirror image: the mirror finisher with no symbol barred runs out within 5 million steps on every one;
- the SAT finisher (90 seconds a case, on a machine shared with other runs) shows that 50 of the 52 have no finish of any kind. Two stay open for a finish without mirror symmetry: `6666466646646666[4312]6666466466646666` (32 rows) and `6666466466366646666[4312]6666466636646646666` (38 rows), both in the range where our finishers decide little (the wall of [issue #79](path_pieces.md)).

So of the palindromes listed, none with another four-letter join is known to have a finish, and at most two can have one. The verdicts are in `data/long_palindromes/verdicts_four_letter_joins_parts_0_to_9.jsonl.gz` (`mirror_symmetric_finish` is `none` for the 52 that `settle` left open). The last six parts were run later: section 8.

**Value 10 with one symbol barred.** Section 3.3 leaves 1,561 palindromes of value 10 undecided (18 to 44 rows). For 1,399 of them (all 1,323 of 34 to 44 rows and 76 of the 114 of 32 rows) the SAT finisher was run with one symbol barred from hopping, 20 seconds a case, as in the note on [every main path](every_path.md), section 3.3: every symbol in turn, where a symbol and its mirror partner are one case, which makes five cases a palindrome. 6,955 of the 6,992 cases are dead. 1,372 of the 1,399 palindromes have no finish in which such a symbol never hops (1,303 of the 1,323 of 34 to 44 rows); the other 27 (32 to 36 rows) have an open case. Nothing works. The verdicts are in `data/long_palindromes/verdicts_value10_one_symbol_barred.jsonl.gz`. This is a statement about one family of finishes, the family of every known string of 5,905 and of most of Egan's 5,906; the general finish of these palindromes stays open.

Not run at all: the same lists with rows of 5 in the middle, which were planned as a further widening.

## 8. Added on 25 December, later: the list with every four-letter join is complete

The six parts that section 7 left out were run (parts 10 to 15 of 16, half an hour on four cores). The whole list, value 15 and more with at most 33 rows in a half, so up to 67 rows:

| all sixteen parts | |
|---|---|
| steps | 26,234,485,660 |
| palindromes | 882,681 |
| pass the first test | 29,496 (29,454 of value 15, 40 of value 20, 2 of value 25) |
| of those, with no four-letter join but [4321] | 21,428: exactly the palindromes of 3.1 with up to 67 rows (the same set, compared text by text) |
| of those, with another four-letter join | 8,068 (6,195 in section 7, 1,873 here) |

The 1,873 of the last six parts (37 to 67 rows; 1,869 of value 15 and 4 of value 20):

- 1,867 are dead (`settle`, 100,000 steps);
- six are open after that, palindromes of 37 to 45 rows of the shape `X[4312]M[4312]X'`, five of them with the middle `6666466466646646666`. None has a finish that is its own mirror image (the mirror finisher stops at once), and the SAT finisher proves each of them dead in under a second.

So of the 8,068 palindromes with another four-letter join, 8,066 have no finish, and the two of section 7 stay open for a finish without mirror symmetry. No palindrome of this make with a four-letter join other than [4321] is known to work, and the list is now complete to 67 rows.

Data: `data/long_palindromes/verdicts_four_letter_joins_parts_10_to_15.jsonl.gz` (as the file of parts 0 to 9) and `counts_four_letter_joins.json` (steps and counts of every part). Test: `tests/test_long_palindromes_four.py`.

## 9. Added on 25 December, afternoon: rows of 5 anywhere

Sections 5 and 7 named rows of 5 outside the end parts as not run. The lister takes them (`ROWS` = `6543`); with the joins 321 and [4321], value 15 and more and at most 37 rows in a half, so up to 75 rows, the list was run in 32 parts (2.4 core-hours):

| all 32 parts | |
|---|---|
| steps | 23,316,791,633 |
| palindromes | 4,112,199 (4,104,770 of value 15, 5,443 of value 20, 1,986 of value 25) |
| pass the first test | 36,468 (36,423 of value 15, 41 of value 20, 4 of value 25) |
| of those, with no row of 5 | 27,887: exactly the palindromes of 3.1 (the same set, compared text by text) |
| of those, with rows of 5 | 8,581 (8,578 of value 15, 3 of value 20), with 31 to 75 rows |

A palindrome has its rows of 5 in mirror pairs: 8,093 of the 8,581 have two, 481 have four and 7 have six. Where they are:

| rows of 5 | palindromes | dead by `settle` (100,000 steps) | open after that |
|---|---|---|---|
| only as the first and the last row | 5,434 | 5,415 | 19 |
| as the first and the last row, and inside | 395 | 395 | 0 |
| only inside | 2,752 | 2,752 | 0 |

The search needs 3 steps at the median and 91,935 at most. The 19 that it leaves open have 31 to 53 rows and are a palindrome of 3.1 with a row of 5 put before and after it, as `5666466646646664666466466646665`. None of them has a finish that is its own mirror image (the mirror finisher stops at once), and the SAT finisher proves all 19 dead, in 66 seconds together.

So all 8,581 palindromes with rows of 5 are dead, the three of value 20 among them: no palindrome of this make with a row of 5 gives a string of 5,905 or 5,904, to 75 rows.

A note on the first line of the table. A palindrome of 3.1 with a row of 5 before and after it is a palindrome of the same value. In all 5,434 the palindrome inside is one of the 27,887 of 3.1 that pass the first test: 5,431 dead ones, two of the fourteen that are open in 3.1 (those of 29 and 31 rows) and the one that works. With the two rows of 5 all of them are dead, also the one whose inner palindrome works and the two whose inner palindromes are open. (The twelve known palindromes of 5,905 with rows of 5 in their end parts use other joins there, section 3.2; they are not of this make.)

Data: `data/long_palindromes/counts_rows_of_5.json` (steps and counts of every part) and `verdicts_rows_of_5.jsonl.gz` (one line for each of the 8,581). Test: `tests/test_long_palindromes_five.py`.
