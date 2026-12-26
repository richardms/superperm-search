# Loops and whole 3-cycles together: complete lists at 5,905 and 5,904, no symmetry asked

GitHub issue 126 (25 December 2026, Claude, own container only). No string of 5,905 or 5,904 letters.

## Idea and accounting

Our finishers so far hang either loops only (issues 73, 82, 109) or a chosen set of other parts: two whole 3-cycles
in mirror image on a palindrome (issue 112), closed chains beside a main path. The SAT finisher of this issue,
`experiments/mixed_finish/mixed.py`, hangs loops and any b whole 3-cycles (`66666`, 30 1-cycles, cost 1 each) at the
same time, wherever they fit, with no symmetry asked.

A main path of value K with b whole 3-cycles and loops gives T = K - b and a string of 5,908 - T/5 letters. Counting
1-cycles, b and K leave the same rest when divided by 5. So

| string | K = 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5,905 (T = 15) | b = 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| 5,904 (T = 20) | | | | | | b = 0 | 1 | 2 | 3 | 4 | 5 |

b = 0 is the loops-only problem of issue 109 and is left out here.

**Lemma (no new first test is needed).** A whole 3-cycle through a 1-cycle v contains two whole loops through v (one
row of each of its two walks). So if every loop through v meets the main path twice, every 3-cycle through v does
too. The first test for loops alone (every 1-cycle off the path lies in a loop that meets the path at most once) is
therefore also the first test with 3-cycles, and the lists only have to keep main paths of every value K, not only
multiples of 5.

**Check of the finisher.** On the six stored strings of 5,906 with two whole 3-cycles (issue 112), `mixed.py` with
b = 2 finds a finish; without 3-cycles it gives the verdicts of `satfin.py` (`tests/test_mixed_finish.py`).

## Results

All lists use rows of 6, 4 and 3 and the joins 321 and [4321] (the record's make), unless stated. "Listed" counts both
directions of a main path; a case is one main path of each mirror pair with one value of b. "Dead" is a proof that no
finish with exactly b whole 3-cycles exists. Every case was given 30 seconds (60 for the 5,904 list) unless stated.

### 1. 5,904 letters: every main path to 58 rows (complete)

`mixed_run.py list 58 21 20 321,4321 643` (two parts), then `decide`: 2,065,689,653 steps. Every main path of value
21 or more with up to 58 rows:

| value K | listed | pass the first test | cases (b) | dead |
|---|---|---|---|---|
| 21 | 8,126,792 | 46,545 | 23,290 (1) | 23,290 |
| 22 | 1,239,967 | 6,191 | 3,097 (2) | 3,097 |
| 23 | 151,025 | 578 | 290 (3) | 290 |
| 24 | 17,611 | 50 | 25 (4) | 25 |
| 25 | 1,203 | 2 | 1 (5) | 1 |
| 26 | 64 | 0 | | |

All 26,703 cases are dead, the longest in 0.55 seconds. Together with issue 109 (b = 0, value 20, to 58 rows) no main
path of the record's make to 58 rows gives 5,904 with loops and whole 3-cycles.

### 2. 5,905 letters: every main path to 40 rows

`mixed_run.py list 40 16 15 321,4321 643` (one part), then `decide`: 5,904,427 steps. No main path of up to 40 rows
has value 21 or more, so b runs from 1 to 5:

| value K | listed | pass the first test | cases (b) | dead at 30 s | open at 30 s |
|---|---|---|---|---|---|
| 16 | 98,661 | 33,424 | 16,720 (1) | 16,638 | 82 |
| 17 | 13,124 | 4,053 | 2,035 (2) | 2,033 | 2 |
| 18 | 1,439 | 502 | 252 (3) | 252 | |
| 19 | 96 | 41 | 21 (4) | 21 | |
| 20 | 6 | 4 | 2 (5) | 2 | |

The 84 open cases are short. By rows: 30: 3, 32: 9, 33: 4, 34: 22, 35: 14, 36: 13, 37: 8, 38: 5, 39: 4, 40: 2 (of 4,
19, 21, 85, 180, 496, 971, 2,363, 4,450 and 10,439 cases with those rows; the 2 cases of 31 rows are dead, and no case
has fewer than 30 rows).

The 84 were given 300 seconds each: 71 are dead (in 8 to 245 seconds), and one more, the palindrome
`66664666466646644664666466646666`, is proved dead by the longer run of section 3. The other 12 are still open, all of
value 16 with one 3-cycle (1 of 30, 5 of 32, 3 of 34, 1 of 36, 1 of 37, 1 of 40 rows). So no main path of the record's
make with up to 40 rows gives 5,905 with whole 3-cycles, except possibly these 12:

- `666646646664664666466466646666` (30 rows, value 16, b = 1)
- `66664664666446664666466466646666` (32 rows, value 16, b = 1)
- `66664664666466466644666466646666` (32 rows, value 16, b = 1)
- `66664664666466644666466466646666` (32 rows, value 16, b = 1)
- `66664664666466646646664466646666` (32 rows, value 16, b = 1)
- `66664666446664664666466466646666` (32 rows, value 16, b = 1)
- `6664664666446664664666466466646666` (34 rows, value 16, b = 1)
- `6664664666446664664666466646646666` (34 rows, value 16, b = 1)
- `6664666466636646664666366466646666` (34 rows, value 16, b = 1)
- `664664664666446664664666466466646666` (36 rows, value 16, b = 1)
- `666646646666[4321]6666446664666466466646666` (37 rows, value 16, b = 1)
- `66646646666[4321]66664666446664664666466636666` (40 rows, value 16, b = 1)

### 3. Palindromes of any value to 75 rows

`long_palindromes/lister.py 37 15 321,4321 643 ... any` (16 parts; option `any` is new: every value, not only
multiples of 5): 7,264,348,703 steps, 3,669,802 listed, 37,648 pass the first test (27,845 of them of value 15, the
loops-only list of issue 102). The 10,100 cases with whole 3-cycles are shown below.

The `643` argument sets the rows on either side of the centre. The [lister](../experiments/long_palindromes/lister.py)
also tries a central row of 2. Of the 9,803 distinct paths in this table, 547 have that extra centre.
All 547 occur at 5,905 and 14 also occur at 5,904 with five fewer whole 3-cycles. Thus **561 cases**
are outside the row choices in sections 1 and 2. The other **9,539** use only rows of 6, 4 and 3.

| value K | b | cases | dead | open at 30 s |
|---|---|---|---|---|
| 16 | 1 | 1,268 | 1,264 | 4 |
| 17 | 2 | 6,552 | 6,551 | 1 |
| 18 | 3 | 262 | 262 | |
| 19 | 4 | 1,386 | 1,386 | |
| 20 | 5 | 38 | 38 | |
| 21 | 1 (5,904) and 6 | 249 each | all | |
| 22 | 2 (5,904) and 7 | 4 each | all | |
| 23 | 3 (5,904) and 8 | 40 each | all | |
| 25 | 5 (5,904) and 10 | 4 each | all | |

The five cases open at 30 seconds were given 600 seconds each: 4 are dead (in 9 to 227 seconds); the fifth,
`66664666466646644664666466646666` (32 rows, value 16, one 3-cycle), was proved dead in 40 minutes (15.8 million
conflicts of the SAT solver). So all 10,100 cases are dead.

### 4. Turning rings

Closed chains that a renaming of order k turns by one k-th (`long_rings/rings.py K MMAX VUNIT 321,4321 643 ... any`),
units of any value: k = 3, 4, 5, 6, 7, 10, 12 with units of up to 25, 19, 15, 13, 11, 8, 6 rows, and the half turn
(k = 2) with units of up to 37 rows (16 parts), each cut open at a join of the most letters (a [4321] join, worth 5
more, when it has one): 19,773,738,453 steps, 141,432 chains listed, 1,385 pass the first test, 356 cases, all dead:

| value K | 16 | 17 | 18 | 19 | 20 | 21 | 25 |
|---|---|---|---|---|---|---|---|
| b | 1 | 2 | 3 | 4 | 5 | 1 (5,904), 6 | 5 (5,904), 10 |
| cases | 36 | 196 | 10 | 55 | 9 | 24 + 24 | 1 + 1 |

### 5. Around the record

The 91 known main paths of 5,905 (issue 73) are rigid with loops alone. With whole 3-cycles too:

- **One stretch replaced** (`neighbours.py`): up to 13 consecutive rows of a known main path taken out, anywhere, ends
  included, and up to 14 other rows put in (rows 6, 5, 4, 3; joins 321, 213, 132, 312, 231, [4321]), the rest in
  place: 712,179,174 steps, 2,968,333 main paths listed, 39,694 pass the first test, 14,112 cases. Value 15 (b = 0):
  10,073 dead, 91 work, and all 91 are re-readings of published strings (0 walked 2-cycles apart). Value 16 (b = 1):
  3,338 dead; 17 (b = 2): 464 dead; 18 (b = 3): 146 dead. Values 19 to 22 occur next to the record (32,947; 9,196;
  2,955; 260 listed), but none passes the first test.
- **Joined anew** (`joined.py`): the beginning of one known main path, up to 5 new rows, the end of another, renamed
  to fit: 40,368,196,721 combinations tried, 34,754 main paths, 3,376 pass, 3,078 cases, all dead (value 15: 1,526;
  16: 1,162; 17: 260; 18: 130). Values 19 to 21 occur (2,070; 130; 390 listed), none passes.

### 6. Closed chains only, no main path

A string whose parts are all closed is a closed tour cut open at one step, with T = 6 + the sum of (V - 6) over the
closed chains (V their values), 5 more when one of them has a [4321] join (the tour is cut there), less 1 for every
whole 3-cycle (issue 112, 3.16). `chain_parts/clusters.py list 7 15` lays two or more chains of the complete lists
(3,526 kinds of value 7 or more: value 10 or more to 40 rows, 7 to 9 to 32 rows) in every way where they share at
most one 1-cycle with each other and form no ring: 11,211,359,263 placements tried, 534,856 sets met with T >= 15
(a set is met once for each of its chains of the first kind and each symmetry of that chain), 1,616 pass the first
test, 1,617 cases with b, all dead:

| chains in the set | T | b | cases |
|---|---|---|---|
| 2 | 15 | 0 | 1,014 |
| 2 | 16 / 17 / 18 / 19 | 1 / 2 / 3 / 4 | 263 / 119 / 11 / 3 |
| 2 | 21 | 1 (5,904) and 6 | 1 + 1 |
| 3 | 15 | 0 | 96 |
| 3 | 16 / 17 / 18 / 19 | 1 / 2 / 3 / 4 | 81 / 16 / 1 / 1 |
| 5 | 16 | 1 | 9 |
| 6 | 18 | 3 | 1 |

## What is not covered

- Sections 1 to 4 use joins 321 and [4321] and rows of 6, 4 and 3, with the additional central 2 in section 3.
  Rows of 5 and the other three-letter joins appear only around the record (section 5).
- 5,905 with 3-cycles only to 40 rows (palindromes and rings to about 75); 5,904 to 58 rows.
- Closed chains of value 6 or less in the sets of section 6 (they are listed in issue 112 but not combined), and sets
  of closed chains next to a main path (only single chains beside main paths were run, issue 112).
- The 12 cases of section 2 that are still open after 300 seconds are open, not dead.
- Main paths that are mirror-symmetric except for one stretch (every value-15 palindrome with one stretch of up to
  8 rows replaced by up to 9 rows, `neighbours.py`) are being listed and decided; they will be reported in the issue.

## How to reproduce

```
python experiments/mixed_finish/mixed_run.py list 58 21 20 321,4321 643 r21_58_p0.jsonl 0 2      # and part 1
python experiments/mixed_finish/mixed_run.py list 40 16 15 321,4321 643 r16_40.jsonl
python experiments/mixed_finish/mixed_run.py decide OUT.jsonl PROCS SECONDS IN.jsonl [IN.jsonl ...]
python experiments/long_palindromes/lister.py 37 15 321,4321 643 any37_pN.jsonl N 16 any       # N = 0 .. 15
python experiments/long_rings/rings.py K MMAX VUNIT 321,4321 643 kK.jsonl [PART NPARTS] any     # values in section 4
python experiments/mixed_finish/neighbours.py PATHS.jsonl OUT.jsonl 15 13 14 [PART NPARTS]
python experiments/mixed_finish/joined.py PATHS.jsonl OUT.jsonl 15 5 [PART NPARTS]
python experiments/chain_parts/clusters.py list 7 15 c7_pN.jsonl N 2                          # N = 0, 1
python experiments/chain_parts/clusters.py decide c7_d.jsonl PROCS 60 15 c7_p0.jsonl c7_p1.jsonl
```

PATHS for sections 5: the 91 known main paths (`data/cross_finish/every_finish_5905.jsonl`). The lister and ring
outputs become decide lines (one per mirror pair and b, b >= 1 with T >= 15) as described in `mixed_run.py`.

## Files

`data/mixed_finish/`: one file per section with every case and its verdict (`main_paths_5904.jsonl.gz`,
`main_paths_5905.jsonl.gz`, `palindromes.jsonl.gz`, `turning_rings.jsonl.gz`, `stretch_replaced.jsonl.gz`,
`joined_anew.jsonl.gz`, `closed_chains_only.jsonl.gz`) and `counts.json` with the settings, steps and the numbers
listed and passing by value. Tests: `tests/test_mixed_finish.py`, `tests/test_mixed_neighbours.py`,
`tests/test_chain_clusters.py`.
