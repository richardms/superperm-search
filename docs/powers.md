# Main paths that walk the same unit of rows twice or more

Work for [issue #105](https://github.com/richardms/superperm-search/issues/105), 25 December 2026.

Two previous searches near the record's length listed symmetric main paths, palindromes ([#94](https://github.com/richardms/superperm-search/issues/94), [#102](https://github.com/richardms/superperm-search/issues/102)) and closed chains with a turn ([#48](https://github.com/richardms/superperm-search/issues/48), [#103](https://github.com/richardms/superperm-search/issues/103)). Both make a long main path out of one piece of half its length. There is one more way to do that, and it asks for no symmetry: **walk the same unit of rows again.** The text of the main path is a unit U, a join J, and the same rows and joins once more from wherever J leads: U J U, a square. With more copies it is U J U J' U and so on, and the joins between the copies may differ.

An earlier search of this project had the same idea for short units. On 11 December it listed stretches of at least 57 rows cut from a repeated unit of up to 24 rows (any unit) or up to 34 rows (mirror-symmetric units only), with the joins 321 and [4321] throughout: 20,440 main paths, none with a finish (`experiments/periodic/` in the project files, `results/SUMMARY.md` there; not in this repository). This note adds what that search names as not covered: units of 25 to 37 rows, which give nearly all squares of the record's length, and other joins between the copies.

In short:

- **No square in the lists below can be finished.** With units of up to 37 rows (rows of 6, 4, 3, joins 321 and [4321] inside the unit, any of the 28 joins of three or four letters between the two copies) there are 617,597 squares of value 15 and more, up to 74 rows. 4,010 pass the first test and every one of them is proved dead.
- **With rows of 5 it is the same**: units of up to 34 rows, 239,781 squares up to 68 rows, 4,405 pass the first test, all dead.
- **With every join of three letters in the unit too**: units of up to 28 rows, 23,629 squares up to 56 rows, 3,739 pass the first test, all dead.
- **Three and more copies** (3 to 25 copies, rows of 2 to 6, up to 75 rows with the join limits in section 3.4): 234 main paths pass the first test, all dead. All but one are closed chains of issue 48, cut open, and the last one is a palindrome of issue 102.
- **5,904 and 5,903 on paper.** The first list holds 24,972 squares of value 20 and 240 of value 25. 244 and 2 of them pass the first test, more than in any list before, and the exact finisher needs at most 8 steps to prove each one dead. Units walked five times give 114 main paths of value 20; 84 pass the first test and are dead within 5 steps.
- **A square is mostly a closed chain in disguise.** The second copy is the first one with the symbols renamed. In 16,837 of the 24,272 squares through 60 rows in section 3.1 (69%) that renaming is its own inverse, and then the square is a closed chain with a half turn (issue 103), cut at one of its joins. The first test passes 8.9% of those and 1.4% to 4.1% of the others. Of the 4,010 squares that pass through 74 rows in that list, 3,657 are of that kind, among them every one of value 20 and 25, and 17 more are palindromes. So the list adds 336 main paths that pass the first test and are neither. All are dead.

Words as in `docs/long_palindromes.md`: a row is 1 to 6 consecutive 1-cycles of one 2-cycle, the value of a main path is its 1-cycles less 5 x (rows + letters of joins beyond three), a main path of value V with a finish is a string of 5908 - V / 5 letters, and the first test asks that every 1-cycle off the main path lies in a whole 2-cycle with at most one 1-cycle on it.

## 1. The family

A unit of M rows is walked from a fixed permutation. After its last row comes a join, the *connector*, and then the same rows and joins again. The second copy lies on other 1-cycles: it is the first copy under the renaming of the seven symbols that takes the first permutation of the unit to the permutation the connector leads to. The main path is valid if the copies never meet a 1-cycle twice.

- **Value.** With R copies of a unit of value u the main path has value R x u less 5 for every letter of a connector beyond three. A square of value 15 is a unit of value 10 with a connector of four letters; a unit of value 10 with a connector of three letters gives value 20, a unit of value 15 with a connector of four letters gives value 25.
- **Closed chains are a special case.** If every connector is the same join and the renaming has order R, the R-th copy is followed by the first one again: the main path is a closed chain with a turn, cut open at one join. A finish depends only on the set of 1-cycles on the main path, so a proof for the chain is a proof for the main path.
- **Cuts of a half-turn chain.** Cutting at a join leaves two copies of the same unit with one connector. Each cut must still satisfy the value, row and join limits of the chosen list. In particular, cutting at a three-letter join leaves the chain value unchanged, while cutting at a four-letter join adds 5.
- Four copies with one join throughout are also two copies of a unit twice as long. Apart from such cases the lists for different numbers of copies hold different main paths.

## 2. The lister (`experiments/powers/powers.py`)

A depth-first search over the units, compiled with numba, about 10 million steps a second on one core:

- The unit is grown row by row from one fixed permutation; a branch is left when even rows of 6 on every row that is left could not bring the main path to the least value asked for.
- For every unit that can reach that value, a second depth-first search runs over the connectors. The 1-cycles of a copy are the unit's 1-cycles under the renaming, read from a table (5,040 renamings x 720 1-cycles), so a copy costs one pass over the unit and no walk.
- The first test is inside, as in `experiments/long_palindromes/lister.py`.
- The search is cut into parts at row 8 of the unit.

Checks (`tests/test_powers.py`):

- In four settings (two copies with the record's rows and joins; two copies with rows of 5 and other joins; three copies with every join of three letters between them; four copies) the lister gives exactly the main paths and values of a plain enumeration: every unit text, every choice of connectors, laid by `superperm.routes.lay`. The parts together give the whole list.
- A main path that fails the first test is dead for the exact finisher `settle`.
- All 1,617 main paths of value 15 and more that issue 103 got by cutting closed chains are among the squares of 3.1. That list came from another program (`experiments/long_rings/rings.py`) with another rule for what to follow.
- The stored lists are made again at their short end (squares up to 46 rows, five copies of the record's make).

## 3. Results

### 3.1 Squares: rows of 6, 4, 3, joins 321 and [4321] in the unit, any join between the copies

Units of up to 37 rows: 88,108,802,903 steps, 145 minutes of one core.

| rows | value | squares | pass the first test | proved dead | can be finished |
|---|---:|---:|---:|---:|---:|
| 36 to 54 | 15 | 5,299 | 857 | 857 | 0 |
| 36 to 54 | 20 | 2 | 0 | 0 | 0 |
| 56 to 64 | 15 | 55,757 | 1,701 | 1,701 | 0 |
| 56 to 64 | 20 | 3,428 | 2 | 2 | 0 |
| 56 to 64 | 25 | 14 | 0 | 0 | 0 |
| 66 to 74 | 15 | 531,329 | 1,206 | 1,206 | 0 |
| 66 to 74 | 20 | 21,542 | 242 | 242 | 0 |
| 66 to 74 | 25 | 226 | 2 | 2 | 0 |
| all | | 617,597 | 4,010 | 4,010 | 0 |

How they were proved dead: 2,888 by `settle` (median 2 steps, 99% within 1,650, six needed more than 100,000 and the most was 519,151); two of 36 rows by the SAT finisher after `settle` had stopped at a million steps (`666646664664666466[4231]666646664664666466` and its mirror image, 77 seconds); 1,120 are main paths that issues 48, 82, 102 or 103 had proved dead already (`source` in the data file).

The joins between the two copies of the squares that pass the first test:

| value | join between the copies | squares that pass |
|---:|---|---:|
| 15 | [4321] | 2,098 |
| 15 | [4231] | 496 |
| 15 | [2431], [3241] | 410 each |
| 15 | [4312] | 274 |
| 15 | [4132], [4213] | 23 each |
| 15 | [1432], [3214], [3421] | 10 each |
| 20 | 321 | 242 |
| 20 | 312 | 2 |
| 25 | [4321] | 2 |

**The renaming from the first copy to the second.** Its order as a permutation of the seven symbols, for all squares of up to 60 rows (24,272; a run that keeps the ones failing the first test too) and for the squares of the whole list that pass:

| order of the renaming | squares up to 60 rows | of them pass | share | pass in the whole list |
|---:|---:|---:|---:|---:|
| 2 | 16,837 | 1,502 | 8.9% | 3,657 |
| 3 | 290 | 4 | 1.4% | 4 |
| 4 | 2,043 | 76 | 3.7% | 114 |
| 5 | 818 | 20 | 2.4% | 22 |
| 6 | 4,270 | 174 | 4.1% | 213 |
| 10 | 14 | 0 | 0% | 0 |

Orders 7 and 12 occur in neither the full list through 60 rows nor the passes through 74 rows. The table gives no orders for paths above 60 rows that failed the first test. With order 2 the square is a closed chain with a half turn, cut at a join. Of the 353 squares of another order that pass, 17 are their own mirror image. All 246 squares of value 20 and 25 that pass the first test have order 2. 244 are the cuts of the seven closed chains of value 20 that issue 103 found and proved dead (four chains up to mirror image, of 68 and 74 rows; a cut at an ordinary join has value 20, a cut at a [4321] value 25). The other two are a chain of 58 rows whose two halves are joined by 312, and its mirror image.

### 3.2 Squares with rows of 5

Rows of 6, 5, 4, 3 in the unit, joins 321 and [4321] inside, any join between the copies, units of up to 34 rows: 26,300,759,470 steps, 38 minutes of one core.

| rows | value | squares | pass the first test | proved dead | can be finished |
|---|---:|---:|---:|---:|---:|
| 36 to 54 | 15 | 7,529 | 1,071 | 1,071 | 0 |
| 36 to 54 | 20 | 2 | 0 | 0 | 0 |
| 56 to 64 | 15 | 84,375 | 2,263 | 2,263 | 0 |
| 56 to 64 | 20 | 3,432 | 4 | 4 | 0 |
| 56 to 64 | 25 | 14 | 0 | 0 | 0 |
| 66 to 68 | 15 | 136,638 | 897 | 897 | 0 |
| 66 to 68 | 20 | 7,760 | 170 | 170 | 0 |
| 66 to 68 | 25 | 31 | 0 | 0 | 0 |
| all | | 239,781 | 4,405 | 4,405 | 0 |

3,411 of the 4,405 are in the list of 3.1; 994 have a row of 5. Two of 38 rows (`5664666466466646666[4321]5664666466466646666` and its mirror image) needed the SAT finisher.

### 3.3 Squares with every join of three letters in the unit

Rows of 6, 4, 3, the joins 321, 312, 231, [132], [213] and [4321] inside the unit, any join between the copies, units of up to 28 rows: 16,055,876,380 steps, 58 minutes of one core.

| rows | value | squares | pass the first test | proved dead | can be finished |
|---|---:|---:|---:|---:|---:|
| 36 to 44 | 15 | 287 | 115 | 115 | 0 |
| 46 to 50 | 15 | 3,204 | 831 | 831 | 0 |
| 52 to 56 | 15 | 20,024 | 2,793 | 2,793 | 0 |
| 52 to 56 | 20 | 114 | 0 | 0 | 0 |
| all | | 23,629 | 3,739 | 3,739 | 0 |

1,041 of the 3,739 are in the list of 3.1; 2,698 have one of the other joins of three letters in the unit. Six needed the SAT finisher (36, 38 and 50 rows). This list stops at 56 rows because the search grows three times with every row of the unit; the record's other joins sit in its ends, and a square would have them at the ends of both copies.

### 3.4 Three and more copies

Every join of three or four letters in the unit and between the copies, rows of 6, 5, 4, 3, 2, units of up to 75 / R rows for R copies (so up to 75 rows), except three copies:

| copies | units up to | rows and joins in the unit | steps | main paths | of value 20 | pass the first test | of value 20 |
|---:|---:|---|---:|---:|---:|---:|---:|
| 3 | 25 rows | rows of 6 to 2, joins 321 and [4321] | 503,500,533 | 4,268 | 390 | 94 | 0 |
| 3 | 19 rows | rows of 2 to 6, all 28 joins | 301,201,467 | 292 | 0 | 94 | 0 |
| 4 | 18 rows | rows of 2 to 6, all 28 joins | 298,788,983 | 14 | 0 | 0 | 0 |
| 5 | 15 rows | rows of 2 to 6, all 28 joins | 23,298,123 | 434 | 114 | 140 | 84 |
| 6 to 25 | 12 to 3 rows | rows of 2 to 6, all 28 joins | 579,510 | 0 | 0 | 0 | 0 |

The two lists for three copies hold the same 94 main paths that pass (33, 45 and 57 rows). Together 234 different main paths pass the first test. 233 of them have one join between all their copies and a renaming whose order is the number of copies: each is a closed chain with a third or a fifth of a turn, cut at a join, and issue 48 has proved every one of those chains dead for any finish. `settle` by itself proves 132 of the 139 with five copies dead (at most 5 steps for those of value 20). The last one is `666646666` five times with [4321] between the copies, 45 rows: its renaming has order 6, it is its own mirror image, and issue 102 has it as a dead palindrome.

All 234 passes in section 3.4 have one of these symmetries.

## 4. What this says

- These lists test exact repeats. They do not exhaust all rules for constructing a path from half its text. At 62 to 74 rows, [the palindrome lists](long_palindromes.md) have one finishable path in the first list and 13 including the wider ends. Fourteen shorter value-15 palindromes remain open for an asymmetric finish.
- In section 3.1, 336 passes have neither a half turn nor palindrome symmetry. The high proportion with symmetry is an observation about this list. It gives no rule for discarding other paths.
- At value 20 (5,904 letters with a finish), 244 squares in section 3.1 and 84 five-copy paths in section 3.4 pass the first test. Section 3.2 adds two distinct 60-row squares with a row of 5, joined by [213] and [132]. Section 3.3 adds none. That gives **330 distinct value-20 passes** across the four lists, all dead.

## 5. Limits

- The unit's rows and joins are the ones named with each list. Squares whose unit has a join of four letters other than [4321], or a row of 2, are not listed; with the other joins of three letters the squares stop at 56 rows, with rows of 5 at 68; three copies with every join stop at 57 rows.
- Only whole copies. A main path that walks the unit two and a half times, or has extra rows before the first copy or after the last, is not on these lists (the record's own middle has a stretch of that kind: `666646646666[4321]` twice, with 6666 before and after). For units of up to 24 rows the search of 11 December has those broken copies, from 57 rows up; for longer units nobody has listed them.
- 26 and more copies (units of one or two rows) were not listed.
- Finishes are sets of whole 2-cycles, as in all published strings of 5,905.

## 6. Files and commands

- `experiments/powers/powers.py` (the lister), `stored.py` (proofs that earlier issues already have), `gather.py` (several small lists into one table). Deciding and collecting: `experiments/long_palindromes/decide.py` and `collect.py`.
- `data/powers/counts_squares.json`, `verdicts_squares.jsonl.gz` (3.1), `counts_squares_rows_of_5.json`, `verdicts_squares_rows_of_5.jsonl.gz` (3.2), `counts_squares_three_letter_joins.json`, `verdicts_squares_three_letter_joins.jsonl.gz` (3.3), `counts_three_and_more_copies.json`, `verdicts_three_and_more_copies.jsonl.gz` (3.4). A verdict line has the unit, the number of copies, the joins between them, the main path, rows, value, result, tool and steps.
- `tests/test_powers.py`.

```
cd experiments/powers
for p in 0 1 2 3; do python powers.py 2 37 15 321,4321 643 all4 sq_p$p.jsonl $p 4 & done; wait   # 40 minutes on 4 cores
python stored.py stored.jsonl todo.jsonl sq_p*.jsonl
python ../long_palindromes/decide.py decided.jsonl 4 1e6 200 todo.jsonl
python ../long_palindromes/collect.py squares ../../data/powers decided.jsonl,stored.jsonl sq_p0.jsonl sq_p1.jsonl sq_p2.jsonl sq_p3.jsonl
python powers.py 5 15 15 all4 65432 all4 five.jsonl                                              # five copies, rows of 2 to 6 and all 28 joins
```

Needs numba; `decide.py` needs PySAT only when it is given seconds for the SAT finisher.
