# Closed chains of the record's kind with a half-turn symmetry, 50 to 74 rows

Work for [issue #103](https://github.com/richardms/superperm-search/issues/103), 25 December 2026.

A main path can be symmetric in two ways. Read backwards it can be a renaming of itself: a palindrome. Those of the record's kind are listed up to 75 rows in `docs/long_palindromes.md`. Or it can be a closed chain of rows that a renaming of the symbols turns by a part of its length: a unit of M rows walked K times, each time with the symbols renamed once more. Cut open at one of its joins such a chain is a main path, and the renaming maps its set of 1-cycles to itself.

[Issue 48](https://github.com/richardms/superperm-search/issues/48) listed every such chain whose unit has at most 24 rows, with all joins: 48 rows for a half turn (K = 2), 72 for a third turn, 96 for a quarter turn. The known main paths of 5,905 have 62 to 74 rows. This note lists the half-turn chains of the record's kind up to 74 rows and the third-turn chains at 75 rows, and tests every one.

In short:

- **No half-turn chain of the record's kind can be finished.** With rows of 6, 4, 3 and the joins 321 and [4321] there are 381,841 closed chains with a half turn, a value of 10 or more and at most 74 rows (counting a chain and its mirror image as two). 3,792 pass the first test, and every one is proved dead: 315 by issue 48 and the SAT finisher (up to 48 rows), 3,477 by `settle` here (50 to 74 rows), nearly all within a few steps.
- Of the 3,792, 1,610 have a [4321] join and would be main paths of 5,905 when cut there; 2,175 would be main paths of 5,906; 7 have value 20 or 25.
- **No third-turn chain of 75 rows passes the first test** (40 chains). With issue 48 that closes the third turn up to 75 rows.
- As with the palindromes, the first test decides the long chains: at 74 rows 156 of 185,673 pass it.

Words as in `docs/long_palindromes.md`. The value of a closed chain counts every join, the closing one too. Cut open at a join of L letters, the chain is a main path of the chain's value plus 5 x (L - 3). So a closed chain of value 10 with a [4321] join is a main path of value 15, a string of 5,905; without one it is a main path of value 10, a string of 5,906.

## 1. The lister (`rings.py`)

It is the search of `experiments/sym_chains/chains.py`, for a chosen set of rows and joins and with the first test inside:

- A unit is walked row by row from one fixed permutation. The renaming g that takes the first permutation to the permutation the unit ends on is read off at every step. If g has order K and the K copies of the unit never meet a 1-cycle twice, the unit walked K times is a closed chain that g maps to itself.
- A closed chain can be walked from any of its rows. A row adds at most 1 to the value, so there is a start from which every partial sum of the unit's value is at least 1 (start after the last lowest point). Only such units are followed. Of the starts of one chain that qualify, only the first in dictionary order is written, so every chain is listed once (and its mirror image once).
- A unit is counted if its value is a multiple of 5 and at least the value asked for. A chain is written if it passes the first test: every 1-cycle off the chain lies in a whole 2-cycle that has at most one 1-cycle on the chain.
- The search can be cut into parts (at row 12 of the unit) that run side by side.

It walks about 13 million rows a second on one core. With rows of 6, 4, 3 and the joins 321 and [4321] the search doubles with every row of the unit.

Checks (`tests/test_long_rings.py`): in four settings the lister gives exactly the chains of issue 48's stored list (`data/sym_chains/chains_all4_m24.jsonl.gz`), up to the row a chain is walked from and up to mirror image, with the same result of the first test, the same rows and the same value: half turn with units of up to 24 rows (314 chains), third turn (15) and quarter turn (5) with the record's rows and joins, and half turn with rows of 5 and the joins [4312] and 312 added (31 chains with units of up to 20 rows). Each chain cut open is laid as a main path and has the value the lister gives.

## 2. Deciding a chain

Chains whose unit has at most 24 rows are in issue 48's list and have their verdict there (`from_issue_48.py`; the two chains that issue 48 left open were proved dead by the SAT finisher of issue 82). Every other chain that passes the first test is cut open at a join of the most letters and goes to `settle` as a main path (`experiments/long_palindromes/decide.py`). A finish depends only on the set of 1-cycles, so where the chain is cut does not matter for the verdict.

## 3. Results

### 3.1 Half turn: rows of 6, 4, 3 and the joins 321, [4321]

Units of up to 37 rows, unit value 5 and more: 32,120,167,327 steps of the search, 39 minutes of one core. A chain and its mirror image are both in the list.

| rows | value of the chain | closed chains | pass the first test | of these with a [4321] join | proved dead | can be finished |
|---|---:|---:|---:|---:|---:|---:|
| 32 to 48 | 10 | 618 | 315 | 94 | 315 | 0 |
| 50 to 60 | 10 | 14,959 | 1,710 | 677 | 1,710 | 0 |
| 50 to 60 | 20 | 24 | 0 | 0 | 0 | 0 |
| 62 to 74 | 10 | 365,595 | 1,760 | 839 | 1,760 | 0 |
| 62 to 74 | 20 | 645 | 7 | 2 | 7 | 0 |
| all | | 381,841 | 3,792 | 1,612 | 3,792 | 0 |

Chains with a half turn exist from 32 rows on. A chain of value 10 with a [4321] join, cut there, is a main path of value 15 (a string of 5,905); the others of value 10 are main paths of value 10 (5,906); a chain of value 20 is a main path of value 20 or 25.

The 618 chains of up to 48 rows are the ones of issue 48's list (314 up to mirror image). 315 of them pass the first test: 312 have their proof in issue 48's files, three (the two chains that issue 48 left open, one of them with its mirror image) in the SAT finisher's file of issue 82. The 3,477 chains of 50 to 74 rows went to `settle`: the median is 2 steps, 99% need at most 272, the most is 43,051. None is left open.

### 3.2 Third turn at 75 rows

Units of up to 25 rows, unit value 5 and more (8,430,637 steps). Third-turn chains of this kind exist only with units of 11, 15, 19, 23 and 25 rows.

| rows | value of the chain | closed chains | pass the first test | of these with a [4321] join | proved dead | can be finished |
|---|---:|---:|---:|---:|---:|---:|
| 33 to 69 | 15 | 28 | 4 | 0 | 4 | 0 |
| 75 to 75 | 15 | 40 | 0 | 0 | 0 | 0 |
| all | | 68 | 4 | 0 | 4 | 0 |

The four that pass the first test (33 and 45 rows) are in issue 48's list and dead. A third-turn chain of value 15 is a main path of value 15 wherever it is cut.

## 4. What this says

- A main path can be symmetric as a palindrome or as a closed chain with a turn. For the record's rows and joins both kinds are now listed in full at the lengths where the known main paths of 5,905 live (62 to 74 rows), and the only symmetric main paths that can be finished are the 13 known palindromes. There is no second family of 5,905 with a symmetry of the main path and this make.
- The share that passes the first test falls with the length as it does for the palindromes (50 to 60 rows: 11%; 62 to 74 rows: 0.5%; 74 rows: 0.08%), and what passes dies at once in `settle`. Nothing here comes close to a finish: none of the 3,477 new chains needed more than 43,051 steps.
- A chain with a half turn has a renaming that moves every 1-cycle, so a finish with the same symmetry could have been searched on a problem of half the size (`experiments/group_finish`). It was not needed: `settle` left nothing open.

## 5. Limits

- Only closed chains that a renaming turns by half (and at 75 rows by a third of) their length.
- Only rows of 6, 4, 3 and the joins 321 and [4321]. Issue 48 has all joins, but only up to units of 24 rows.
- Finishes are sets of whole 2-cycles.

## 6. Files and commands

- `experiments/long_rings/rings.py`, `from_issue_48.py`; deciding and collecting with `experiments/long_palindromes/decide.py` and `collect.py`.
- `data/long_rings/counts_*.json` and `verdicts_*.jsonl.gz`, as in `data/long_palindromes/`; each line also has the unit, the order of the renaming and the value of the closed chain.
- `tests/test_long_rings.py`.

```
cd experiments/long_rings
for p in $(seq 0 15); do python rings.py 2 37 5 321,4321 643 ring2_p$p.jsonl $p 16; done      # 35 minutes of one core in all
python from_issue_48.py known.jsonl ring2_p*.jsonl
python ../long_palindromes/decide.py decided.jsonl 4 1e7 0 ring2_p*.jsonl
python ../long_palindromes/collect.py half_turn ../../data/long_rings known.jsonl,decided.jsonl ring2_p*.jsonl
```
