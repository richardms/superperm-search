# Closed chains of rows in place of loops

Issue [#112](https://github.com/richardms/superperm-search/issues/112). Tools in `experiments/chain_parts/`, data in `data/chain_parts/`, tests in `tests/test_chain_parts.py`.

Every string we had stored is a main path with whole 2-cycles (loops) hung on it. This note is about finishes in which some of the loops are replaced by a larger closed part: a closed chain of rows.

## In short

- **Four new strings of 5,906 that are not a main path with loops.** Each is a palindromic main path of value 12 with a mirror pair of whole 3-cycles in place of two loops, and loops for the rest (section 2). In two of them the 3-cycles share a 1-cycle with the main path; in the other two they share nothing with it and are tied on by loops only. Read back without the tools that built them, each has two excursions over 29 1-cycles; in the census of 12 Dec every hung part of every stored string covered five.
- **The accounting is simple.** A closed chain of value V in place of a loop changes the total by V − 6 (section 1). A whole 3-cycle costs 1, the 16-row chain `4666`×4 gains 2. So main paths whose value is no multiple of 5 become usable: 12 − 1 − 1 = 10 is a string of 5,906.
- **No 5,905 or 5,904 found in these runs.** The floating 3-cycle test at 5,905 leaves 46 cases open. Symmetry-restricted failures alone do not exclude asymmetric finishes. Section 3 gives the bounds for each search, including palindromes to 61 rows with one chain or with one or two mirror pairs of 3-cycles (to 49 rows for pairs of the 16-row chain), every main path of value 13 to 32 rows and of value 16 to 36 rows with one touching chain, two 16-row chains without a main path, and half-turn rings as the centre.
- **A lesson about the mirror search.** On short main paths it needs 1e5 to 2e7 steps to find a finish. The first passes here stopped at 5e5 steps and found nothing, even at the easy levels; "open" after a short pass says nothing.

## 1 The parts and the accounting

A *closed chain* is a walk of rows and joins that comes back to the permutation it started from. Hung in place of a loop it behaves like one: where it is entered, one step inside a 1-cycle is replaced by the walk around the chain. Its value V is its number of 1-cycles minus 5 for every row and 5 more for every four-letter join, as for a main path (every row of a closed chain ends in a join). A loop is the closed chain without a join: six 1-cycles, V = 6. So replacing a loop by a closed chain of value V changes the total by V − 6:

    T = value of the main path + sum over the chains of (V − 6),      length = 5908 − T / 5.

T must be a multiple of 5 (the count of 1-cycles left for the loops must be a multiple of 5).

Two chains are used here. Both come out of the census of 12 Dec: up to 14 rows the whole 3-cycle is the only closed chain that costs 1 or less, and up to 20 rows the 16-row chain is the only one that costs nothing or gains.

| chain | rows | 1-cycles | V | V − 6 | placements |
|---|---|---|---|---|---|
| whole 3-cycle `66666` | 5 | 30 | 5 | −1 | 1,008 walks on 504 sets of 1-cycles |
| `4666`×4 = `4666466646664666` | 16 | 88 | 8 | +2 | 1,260 |

A 3-cycle's 30 1-cycles carry two walks `66666` with different rows (two ways to cut the 30 1-cycles into five whole 2-cycles). Both are tried everywhere, and the mirror image of a walk is found by its rows, not by its 1-cycles.

A chain sits beside the rest in one of two ways.

- **Touching**: it shares exactly one 1-cycle with the main path and leaves that 1-cycle from another permutation than the main path does. Chain and main path are then one connected part.
- **Floating**: it shares nothing with the main path (or with another chain). It is then tied on by a loop, as every 1-cycle off the main path is. For the finish a floating chain is *one vertex*: exactly one loop brings it, that loop holds exactly one of its 1-cycles, and other loops that hold one of its 1-cycles hang on it. So the finish problem is the usual one (choose loops that form a tree on the vertices) with the chain's 1-cycles drawn into one vertex, and the existing finishers (`settle`, the mirror-pair search, the SAT finisher) work unchanged. A loop that would hold two 1-cycles of one vertex is left out. With F floating chains the loops number (1-cycles off the structure + F) / 5.

Checked at n = 6 (`tests/test_chain_parts.py`): the main path `5` with the closed chain `5555` floating beside it gives strings of 873, the record length there.

**Mirror pairs.** For a palindrome the mirror map (reversal with a renaming) sends the main path to itself and has no fixed 1-cycle. A chain and its mirror image that do not meet are hung together, and the finish is searched among the sets of loops that the mirror map sends to themselves, as in the [mirror finisher](mirror_finish.md): vertices are pairs of 1-cycles, a floating pair of chains is one more vertex, a choice stands for a loop and its image. `parts.pair_problem` builds this; the search is `mirror.search_pairs`, optionally with one or two symbols barred from hopping as the mirror finisher does.

Two facts limit what symmetric finishes can exist (both used to drop cases without a search):

- A symmetry of order two without a fixed 1-cycle that keeps two separate parts in place (two chains, or a chain and the main path) allows no finish that it maps to itself. In such a finish the string of loops that ties the two parts together would be kept in place loop by loop; its first loop holds exactly one 1-cycle of the first part, and that 1-cycle would then be kept.
- A symmetry that swaps two chains, with no main path between them, needs a *centre loop* that it keeps: the middle of the string of loops between the two chains, a loop whose six 1-cycles are three swapped pairs. `two_chains.py` tries every centre.

## 2 The four strings

All four are a palindrome of value 12 with a mirror pair of whole 3-cycles and loops in mirror pairs: T = 12 − 1 − 1 = 10, length 5,906. They are in `data/chain_parts/strings.jsonl` with the main path, the two walks of the 3-cycles (the permutation each starts from), the loops and the string.

| | structure A | structure B |
|---|---|---|
| main path | `66664666466466646666` (20 rows, 112 1-cycles) | `666646646664466646646666` (24 rows, 132 1-cycles) |
| the two 3-cycles | touching: each shares one 1-cycle with the main path | floating: tied on by loops only |
| loops | 110 | 106 |
| strings | 2 | 2 |
| found by the mirror-pair search | with symbol 5 barred from hopping, 164,912 steps | with no symbol barred, 16,810,822 steps |

Within each structure the two stored strings use **the same loops**. Only the walks of the two 3-cycles change. Choosing the walks independently gives four valid strings per structure. The two stored strings are mirror-symmetric up to renaming. The other two reverse into one another after renaming, giving one more canonical string per structure.

The test below checks the mixed choices without changing the archive. The canonical SHA-256 prefixes are `0dbd2a415b0afe46` for A and `44ac546bd0164dce` for B. A also occurs in [#113](https://github.com/richardms/superperm-search/pull/113). Its 24-row example uses the same two supports as B but replaces eight loops, so its three canonical strings are distinct from B’s.

Checks (`tests/test_chain_parts.py` repeats the first four):

- every string passes `superperm.evaluator.is_superpermutation` at length 5,906;
- `parts.build` makes the same string again from the stored main path, walks and loops;
- `read_back.py` reads a string without any of these tools: an excursion leaves a permutation by a step that is not its plain rotation and comes back at that rotation. Structure A reads as a main line of 112 1-cycles, 110 excursions over five 1-cycles and 2 excursions over 29; structure B as 132, 106 and 2. In B the two large excursions sit four levels deep (main line, loop, loop, loop, 3-cycle);
- the search of structure A is repeated in the tests and gives the stored loops after the same 164,912 steps;
- none of the four is among the stored strings (5,248 canonical strings at the time). By the measure of [the census](structure_census.md) (walked 2-cycles not shared with the nearest stored string, under the best renaming and direction) the strings of A are 58 and 52 from the nearest of the 528 stored strings of 5,906 and those of B 56 and 62; A and B are 78 to 86 apart; the two strings of one structure are 10 apart.

The main path of structure A is as short as a main path of value 12 can be: 12 is the largest value that 20 rows can have ([every main path](every_path.md), section 2).

## 3 What was searched

Rows 6/4/3 and joins 321 and [4321] throughout. "First test": every 1-cycle off the structure lies in a loop that is not barred by an exit of the structure and holds at most one 1-cycle of every part. "Dead" is a proof by exhaustion (the search of `settle`, the mirror-pair search, or the SAT finisher). Levels: T = 10 is 5,906, T = 15 is 5,905, T = 20 is 5,904.

### 3.1 One chain, any finish

| main paths | chain | level | placements | pass the first test | outcome |
|---|---|---|---|---|---|
| every main path of value 13 to 32 rows (13,704, no symmetry asked) | 16-row chain touching | 15 | 7,948 | 286 | all dead |
| every main path of value 16 to 36 rows (1,388) | 3-cycle touching | 15 | 36,040 | 9,902 | all dead |
| palindromes of value 13, 18, 23 to 61 rows (438,013 / 1,839 / 154) | 16-row chain touching | 15 to 25 | 196 | 2 | dead |
| palindromes of value 16, 21 to 61 rows (8,556 / 986) | 3-cycle touching | 15, 20 | 17,904 | 732 (12 at T = 20) | all dead |
| palindromes of value 13, 18 to 61 rows | 16-row chain floating | 15, 20 | 135,505 | 1,920 (9 at T = 20) | all dead |
| palindromes of value 21 to 61 rows | 3-cycle floating | 20 | 32,372 | 552 | all dead |
| palindromes of value 16 to 61 rows | 3-cycle floating | 15 | 320,744 | 17,662 | 17,126 dead by the search; of the other 536 the SAT finisher proved 490 dead and left 46 open at 30 s |

### 3.2 A palindrome with mirror pairs of chains, finish in mirror pairs

| palindromes | chains | level | pairs that fit | pass the first test | outcome |
|---|---|---|---|---|---|
| value 6, 11, 16, 21 to 49 rows (299,790) | one pair of 16-row chains | 10 to 25 | 11,821 floating, 379 touching | 10 (all T = 10) | no mirror-symmetric finish |
| value 22, 27 to 61 rows (39 with a pair) | one pair of 3-cycles | 20, 25 | 296 floating, 24 touching | 0 | |
| value 17 to 61 rows (28,639 with a pair) | one pair of 3-cycles | 15 | 363,848 floating, 10,204 touching | 7,098 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 12 to 37 rows (246) | one pair of 3-cycles | 10 | | 2,801 | 2,539 have no mirror-symmetric finish; the other 262 are in the table below: structures A and B |
| value 7 to 25 rows (370) | one pair of 3-cycles | 5 | | | no string yet: the 866 passing cases of 9 to 15 rows are all open at 2e5 steps; of 763 runs with one symbol barred on the 24- and 25-row palindromes (1e6 steps) 536 are dead in their family and 227 open (state at 06:18 UTC on 25 Dec) |
| value 24 to 61 rows (8) | two pairs of 3-cycles | 20 | 100 | 0 | |
| value 19 to 61 rows (6,083 with a pair) | two pairs of 3-cycles | 15 | 295,236 | 988 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 14 to 45 rows (651) | two pairs of 3-cycles | 10 | 77,596 | 2,216 | no mirror-symmetric finish |
| value 19 to 45 rows (24) | two pairs of 3-cycles | 15 | 5,228 | 4 | no mirror-symmetric finish |

For the palindromes of value 12 the first pass (2e5 steps, no symbol barred) left 262 cases open. They were run again with 2e7 steps, in the three families of the mirror finisher:

| family | runs | work | dead | open |
|---|---|---|---|---|
| no symbol barred (every mirror-symmetric finish) | 170 | 2 | 158 | 10 |
| one symbol barred | 786 | 2 | 778 | 6 |
| two symbols barred | 1,310 | 0 | 1,310 | 0 |

("dead" with a barred symbol holds inside that family only.) The two runs that work with one symbol barred are structure A, the two without are structure B. The family without a barred symbol had done 170 of the 262 cases at 06:18 UTC on 25 Dec.

### 3.3 Two 16-row chains without a main path

Two placements of `4666`×4 that do not meet, tied by loops: T = 8 + 8 − 6 = 10. Two placements never share exactly one 1-cycle (the overlaps are 0 or 2 and more), so touching does not occur. A given placement has 72 others that do not meet it, in 14 classes under its 8 symmetries. At most six placements are pairwise disjoint (sets of pairwise disjoint placements through one placement: 72, 273, 350, 69, 9 of sizes 2 to 6), so seven chains with 22 loops, which would be T = 20, do not exist.

| verdict for any finish | classes (second placement starts at) |
|---|---|
| fails the first test | 143 |
| dead by the search | 86, 150, 162, 290, 302, 390 |
| dead by the SAT finisher | 395 (0.9 s), 60 (59.8 s) |
| open after 400 s of SAT | 122, 126, 391, 414, 415 |

Finishes that a swapping symmetry keeps (centre loop, section 1), for the classes that have such a symmetry and are not dead already: 126: all 22 centres fail the first test; 414: 24 centres dead; 395: 40 centres dead (39 in the stored run of 10 orders, the last with 40 orders); 391: 4 dead, 14 open; 415: 2 dead, 4 open (3e5 steps an order). None works.

### 3.4 A half-turn ring as the centre

A closed chain with a half turn (`experiments/long_rings/rings.py`, now with `any` for units of any value) is the main path; pairs of chains that one of its symmetries of order two swaps are hung beside it, and the finish is searched among the sets of loops that this symmetry keeps (`ring_centre.py`). Of the 10,080 symmetries 358 are of order two without a fixed 1-cycle.

| rings | chains beside | level | fit | pass the first test | outcome |
|---|---|---|---|---|---|
| 292 rings of value 16 to 22, three-letter joins, units to 30 rows | one pair | 20 | 68 | 0 | |
| 103,821 rings, three-letter joins, units to 26 rows | one or two pairs | 10 | 28,621 | 1,174 | no symmetric finish |
| the same | | 20 | 4 | 0 | |
| 2,037 rings with a four-letter join, units to 20 rows | one pair | 15 | 202 | 32 | no symmetric finish |
| the first 1,391 of those | one pair of 3-cycles | 5 | | 25,191 | 25,005 no symmetric finish, 186 open at 2e6 steps (stopped, not complete) |

## 4 Reading of the results

- The 3-cycle is the part that works. It costs 1, so two of them need a main path of value 12 for 5,906 and of value 17 for 5,905. Main paths of value 12 exist from 20 rows and those are easy to finish; the shortest of value 17 has 31 rows, and none of the 7,098 passing cases on palindromes of value 17 has any finish.
- The 16-row chain gains 2 but takes 88 1-cycles in a rigid shape: beside a main path almost nothing passes the first test (2 of 196 touching, 10 of 12,200 pairs).
- So the new strings widen the stock at 5,906 (and show that the census rule "every hung part is a whole 2-cycle" is not a law), but in this make they do not open a way to 5,905.

## 5 Tools

| file | does |
|---|---|
| `parts.py` | `Chains(text)`: every placement of a closed chain; `touching`, `floating`; `tree_problem` (any finish, floating chains as one vertex); `chain_pairs`, `pair_problem`, `lift` (finish in pairs under a symmetry); `build` (the string); `actions`, `stabiliser`, `involutions` (the 10,080 symmetries on 1-cycles) |
| `pal_chain.py MODE KMAX VMIN CHAIN OUT` | compiled list of the palindromes of value VMIN, VMIN + 5, ... with at least one placement of the chain left (`touch`, `float`, `pair`) |
| `paths_of_value.py VALUE MMAX OUT` | every main path of one value, no symmetry asked (from `every_path/allpaths.py`) |
| `chain_verdicts.py one\|pairs\|harvest\|any ...` | verdicts: one chain with any finish; mirror pairs with a finish in mirror pairs (optionally with barred symbols); every search order; the cases of a pairs run for any finish |
| `two_chains.py CHAIN` | two chains without a main path: packing facts, classes, verdicts, centre loops |
| `ring_centre.py RINGS OUT ...` | a ring as the centre with swapped pairs of chains |
| `read_back.py STRINGS` | reads a string as main line and excursions, independent of the rest |

To find structure A again (about a minute):

    echo '{"route": "66664666466466646666", "rows": 20, "value": 12}' > /tmp/p20.jsonl
    python experiments/chain_parts/chain_verdicts.py pairs /tmp/out.jsonl 2e5 1 10 1 1 /tmp/p20.jsonl

## 6 Data

- `strings.jsonl`: the strings, with their make.
- `verdicts.jsonl.gz`: one line for every case that passed the first test, in every run above (`run` names the run; `chain_start` and `starts` are the permutations the chains' walks start from, as `parts.Chains(text).by_start`). The lines come from the first versions of these tools, which were scripts outside the repository; the tools here were checked against them (same cases and verdicts on the 20-row palindrome, on the 63 smallest rings and on the 14 classes of two chains, and the same counts of the lister on three runs).
- `counts.json`: the totals of every run, checked against the lines by the tests.

## 7 Not done

- Main paths without a symmetry and two or more chains: no finisher of ours decides them at these lengths ([the wall](path_pieces.md)).
- Other makes of main path (rows of 5, other joins, end parts as in the record).
- Chains hung on chains, and closed chains other than the two used (the census of 12 Dec found no other chain of up to 14 rows that costs less than 2).
