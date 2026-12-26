# Main paths that are mirror-symmetric except for one stretch

Issue [#132](https://github.com/richardms/superperm-search/issues/132). Generator `experiments/mixed_finish/neighbours.py` (from [#126](mixed_finish.md)), data in `data/near_palindromes/`, tests in `tests/test_near_palindromes_data.py`.

The record's 91 main paths are the ends of 13 palindromes combined freely ([long palindromes](long_palindromes.md), section 3.2), so most of them are mirror-symmetric except at one end. The complete lists without symmetry stop at 40 rows ([every path](every_path.md), [loops and whole 3-cycles](mixed_finish.md)); with symmetry they reach 75 rows. This note takes every main path of value 15 that is its own mirror image and changes it in one place, which reaches the length of the record's main paths without asking for symmetry.

## In short

- **No new string.** Every case of 5,904 and 5,903 is dead, and so is every case of 5,905 of more than 40 rows except 12 that work: they are 12 of the record's own main paths, each the 70-row palindrome that works with one end replaced, and they give published strings again.
- **5,905 with loops alone:** 928,955 different main paths of 29 to 83 rows. Our exact search proves 911,434 dead, the SAT finisher and other lists 17,011 more. Of the 498 of 29 to 40 rows that stay without a verdict for any finish, 497 have no finish in which a symbol never hops, the build of every known string of 5,905 ([#72](never_hop.md)); the other one has an open case there too.
- **5,905 with whole 3-cycles** ([#126](mixed_finish.md)): 309,087 cases, 309,073 dead, 9 more in the longer runs of #126 and 5 open (30 to 36 rows, value 16 with one 3-cycle).

## 1 What is listed

The seeds are the 27,845 main paths of value 15 of the first list of [#102](long_palindromes.md) (`data/long_palindromes/verdicts_pure.jsonl.gz`): mirror-symmetric, up to 75 rows, rows of 6, 4 and 3 with a row of 2 in the centre of some, joins 321 and [4321], passing the first test. One of them works (the 70-row palindrome of the record), the others are dead or, at 27 to 37 rows, open.

`neighbours.py PATHS OUT 15 8 9 PART 32` takes out up to 8 consecutive rows of a seed, anywhere, its ends included, and puts in up to 9 other rows such that the rest of the main path stays where it is, no 1-cycle is walked twice and the value is 15 or more. The new rows have 6, 5, 4 or 3 1-cycles and the new joins are 321, 213, 132, 312, 231 or [4321]; this is wider than the make of the seeds, and every one of the 32 lists was made with these settings (their `.counts.json` files record `rows` and `joins`). Codex's pull request #134 adds an option `--record` that puts in only rows of 6, 4 and 3 and the joins 321 and [4321]. Every result that passes the first test is kept, with every number b of whole 3-cycles that makes it a string of 5,905 or 5,904 (value K, T = K - b, b of the same remainder as K on division by 5), and a main path of value 25 with loops alone gives 5,903.

The seeds were split into 32 lists of 870 or 871 (list N holds seeds N, N + 32, ... of `seeds.jsonl.gz`): 1,540,933,702 steps, 1,342,818 lines. Each list leaves out only its own seeds, so a result can be a seed of another list; the cases below are counted once over all lists (a main path and its mirror image as one) and the seeds among them are counted apart.

| kind | cases | of them seeds |
|---|---:|---:|
| 5,904 with loops (K = 20) and with whole 3-cycles (K = 21 to 25) | 1,157 | 0 |
| 5,903 with loops (K = 25) | 14 | 0 |
| 5,905 with loops alone (K = 15) | 928,955 | 2,903 |
| 5,905 with whole 3-cycles (K = 16 to 25) | 309,087 | 0 |

## 2 Results

**5,904 and 5,903.** The finisher of #126 (loops and whole 3-cycles, SAT, 30 or 60 seconds) proves all 1,157 cases of 5,904 dead: K = 20 with loops 378, K = 21 with one 3-cycle 732, K = 22, 23 and 25 with 2, 3 and 5 3-cycles 16, 17 and 14 (44 to 79 rows). The 14 main paths of value 25 (62 to 72 rows) have no finish with loops either.

**5,905 with loops alone.** Our exact search (`settle`, 1,000 steps) first, then the SAT finisher for 30 seconds on what it left open:

| rows | main paths | dead in our search | dead in the SAT finisher or another list | work | no verdict |
|---|---:|---:|---:|---:|---:|
| 29 to 36 | 650 | 74 | 102 | 0 | 474 |
| 37 to 40 | 4,343 | 1,122 | 3,197 | 0 | 24 |
| 41 to 50 | 110,808 | 99,046 | 11,762 | 0 | 0 |
| 51 to 60 | 410,480 | 408,600 | 1,880 | 0 | 0 |
| 61 to 70 | 345,863 | 345,798 | 62 | 3 | 0 |
| 71 to 83 | 56,811 | 56,794 | 8 | 9 | 0 |
| all | 928,955 | 911,434 | 17,011 | 12 | 498 |

The 12 that work are the control: each is one of the 91 known main paths of 5,905 (`data/never_hop/known_5905_paths.jsonl`), the 70-row palindrome with its end `6666446664` replaced, e.g. by `66664[312]6`. Our exact search capped at 1,000 steps left them open; the SAT finisher finished each in a second. The 70-row palindrome has 120 neighbours that pass the first test, and these 12 are exactly the known main paths among them. The 91 known main paths are the 13 ends of the record's palindromes taken in pairs (91 = 13 x 14 / 2): the 12 found are those with the plain end of the 70-row palindrome on one side, the 70-row palindrome itself is a seed, and the other 78 have a special end on both sides, so they are not one stretch away from any seed.

**The short ones.** Of the 3,797 main paths of 29 to 40 rows that our exact search left open, the SAT finisher proves 2,670 dead (it was run with 30 seconds a case on the 2,695 of 37 to 40 rows; 25 stay open), 621 more are dead in the lists of [#109](every_path.md), with the later passes of its section 7, and 8 more in the palindrome lists of #102. The other 498 have no verdict for any finish: the 474 of 29 to 36 rows, where the SAT finisher was not run because a case there takes minutes or does not end (section 7 of [every path](every_path.md)), and 24 of 37 to 40 rows. With each symbol barred from hopping in turn (SAT, 20 seconds a case, one of each pair of symbols that the mirror renaming swaps on a palindrome) the pass on the 3,229 that had no verdict when it started gives 22,475 cases, 22,474 dead. So 497 of the 498 have no finish in which a symbol never hops, and `6664666446664664666466466646666` (31 rows) has an open case with symbol 2 barred.

**5,905 with whole 3-cycles.** The finisher of #126 (loops and exactly b whole 3-cycles, SAT, 30 seconds a case, longest main paths first) on all 309,087 cases (b = 1: 237,743, b = 2: 56,860, b = 3: 10,890, b = 4: 2,437, b = 5: 378, b = 6: 732, b = 7: 16, b = 8: 17, b = 10: 14): 309,073 dead, 9 more that #126 had already proved dead with more time (the same main path and b), and 5 open: `6664666466646646662666466466646666` (34 rows, value 16, b = 1); `6666466466646646662666466466646666` (34 rows, value 16, b = 1); `66664666446664664666466466646666` (32 rows, value 16, b = 1); `666646646664664666466466646666` (30 rows, value 16, b = 1); `664666466646646662666466466646646666` (36 rows, value 16, b = 1).

## 3 What this says

- Making a palindrome of the record's make asymmetric in one stretch of up to 8 rows, with rows of 5 and every three-letter join allowed, gives no new 5,905 and no 5,904 at any length up to 83 rows. Among nearly a million such main paths only the record's own come back.
- At 41 rows and more every case is decided, at 37 to 40 rows all but 24. Below that the lists meet the wall of [#126](mixed_finish.md) and [#109](every_path.md): the SAT finisher decides few short main paths for any finish, but with one symbol barred it decides almost all at once.

## 4 Limits

- One stretch of at most 8 rows replaced by at most 9; the seeds are the palindromes of value 15 of the pure list (not the palindromes with special ends, rows of 5 or other four-letter joins of #102).
- The short main paths: see above. For 497 of the 498 without a verdict only finishes in which every symbol hops are left; the 498th has an open case with a symbol barred.
- "Dead" is a proof that no set of whole 2-cycles (with the stated number of whole 3-cycles) finishes the main path. Closed chains of rows hung on the main path are not covered.

## 5 Files and commands

- `data/near_palindromes/seeds.jsonl.gz`: the 27,845 seeds in the order used (list N = lines N, N + 32, ...).
- `counts.json`: settings, the 32 lists (seeds, steps, lines, seconds), the numbers above, the control, and a SHA-256 of the sorted 928,955 texts of value 15.
- `cases_5904.jsonl.gz`, `cases_5903.jsonl.gz`: every case with its verdict.
- `value15_left_open_by_settle.jsonl.gz`: the 17,521 main paths of value 15 that our exact search left open, with the verdicts of the SAT finisher (`sat`), of #109 (`issue_109`), of the palindrome lists (`palindrome_lists`), of the barred runs (`barred`, symbol counted from 1) and the result. The 911,434 others are dead in our exact search and are not stored; they can be listed again.
- `value15_works.jsonl`: the 12 that work. `cases_3cycles_not_dead.jsonl`: the 14 cases of whole 3-cycles not proved dead here, with the result (`dead (#126)` or `open`).

```
python experiments/mixed_finish/neighbours.py seeds.jsonl n15_pN.jsonl 15 8 9 N 32       # N = 0 ... 31
python experiments/long_palindromes/decide.py s15.jsonl 4 1000 30 t15.jsonl               # loops alone, value 15
python experiments/mixed_finish/mixed_run.py decide d3.jsonl 4 30 t3.jsonl                # with whole 3-cycles
python experiments/sat_finish/sat_bars.py short_open.jsonl bars.jsonl 20 4                # one symbol barred
```
(`t15.jsonl`, `t3.jsonl`: the lines of the 32 lists, one of each mirror pair, split by T and b. The runs here went through the longest main paths first; `decide.py` takes the shortest first, which only changes the order.)
