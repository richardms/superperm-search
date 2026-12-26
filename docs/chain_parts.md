# Closed chains of rows in place of loops

Issue [#112](https://github.com/richardms/superperm-search/issues/112). Tools in `experiments/chain_parts/`, data in `data/chain_parts/`, tests in `tests/test_chain_parts.py`, `tests/test_chain_beside.py`, `tests/test_chain_one_change.py`, `tests/test_chain_cut_open.py`, `tests/test_chain_flips.py`, `tests/test_chain_closed_list.py` and `tests/test_chain_low_values.py`.

Every string we had stored is a main path with whole 2-cycles (loops) hung on it. This note is about finishes in which some of the loops are replaced by a larger closed part: a closed chain of rows.

## In short

- **Six new strings of 5,906 that are not a main path with loops.** Each is a palindromic main path of value 12 with two whole 3-cycles in place of two loops, one the mirror image of the other, and loops for the rest (section 2). There are two structures with three strings each: in one the 3-cycles share a 1-cycle with the main path; in the other they share nothing with it and are tied on by loops only. Read back without the tools that built them, each has two excursions over 29 1-cycles; in the census of 12 Dec every hung part of every stored string covered five.
- **The accounting is simple.** A closed chain of value V in place of a loop changes the total by V − 6 (section 1). A whole 3-cycle costs 1, the 16-row chain `4666`×4 gains 2. So main paths whose value is no multiple of 5 become usable: 12 − 1 − 1 = 10 is a string of 5,906.
- **Seven flip relatives of the six strings in section 2** (3.15). The structure with floating 3-cycles has two places where four loops can be exchanged for four others; that gives seven more strings of 5,906, near relatives of the three. The structure with touching 3-cycles does not flip at all.
- **Nothing at 5,905 or 5,904.** Every case of those two levels that we could list fails the first test or is proved dead (section 3). That now includes the 46 cases of one floating 3-cycle beside a palindrome of value 16 that the SAT finisher had left open at 30 seconds: with 300 seconds 44 are dead, and the last two took about eight minutes each. Where an outcome reads "no mirror-symmetric finish", only finishes in mirror pairs are excluded; a finish of any kind is excluded only where the table says so. Complete lists: palindromes to 75 rows with a mirror pair of 3-cycles, to 61 rows with one chain or with two pairs, to 49 rows with a pair of the 16-row chain; every main path of value 13 to 32 rows and of value 16 to 36 rows with one touching chain; two 16-row chains without a main path; half-turn rings as the centre; one to six 16-row chains within the limits in 3.6.
- **No finish with a 16-row chain was found in these runs.** It gains 2 and six of them fit together, which with a main path of value 8 would be 5,904. But no main path of value 4 or more fits beside six, and beside one to five every main path within the row and join limits in 3.6 is dead. Even at the 5,907 level a mirror pair of them cannot be finished beside any of 8,574 palindromes (3.7).
- **No finish at 5,905 for the 86 larger chains in the catalogue** (3.8). These chains have 21 to 36 rows, value at least 7 and a repeating unit of at most 22 rows. The listed searches ruled out all 459,445 main paths tested beside them. Two of them, of 33 and 35 rows, have value 15, so that a main path of value 6 would do.
- **Two chains of value 15 fit together** (3.9), and a main path of value 2 beside them would be the 5,904 level. But they leave 6 to 40 1-cycles that no loop can bring, and every main path of value 2 to 14 rows fails the first test.
- **Other pairs of gaining chains, and chains of up to 114 rows** (3.9, 3.10): 874,506 main paths beside 9,206 placements of a pair of chains, at both levels, and nothing works. With units of up to 22 rows there are 2,518 gaining chains, of up to 114 rows and value 32; beside the 2,431 of more than 36 rows 3,735,074 main paths fit at the 5,904 level, and nothing works.
- **The record's main paths changed in one place** (3.11): 11,329 main paths one change away from the 91 known ones. None gives 5,905, with loops only (value 15), with one 3-cycle (value 16) or with two (value 17). At the 5,906 level the 3-cycles give nothing either; 39 main paths of value 10 work with loops, and they are the record with one join a letter longer (14 strings, recorded, not new in substance).
- **Chains that cost little** (3.12): ten closed chains of up to 26 rows have value 6 and are free in place of a loop, eleven have value 4 and cost 2. In mirror pairs on palindromes to 60 rows nothing works at 5,906, 5,905 or 5,904, and no free chain fits beside any of the 91 known main paths.
- **Chains cut open are no better** (3.13): the 290 chains of the catalogue whose value is a multiple of 5, cut at a join, are 2,738 main paths of value 10 to 25 with 32 to 110 rows. 1,701 fail the first test and 1,037 are dead; none is open.
- **n = 6 shows the same gap** (3.14): there a whole 3-cycle in place of a loop gives strings of 873 letters on hundreds of small main paths, one above the shortest, and no string of 872 on any main path of value 5 with one 3-cycle (to 24 rows) or of value 6 with two (to 22 rows).
- **Every closed chain to 40 rows, with no symmetry asked** (3.16): 3,059 chains gain 4 or more, and the catalogue of repeated units had 28 of them. Beside each of them the runs found no finish, at the 5,905 level (9,690,246 main paths for the 3,052 chains not run before) and at the 5,904 level (6,236,881 main paths of up to 40 rows). The main paths that share a 1-cycle with the chain were all run again after a fault in the first test; it had hidden nothing (3.16). Two chains tied by loops without a main path: 21,234 different ways to lay a pair, of which 6 pass the first test, and those are dead. A chain alone with loops, which would be a string of 5,906 or 5,905: 2,795 of 2,800 chains are dead, 5 chains of value 10 are left open by the SAT finisher.
- **Chains that gain less than 4** (3.17): every closed chain of value 7 to 9 with up to 32 rows (467 chains) and of value 4 to 6 with up to 26 rows (581). Beside each chain of value 7 to 9, 1,792,353 main paths at the 5,905 level and 23,083 at the 5,904 level: nothing works, nothing is open. Pairs of these chains with no main path at the 5,905 level: 2,219 structures, nothing.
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

Checked at n = 6 (`tests/test_chain_parts.py`): the main path `5` with the closed chain `5555` floating beside it gives strings of 873 letters, one more than the shortest known there (T = 0 at n = 6; section 3.14 has the full count).

**Mirror pairs.** For a palindrome the mirror map (reversal with a renaming) sends the main path to itself and has no fixed 1-cycle. A chain and its mirror image that do not meet are hung together, and the finish is searched among the sets of loops that the mirror map sends to themselves, as in the [mirror finisher](mirror_finish.md): vertices are pairs of 1-cycles, a floating pair of chains is one more vertex, a choice stands for a loop and its image. `parts.pair_problem` builds this; the search is `mirror.search_pairs`, optionally with one or two symbols barred from hopping as the mirror finisher does.

Two facts limit what symmetric finishes can exist (both used to drop cases without a search):

- A symmetry of order two without a fixed 1-cycle that keeps two separate parts in place (two chains, or a chain and the main path) allows no finish that it maps to itself. In such a finish the string of loops that ties the two parts together would be kept in place loop by loop; its first loop holds exactly one 1-cycle of the first part, and that 1-cycle would then be kept.
- A symmetry that swaps two chains, with no main path between them, needs a *centre loop* that it keeps: the middle of the string of loops between the two chains, a loop whose six 1-cycles are three swapped pairs. `two_chains.py` tries every centre.

## 2 The strings

All six are a palindrome of value 12 with two whole 3-cycles, one the mirror image of the other, and loops in mirror pairs: T = 12 − 1 − 1 = 10, length 5,906. They are in `data/chain_parts/strings.jsonl` with the main path, the two walks of the 3-cycles (the permutation each starts from), the loops and the string.

| | structure A | structure B |
|---|---|---|
| main path | `66664666466466646666` (20 rows, 112 1-cycles) | `666646646664466646646666` (24 rows, 132 1-cycles) |
| the two 3-cycles | touching: each shares one 1-cycle with the main path | floating: tied on by loops only |
| loops | 110 | 106 |
| strings | 3 | 3 |
| found by the mirror-pair search | with symbol 5 barred from hopping, 164,912 steps | with no symbol barred, 16,810,822 steps |

Within a structure the strings use the same two 3-cycles and **the same loops**; only the walks of the 3-cycles differ. A 3-cycle can be walked in two ways (section 1) and the two are chosen independently, which gives four strings. In two of them the walks are mirror images of each other: those strings are their own mirror images up to renaming, and they are what the mirror-pair search found. The other two are mirror images of each other, so they are one more different string per structure. (An earlier version of this note said the two strings of a structure had different loops. That was wrong; the Codex check of pull request 114 found it and the third string, which it pins by hash: `0dbd2a415b0afe46` for A and `44ac546bd0164dce` for B.)

Finishes are rare: the search without a barred symbol finds the same finish of structure A again (after 1,289,053 steps), and of 20 search orders of 500,000 steps with symbol 5 barred only the first finishes.

Checks (`tests/test_chain_parts.py` repeats the first four):

- every string passes `superperm.evaluator.is_superpermutation` at length 5,906;
- `parts.build` makes the same string again from the stored main path, walks and loops;
- `read_back.py` reads a string without any of these tools: an excursion leaves a permutation by a step that is not its plain rotation and comes back at that rotation. Structure A reads as a main line of 112 1-cycles, 110 excursions over five 1-cycles and 2 excursions over 29; structure B as 132, 106 and 2. In B the two large excursions sit four levels deep (main line, loop, loop, loop, 3-cycle);
- the search of structure A is repeated in the tests and gives the stored loops after the same 164,912 steps;
- none of the six is among the stored strings (5,248 canonical strings at the time). By the measure of [the census](structure_census.md) (walked 2-cycles not shared with the nearest stored string, under the best renaming and direction) the strings of A are 58 and 52 from the nearest of the 528 stored strings of 5,906 and those of B 56 and 62; A and B are 78 to 86 apart; the two mirror-symmetric strings of one structure are 10 apart, and the third is 5 from each of them.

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
| palindromes of value 16 to 61 rows | 3-cycle floating | 15 | 320,744 | 17,662 | 17,126 dead by the search; the other 536 are dead by the SAT finisher (490 within 30 seconds, 44 more within 300 seconds, the last two after about eight minutes each) |

### 3.2 A palindrome with mirror pairs of chains, finish in mirror pairs

| palindromes | chains | level | pairs that fit | pass the first test | outcome |
|---|---|---|---|---|---|
| value 6, 11, 16, 21 to 49 rows (299,790) | one pair of 16-row chains | 10 to 25 | 11,821 floating, 379 touching | 10 (all T = 10) | no mirror-symmetric finish |
| value 22, 27 to 61 rows (39 with a pair) | one pair of 3-cycles | 20, 25 | 296 floating, 24 touching | 0 | |
| value 17 to 61 rows (28,639 with a pair) | one pair of 3-cycles | 15 | 363,848 floating, 10,204 touching | 7,098 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 17, 22, 27 with 62 to 75 rows | one pair of 3-cycles | 15 to 25 | 4,010,756 (631,162 palindromes with a pair) | 3,368 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 17, 22, 27 to 75 rows with the end parts of the record's main paths | one pair of 3-cycles | 15 to 25 | 9,073,422 (1,472,605 palindromes with a pair) | 22,452 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search; the 22,452 lines are 22,292 different cases) |
| value 17, 22 to 47 rows, rows of 5 and every three-letter join anywhere | one pair of 3-cycles | 15, 20 | 32,956 (1,714 palindromes with a pair) | 2,662 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 12 to 37 rows (246) | one pair of 3-cycles | 10 | | 2,801 | 2,539 have no mirror-symmetric finish; the other 262 are in the table below: structures A and B |
| value 12 with 38 to 60 rows (108,292) | one pair of 3-cycles | 10 | 891,620 | 9,068 | no mirror-symmetric finish |
| 60 more of value 12 to 37 rows, with rows of 5 or another three-letter join | one pair of 3-cycles | 10 | 3,076 | 940 | 706 no mirror-symmetric finish; 234 open at 2e6 steps, all on the ten 26-row palindromes; with 2e7 steps 222 of those are dead too and 12 stay open |
| value 7 to 25 rows (370) | one pair of 3-cycles | 5 | | | no string yet: the 866 passing cases of 9 to 15 rows are all open at 2e5 steps; of 951 runs with one symbol barred on the 24- and 25-row palindromes (1e6 steps) 642 are dead in their family and 309 open (state at 12:31 UTC on 25 Dec) |
| value 1 to 27 rows (8,574 with a pair) | one pair of 16-row chains | 5 | 25,476 | 1,271 | no mirror-symmetric finish (1,246 within 2e5 steps, the other 25 within 2e7) |
| value 24 to 61 rows (8) | two pairs of 3-cycles | 20 | 100 | 0 | |
| value 19 to 61 rows (6,083 with a pair) | two pairs of 3-cycles | 15 | 295,236 | 988 | no mirror-symmetric finish, and no finish of any kind (second pass with the general search) |
| value 14 to 45 rows (651) | two pairs of 3-cycles | 10 | 77,596 | 2,216 | no mirror-symmetric finish |
| value 19 to 45 rows (24) | two pairs of 3-cycles | 15 | 5,228 | 4 | no mirror-symmetric finish |
| value 8, 13 to 49 rows (3,516 with a pair of 16-row chains) | a pair of 16-row chains and a pair of 3-cycles | 10, 15 | 13,240 | 10 (T = 10) | no mirror-symmetric finish |

On the palindromes of value 12 with 38 to 60 rows every passing case is dead within 14,936 steps, so nothing is open there and structures A and B stay the only ones of this make. For the palindromes of value 12 with up to 37 rows the first pass (2e5 steps, no symbol barred) left 262 cases open. They were run again with 2e7 steps, in the three families of the mirror finisher:

| family | runs | work | dead | open |
|---|---|---|---|---|
| no symbol barred (every mirror-symmetric finish) | 262 | 4 | 200 | 58 |
| one symbol barred | 786 | 2 | 778 | 6 |
| two symbols barred | 1,310 | 0 | 1,310 | 0 |

("dead" with a barred symbol holds inside that family only.) The two runs that work with one symbol barred are structure A; of the four that work without one, two are structure A again and two are structure B.

At the 5,907 level (palindromes of value 7 with one pair of 3-cycles, the line "value 7 to 25 rows" of the table) only samples were run beyond 25 rows. On 60 palindromes of 36 rows 3,674 placements fit: 1,474 fail the first test, 2,164 are dead and 36 stay open at 2e5 steps, all on one palindrome; with 3e6 steps and two orders 34 of those are dead and 2 stay open. A first pass on the palindromes of 26 rows was stopped after 26 palindromes, with 742 cases dead and 1,838 open at 2e5 steps. So at 26 rows the search decides little and at 36 rows nearly everything is dead. No string of 5,907 with two whole 3-cycles is known.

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

### 3.5 Palindromes with a middle row of two 1-cycles

The palindrome lister of [issue #102](long_palindromes.md) has four kinds of middle: a join, or a row of 6, 4 or 2 1-cycles. The first lists of this note left out the middle row of 2 (it is no row of the make, and only exists for odd values). `pal_chain.py` has it now (`centres=`), and the levels 15 and 20 were run for those palindromes alone, to 61 rows (49 for pairs of the 16-row chain):

| palindromes with a middle row of 2 | chain | fit | pass the first test | outcome |
|---|---|---|---|---|
| value 13, 23 (55,500) | 16-row chain touching | 20 share one 1-cycle | 0 | |
| value 21 (149) | 3-cycle touching | 180 | 0 | |
| value 13, 23 | 16-row chain floating | 35,395 | 343 | all dead |
| value 21 | 3-cycle floating | 5,054 | 150 | all dead |
| value 11, 21 (11,740) | pair of 16-row chains | 260 | 0 | |
| value 17 (4,156 with a pair) | pair of 3-cycles | 33,450 | 18 | no mirror-symmetric finish, and no finish of any kind |
| value 19 (908 with a pair) | two pairs of 3-cycles | 15,784 | 0 | |

The lists of 62 to 75 rows and with end parts in 3.2 have all four kinds of middle. Even values (12, 14, 16: the 5,906 level and the single 3-cycle at 5,905) have a join in the middle only, so those lists were complete. Value 7 (5,907) with a middle row of 2 was not run.

### 3.6 Several 16-row chains, and every main path that fits beside them

Six placements of the 16-row chain can be pairwise disjoint, and each gains 2: beside six of them a main path of value 8 would be T = 20, a string of 5,904, and one of value 3 would be T = 15. The chains take most of the 720 1-cycles (88 each), so the search is turned round (`beside.py`): the chains are laid first, one set of every class under the 10,080 symmetries, and every main path of the wanted value is listed in what they leave. Here the main paths have rows of 6, 5, 4 and 3, the five three-letter joins and all 23 four-letter joins, and may share one 1-cycle with a chain (which then hangs on the main path). The lister is cut by the same bound as [every main path](every_path.md), and it was checked against the lists of 3.1: laid first or placed after, the 16-row chain meets the main paths of value 13 to 25 rows in the same 2,824 floating and 336 touching ways.

Sets of pairwise disjoint placements: 45,360 pairs (13 classes), 114,660 threes (17), 110,250 fours (19), 17,388 fives (4) and 1,890 sixes (2 classes). Six chains leave 192 1-cycles, 24 whole 2-cycles among them.

| chains | level | value of the main path | rows up to | main paths that fit | fail the first test | dead |
|---|---|---|---|---|---|---|
| 6 | 20 | 8 | 40 | 0 |  |  |
| 6 | 15 | 3 | 40 | 12 | 12 |  |
| 5 | 20 | 10 | 40 | 20 | 12 | 8 |
| 5 | 15 | 5 | 24 | 21,886 | 20,722 | 1,164 |
| 5 | 10 | 0 | 12 | 788,923 | 758,459 | 30,464 |
| 4 | 20 | 12 | 36 | 13,170 | 13,170 |  |
| 4 | 15 | 7 | 22 | 288,386 | 286,614 | 1,772 |
| 3 | 20 | 14 | 36 | 94,393 | 94,385 | 8 |
| 3 | 15 | 9 | 22 | 220,159 | 216,033 | 4,126 |
| 2 | 20 | 16 | 36 | 18,214 | 18,184 | 30 |
| 2 | 15 | 11 | 23 | 35,583 | 31,884 | 3,699 |
| 1 | 20 | 18 | 38 | 3,504 | 3,360 | 144 |
| 1 | 15 | 13 | 25 | 3,656 | 2,524 | 1,132 |

No main path of value 4 or more fits beside six chains (the 12 of value 3 are all `666`), and beside five the largest value is 11 (one main path). Nothing is left open: every main path that fits is dead by the first test, the search or the SAT finisher.

Without a main path and with whole 3-cycles added (`beside.py only`; T = 6 + 2 for every chain − 1 for every 3-cycle): five chains and one 3-cycle (T = 15): 42 sets, 34 fail the first test, 8 dead. No 3-cycle fits beside six chains, free or touching. three chains and two 3-cycles (T = 10): 26,584 sets, 22,528 fail the first test, 4,056 dead. Two chains alone are section 3.3.

### 3.7 The 16-row chain at the 5,907 level

Nothing above finishes a structure with a 16-row chain, at any level. As a control at an easy level: a mirror pair of 16-row chains beside a palindrome of value 1 is T = 5, a string of 5,907 (last line of the table in 3.2). Not one of the 25,476 placements can be finished in mirror pairs. The same test with 3-cycles at that level (value 7, same table) mostly stays open after the same number of steps: the 16-row chain is refuted quickly wherever it is put.

What stands out around a single placement: each of its four rows of 4 leaves two 1-cycles of its 2-cycle off the chain, and each of those eight has only two loops that can bring it (every other 2-cycle through it holds two or more 1-cycles of the chain). Of the chain's own 88 1-cycles, 8 can carry no loop and 48 only one. This is no proof that the chain can never be used, but it is where the room goes.

### 3.8 Larger chains that gain

Closed chains of value 7 and more with up to 36 rows (rows 6/4/3, joins 321 and [4321]), from `experiments/long_rings/rings.py` with units of any value and every order of the turn (for a chain that only closes after the whole unit, units to 22 rows):

| rows | value 7 | value 8 | value 9 | value 10 | value 15 |
|---|---|---|---|---|---|
| 21 | 4 |  |  |  |  |
| 24 |  | 1 |  |  |  |
| 27 |  |  | 1 |  |  |
| 28 |  | 2 |  |  |  |
| 32 |  | 11 |  | 2 |  |
| 33 |  |  |  |  | 1 |
| 34 |  |  |  | 5 |  |
| 35 |  |  |  |  | 1 |
| 36 |  | 56 |  | 2 |  |

(86 chains beside the 16-row chain; a chain and its mirror image are counted apart.)

The 33-row chain `66466466646`×3 and the 35-row chain `6646646`×5 have value 15: a gain of 9, so that a main path of value 6 beside one of them would be T = 15. (Cut open at a row, each is a main path of value 15 itself, with 33 or 35 rows: those are in the lists of [every main path](every_path.md), and the SAT finisher proves all of them dead.) `beside.py` with one such chain and every main path of the value that makes T = 15 (rows 6/5/4/3 and every join, free or touching):

| value of the chain | chains | rows of the chain | value of the main path | rows up to | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|---|
| 15 | 2 | 33 to 35 | 6 | 12 | 28,381 | 26,226 | 2,155 |  |
| 10 | 9 | 32 to 36 | 11 | 24 | 42,016 | 41,332 | 684 |  |
| 9 | 1 | 27 | 12 | 26 | 43,179 | 35,619 | 7,560 |  |
| 8 | 70 | 24 to 36 | 13 | 28 | 268,410 | 255,598 | 12,812 |  |
| 7 | 4 | 21 | 14 | 30 | 77,459 | 67,406 | 10,053 |  |

Every chain of the table above was run. The 3 cases that 10 seconds of the SAT finisher left open were run again with 600 seconds: 3 dead.

The same at the 5,904 level (T = 20):

| value of the chain | chains | rows of the chain | value of the main path | rows up to | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|---|
| 15 | 2 | 33 to 35 | 11 | 24 | 20,194 | 20,177 | 17 |  |
| 10 | 9 | 32 to 36 | 16 | 34 | 778 | 778 |  |  |
| 9 | 1 | 27 | 17 | 36 | 1,344 | 1,344 |  |  |
| 8 | 70 | 24 to 36 | 18 | 38 | 3,552 | 3,552 |  |  |
| 7 | 4 | 21 | 19 | 40 | 1,436 | 1,428 | 8 |  |

27,304 main paths beside the 86 chains, nothing open.

### 3.9 Two gaining chains together

The gains add up, so two chains that gain a lot need only a small main path: two chains of value 15 gain 18, and a main path of value 2 beside them would be T = 20, a string of 5,904. Which chains can be laid together (one placement of the first fixed, every placement of the second; the 86 chains of 3.8 and the 16-row chain):

| values of the two chains | pairs of chains with placements that do not meet | pairs with placements that share exactly one 1-cycle |
|---|---|---|
| 15 and 15 | 2 | |
| 15 and 10 | 1 | |
| 15 and 9 | 1 | |
| 15 and 8 | 4 | |
| 15 and 7 | 6 | |
| 10 and 10 | 9 | |
| 10 and 8 | 66 | 2 |
| 10 and 7 | 34 | 2 |
| 9 and 9 | 1 | |
| 9 and 8 | 6 | |
| 9 and 7 | 4 | 1 |
| 8 and 8 | 682 | 54 |
| 8 and 7 | 230 | 50 |
| 7 and 7 | 10 | 9 |

(1,056 of the 3,828 pairs of chains, a chain with itself included.)

Two 33-row chains of value 15 can be laid without meeting in two ways (1,680 and 840 pairs under the symmetries), two 35-row chains in two ways (504 pairs each); three never, and a 33-row and a 35-row chain always share at least 12 1-cycles. Two such chains take half of the 720 1-cycles, and what they leave is in a bad state before any main path is laid: beside two 33-row chains 6 (or, in the other way of laying them, 12) of the 360 free 1-cycles lie in no 2-cycle that could be a loop, beside two 35-row chains 40 (or 20) of the 340. The main path would have to pass through all of those itself.

`beside.py` with two such chains and every main path of value 2 with up to 14 rows (rows 6/5/4/3, every join, free or touching): 205,452 main paths beside two 33-row chains and 10,020 main paths beside two 35-row chains, and every one fails the first test. On the 33-row lists at most one of the 1-cycles that no loop can bring lies on the main path (54 main paths have one, the rest none).

So nothing at this level either, as far as the lists go; a main path of value 2 can be much longer than 14 rows (the room is the only limit), and those are not listed.

Every other pair of chains of the table, laid without meeting (one placement of every class under the symmetries that keep the first chain in place), with the main paths tested up to the row limits shown for T = 20 and T = 15 (pairs of two 16-row chains are in 3.6):

| values of the two chains | level | value of the main path | rows up to | placements of the pair | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|---|
| 15 and 15 | 20 | 2 | 8 | 4 | 36,624 | 36,624 |  |  |
| 15 and 10 | 20 | 7 | 16 | 1 | 465 | 465 |  |  |
| 15 and 10 | 15 | 2 | 8 | 1 | 18,726 | 18,726 |  |  |
| 15 and 9 | 20 | 8 | 18 | 2 | 76 | 76 |  |  |
| 15 and 9 | 15 | 3 | 9 | 2 | 12,693 | 12,693 |  |  |
| 15 and 8 | 20 | 9 | 20 | 7 | 3,778 | 3,778 |  |  |
| 15 and 8 | 15 | 4 | 10 | 7 | 75,174 | 74,571 | 603 |  |
| 15 and 7 | 20 | 10 | 22 | 12 | 644 | 644 |  |  |
| 15 and 7 | 15 | 5 | 12 | 12 | 50,930 | 50,861 | 69 |  |
| 10 and 10 | 20 | 12 | 26 | 14 | 0 |  |  |  |
| 10 and 10 | 15 | 7 | 16 | 14 | 5,464 | 5,464 |  |  |
| 10 and 8 | 20 | 14 | 30 | 112 | 837 | 837 |  |  |
| 10 and 8 | 15 | 9 | 20 | 112 | 29,876 | 29,850 | 26 |  |
| 10 and 7 | 20 | 15 | 32 | 94 | 15 | 15 |  |  |
| 10 and 7 | 15 | 10 | 22 | 94 | 10,608 | 10,606 | 2 |  |
| 9 and 9 | 20 | 14 | 30 | 14 | 0 |  |  |  |
| 9 and 9 | 15 | 9 | 20 | 14 | 0 |  |  |  |
| 9 and 8 | 20 | 15 | 32 | 70 | 84 | 84 |  |  |
| 9 and 8 | 15 | 10 | 22 | 70 | 9,767 | 9,728 | 39 |  |
| 9 and 7 | 20 | 16 | 34 | 44 | 0 |  |  |  |
| 9 and 7 | 15 | 11 | 24 | 44 | 3,540 | 3,539 | 1 |  |
| 8 and 8 | 20 | 16 | 34 | 2,590 | 2,056 | 2,056 |  |  |
| 8 and 8 | 15 | 11 | 24 | 2,590 | 231,298 | 230,553 | 745 |  |
| 8 and 7 | 20 | 17 | 36 | 1,116 | 2,484 | 2,484 |  |  |
| 8 and 7 | 15 | 12 | 26 | 1,116 | 256,403 | 252,318 | 4,085 |  |
| 7 and 7 | 20 | 18 | 38 | 525 | 439 | 439 |  |  |
| 7 and 7 | 15 | 13 | 28 | 525 | 122,525 | 121,866 | 659 |  |

874,506 main paths beside 9,206 placements of a pair and a level; nothing works, nothing open.

### 3.10 A larger catalogue: chains of up to 114 rows

With units of up to 22 rows and any number of turns the ring lister gives 2,518 closed chains of value 7 and more (the 87 above among them), up to 114 rows. The largest values: 32 (2 chains of 84 rows, `664663666466646646664`×4 and its mirror image), 24 (10 chains of 76 to 88 rows), 21 (2 chains of 63 rows), 20 (28 chains of 70 to 110 rows). A chain of value 32 gains 26: beside it a main path of value −6 would be T = 20, and one of value 4 would be T = 30. Cut open, such a chain is a main path of its own value, and those are in the lists of [rings](long_rings.md) and [squares and powers](powers.md) as far as those go; here it is laid closed, with a small main path elsewhere.

`beside.py` with one chain of more than 36 rows and every main path of the value that makes T = 20 (main paths of small value are listed to the rows given; where the list would pass 2,000,000 main paths the rows were cut):

| value of the chain | chains | rows of the chain | value of the main path | rows up to | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|---|
| 32 | 2 | 84 | -6 | 5 | 3,557,864 | 3,557,864 |  |  |
| 24 | 10 | 76 to 88 | 2 | 8 | 96,960 | 96,960 |  |  |
| 21 | 2 | 63 | 5 | 12 | 2,922 | 2,922 |  |  |
| 20 | 28 | 70 to 110 | 6 | 12 | 3,858 | 3,858 |  |  |
| 18 | 7 | 60 to 66 | 8 | 18 | 1,890 | 1,890 |  |  |
| 16 | 71 | 44 to 88 | 10 | 22 | 34,424 | 34,056 | 368 |  |
| 15 | 47 | 45 to 105 | 11 | 24 | 14,760 | 14,760 |  |  |
| 14 | 10 | 40 to 44 | 12 | 26 | 15,292 | 15,292 |  |  |
| 12 | 449 | 38 to 114 | 14 | 30 | 1,592 | 1,592 |  |  |
| 10 | 204 | 38 to 110 | 16 | 34 | 3,720 | 3,720 |  |  |
| 9 | 255 | 39 to 63 | 17 | 36 | 1,356 | 1,356 |  |  |
| 8 | 1346 | 38 to 88 | 18 | 38 | 436 | 436 |  |  |

3,735,074 main paths beside 2,431 of the 2,431 chains of more than 36 rows. Nothing works, nothing open.

The largest chains cannot be helped by a main path that walks through what they strand. A chain of value 32 leaves 36 1-cycles that no loop can bring, and they lie scattered: no 2-cycle holds more than three of them in a row. A guided search for a main path through all 36 found none with at most ten rows at the value that makes T = 20 (for both chains of value 32), and none with at most nine rows for T = 15 and 10 (for one of them). The table above is the 5,904 level only; the 5,905 level was not run for this catalogue.

### 3.11 The known main paths of 5,905 changed in one place

The record's main paths have value 15 and 62 to 74 rows, and nothing above looks at main paths of that length that are no palindromes. `one_change.py` takes the 91 known main paths and changes each in one place: a row made longer or shorter (3, 4, 5 or 6), a row taken out, a row put in with any join after it, or a join changed (five three-letter joins, 23 four-letter joins). Of 885,801 different texts 11,329 are main paths (no 1-cycle walked twice), with values 8 to 17. (The first version of the list tried only the join 321 after a row put in at the front. Codex's review found that, [pull request 116](https://github.com/richardms/superperm-search/pull/116); the other joins add 1,695 main paths, and the numbers here include them. Its counts for the 5,905 level and mine agree.) Those that could give T = 15:

| value | main paths | with | cases | outcome |
|---|---|---|---|---|
| 15 | 442 | loops only | 442 | 312 fail the first test, 130 dead after a short search |
| 16 | 533 | one 3-cycle sharing a 1-cycle with the path | 2,144 placements | all fail the first test |
| 16 | 533 | one 3-cycle tied on by loops | 19,978 placements | 10,878 fail the first test, 9,100 dead |
| 17 | 130 | two 3-cycles, each touching or tied on by loops, any finish | 51,096 pairs | all fail the first test |

So no main path one change away from the record's gives a string of 5,905, with loops or with 3-cycles. The same at the 5,906 level (T = 10):

| value | main paths | with | cases | outcome |
|---|---|---|---|---|
| 10 | 2,916 | loops only | 2,916 | 2,877 dead, 39 work |
| 11 | 1,302 | one 3-cycle sharing a 1-cycle with the path | 6,422 placements | 5,824 fail the first test, 598 dead |
| 11 | 1,302 | one 3-cycle tied on by loops | 42,066 placements | 24,542 fail the first test, 17,524 dead |
| 12 | 182 | two 3-cycles, each touching or tied on by loops, any finish | 78,612 pairs | 75,960 fail the first test, 2,652 dead |

The 39 that work are 14 different strings of 5,906 (`data/chain_parts/strings_one_change_5906.jsonl`). None is among the 5,254 stored strings, but they are not new in substance: each is a main path of the record with one join a letter longer, it walks exactly the 2-cycles of a stored string of 5,905 (0 apart in the measure of the [census](structure_census.md)), and it is 1 to 6 walked 2-cycles from the nearest stored string of 5,906. So a 3-cycle does not help near the record at either level.

### 3.12 Chains that cost little

A closed chain of value 6 in place of a loop leaves the total as it is, and one of value 4 costs 2. Neither gains, but both are other shapes: a palindrome of value 15 with a mirror pair of free chains would be a string of 5,905 of a new kind, and one of value 14 with a mirror pair of chains of value 4 a string of 5,906. The ring lister gives these closed chains that are a unit of at most 14 rows walked two or more times, up to turn and mirror image, with at most 26 rows:

| value | rows | chains |
|---|---|---|
| 6 | 22 | `6646644664666466446646` |
| 6 | 24 | `664666346646664666346646`, `666366636663666366636663` |
| 6 | 26 | seven, one with two four-letter joins |
| 4 | 10 | `6663666636` |
| 4 | 12 | `664664664664` |
| 4 | 24 | four |
| 4 | 26 | five, two with two four-letter joins |

(Value 5: only the whole 3-cycle, below 35 rows.) Not every chain is its own mirror image, so `Chains(text, mirrored=True)` and `chain_verdicts.py pairs ... chains=TEXT` pair a placement with a placement of the mirror image of the chain.

Mirror pairs on palindromes of up to 60 rows (30 in a half; the value that makes T = 10, 15 or 20), finish in mirror pairs:

| value | chain | palindromes with a pair | placements of a pair | that reach a level (T = 10 / 15 / 20) | fail the first test | dead |
|---|---|---|---|---|---|---|
| 6 | `6646644664666466446646` | 178 | 190 | 129 / 29 / 0 | 158 |  |
| 6 | `664666346646664666346646` | 158 | 167 | 67 / 100 / 0 | 167 |  |
| 6 | `66466636666[4321]6666466636666[4321]66` | 24 | 28 | 7 / 21 / 0 | 28 |  |
| 6 | `66466644466466646664446646` | 1 | 1 | 0 / 0 / 0 | 0 |  |
| 4 | `6663666636` | 9,540 | 18,548 | 12,511 / 6,030 / 7 | 18,430 | 118 |
| 4 | `664664664664` | 2,301 | 3,120 | 2,005 / 1,080 / 0 | 3,077 | 8 |
| 4 | `664666466363664666466363` | 4 | 4 | 4 / 0 / 0 | 4 |  |

The other 6 chains of value 6 and 8 of value 4 have no mirror pair beside any palindrome of the lists (490,047 palindromes of value 10, 15, 20, ... for the free chains; 40,056 of value 14, 19, 24, ... for the chains of value 4). Nothing works and nothing is open: 21,864 placements fail the first test and 126 are dead in the mirror search.

None of the free chains fits beside any of the 91 known main paths of 5,905: no placement leaves the main path alone or shares just one 1-cycle with it. The chains of value 4 do fit there (the 10-row chain in 1,526 floating and 224 touching placements, the 12-row chain in 784 floating ones), but with a main path of value 15 they give T = 13, which is no level. A chain that gains could bring that back to 15, but none of the 87 gaining chains of up to 36 rows (3.8), the 16-row chain among them, fits beside any of the 91 known main paths, floating or sharing one 1-cycle. So the known main paths cannot trade a 3-cycle or a cheap chain against a chain that gains.

### 3.13 Closed chains cut open

A closed chain cut at one of its joins is a main path with the same rows: of the chain's value when the join has three letters, of 5 more when it has four. So the chains of the catalogue whose value is a multiple of 5 give main paths at a level without any other part. `cut_open.py` cuts each of the 290 such chains (units of at most 22 rows walked one to six times, `data/chain_parts/catalogue_u22.jsonl.gz`) at every join of one unit and finishes the main path with loops only. A main path and its mirror image count once.

| value | level | main paths | rows | fail the first test | dead by the search | dead by the SAT finisher | work |
|---|---|---|---|---|---|---|---|
| 20, 25 | 5,904, 5,903 | 269 | 70 to 110 | 241 | 28 | | 0 |
| 15 | 5,905 | 460 | 33 to 110 | 391 | 54 | 15 | 0 |
| 10 | 5,906 | 2,009 | 32 to 110 | 1,069 | 688 | 252 | 0 |

The SAT finisher had 20 seconds a case. The 29 cases that were open then, all with 38 rows (one of value 15, `6666466646664636666[4321]6666466646664636666`, and 28 of value 10), are dead with a limit of 600 seconds or more, after 77 to 181 seconds each. These main paths are rings and powers of a unit, so many of them were in the lists of [rings](long_rings.md) and [squares and powers](powers.md) already. What is new here is the units of any value and the cuts inside a unit.

### 3.14 The same at n = 6

At n = 6 the shortest known strings have 872 letters, a loop brings four 1-cycles, and a tree of value T has 872 + (4 − T) / 4 letters. A closed chain of value V in place of a loop changes the total by V − 5 there, and the whole 3-cycle `5555` has value 4: it costs 1, as at n = 7. So one 3-cycle on a main path of value 5, or two on one of value 6, would be a string of 872 letters that is no main path with loops, and on a main path of value 1 or 2 a string of 873. `small_chains.py` lists every main path of the value (rows of 5, 4 and 3, every join of three and four letters), every choice of placements of the 3-cycle (sharing one 1-cycle with the main path, or tied on by loops only) and asks for any finish:

| main path | 3-cycles | letters | main paths | fail the first test | dead | work |
|---|---|---|---|---|---|---|
| value 1, to 6 rows | one | 873 | 261 | 968 | 2,330 | 9,748, on 257 main paths |
| value 2, to 6 rows | two | 873 | 80 | 6,076 | 12,540 | 7,788, on 75 main paths |
| value 5, to 24 rows | one | 872 | 1,441 | 1,468 | 30 | 0 |
| value 6, to 22 rows | two | 872 | 206 | 72 | | 0 |

So at n = 6 the structure exists one letter above the shortest strings and, as far as listed, not at their length: the same gap as 5,906 against 5,905. (A main path of value 5 or 6 can have up to 28 rows at n = 6; the longer ones are not listed. The largest value of any main path there is 8, and that one main path fails the first test, so a tree gives nothing below 872 either.)

### 3.15 Flip relatives of the six strings

The four-loop flip of [issue 73](cross_finish.md) exchanges four loops for four others that bring the same twenty 1-cycles, without a search. `chain_flips.py` applies it to a finish with closed chains: a touching chain is part of the root, a floating chain is one vertex that exactly one loop brings.

| structure | stored strings | finishes after flips, each | new strings | new up to mirror image |
|---|---|---|---|---|
| A, 20 rows, touching 3-cycles | 3 | 1 | 0 | 0 |
| B, 24 rows, floating 3-cycles | 3 | 4 | 9 | 7 |

Structure A is rigid. Structure B has two flips, each the mirror image of the other, so a finish has four versions: neither, one, the other, both. From the two stored strings that are their own mirror image the two single flips give a string and its mirror image, which count once; from the third stored string all three are different. The seven are in `data/chain_parts/strings_flips.jsonl`, each checked by the evaluator; they differ from their stored string in 4 or 8 of its 106 loops, so they are near relatives, not new structures. Only the double flips of the two symmetric seeds are symmetric up to renaming. The other five new strings are asymmetric, including the double flip of the mixed walks. With the six originals there are 13 classes of 5,906 with two whole 3-cycles, six symmetric and seven asymmetric.

All six examples in [PR #113](https://github.com/richardms/superperm-search/pull/113) are among these 13. The three touching examples match lines 1, 2 and 5 of `strings.jsonl`. The three floating examples match lines 2, 4 and 7 of `strings_flips.jsonl` after renaming and reversal, so four flip relatives add classes beyond the union of section 2 and that PR.

The same flips on the string of 5,908 that is no tree ([crossed loops](crossed_loops.md)): none applies, it is rigid too.

### 3.16 Every closed chain to 40 rows, no symmetry asked

The catalogue behind 3.8 and 3.10 holds the chains that repeat a unit; chains without a repeat are in it only to 22 rows. `closed_chains.py` lists every closed chain of the record's make (rows 6/4/3, joins 321 and [4321]) with a value of 10 and more and up to 40 rows. A closed chain of value V cut at a 321 join is a main path of value V that a 321 join leads back to its start, and cut at a [4321] join it is a main path of value V + 5 that [4321] leads back; so the list is the search of [every main path](every_path.md), without its first test, keeping the main paths that close. 14,636,644,131 steps give 236,762 closing main paths, which are 3,059 chains (a chain and its mirror image counted once):

| value of the chain | 29 or 30 rows | 32 or 33 rows | 34 or 35 rows | 36 or 37 rows | 38 or 39 rows | 40 rows | all | of them in the catalogue | strand no 1-cycle |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 2 | 16 | 67 | 107 | 500 | 2,105 | 2,797 | 19 | 1,017 |
| 11 | 2 | 1 | 10 | 24 | 117 |  | 154 |  | 56 |
| 12 |  |  |  | 1 | 15 | 71 | 87 | 6 | 42 |
| 13 |  |  |  |  | 3 |  | 3 |  | 1 |
| 14 |  |  |  |  | 3 | 12 | 15 | 1 | 5 |
| 15 |  | 1 | 1 | 1 |  |  | 3 | 2 | 2 |
| all | 4 | 18 | 78 | 133 | 638 | 2,188 | 3,059 | 28 | 1,123 |

So the catalogue had 28 of the 3,059. The shortest chains that gain this much have 29 rows (two chains of value 11, `36636664666466466646646664666` and one more) and 30 rows (two of value 10). 2,186 chains have joins of three letters only, 792 have one [4321] join, 80 two and 1 three. "Strand no 1-cycle": no 1-cycle off the chain has all its seven 2-cycles blocked by two or more 1-cycles of the chain; that holds for 1,123 chains, the others strand up to 11 1-cycles, which a main path would have to walk through. The list is in `data/chain_parts/closed_chains_to_40.jsonl.gz`.

**A fault in the compiled first test, found by Codex ([pull request 123](https://github.com/richardms/superperm-search/pull/123)).** Most runs of this section were made with `chain_beside.py`, whose first test is compiled. When the main path shares a 1-cycle with the chain, the root holds that 1-cycle once; the compiled test counted it twice, so it threw out every loop through it and could fail a case that `parts.tree_problem` passes (Codex's example: the main path `5[312]4666466466646666` from permutation 2368 beside `364666466646646664666466466366636663666`). Main paths that share no 1-cycle with the chain are not touched, nor are the runs made with `beside.py` (the 201 chains of up to 36 rows, at both levels), the pairs of chains (`beside.problem`) and the chains alone. The test is corrected since 16:04 UTC on 25 Dec with Codex's line and Codex's regression test. Every main path that shares a 1-cycle with the chain was then run again with the corrected test (`chain_beside.py again`, which takes the chains and settings of the old summaries and checks that the number of main paths is the same), for each run made with the old one. On the 201 chains where the reference run exists the corrected test gives its counts exactly (224,802 such main paths: 224,013 fail and 789 are dead). The other 2,851 chains of the 5,905 table have 1,417,043 main paths that share a 1-cycle, and the corrected test passes 1,458 of them, exactly the ones the old test passed. The second 5,904 table has 87,407 (Codex counted the same number independently), and the corrected test passes none; the one-chain run has 173,426 and none passes. So no number of the tables below changes. Of the samples of the 5,906 level, the one beside the chain of value 10 is the same under both tests (2,007 main paths that share a 1-cycle, 231 pass); beside the chain of value 15, over all starts, the corrected test passes 5,826 main paths where the old one passed 5,820: the six more are dead by the search within 7 steps, and none of them lies in the part that the sample ran.

**The 5,905 level** (T = 15), exactly as in 3.8: one chain and every main path of value 21 − V that fits beside it, free or sharing one 1-cycle, with rows of 6, 5, 4 and 3 and every join, to the rows of 3.8. All 3,052 chains that 3.8 had not run (the 3,031 new ones and the 21 chains of the catalogue with 37 to 40 rows, which 3.10 had run at the 5,904 level only):

| value of the chain | chains | value of the main path | rows up to | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|
| 15 | 1 | 6 | 12 | 15,010 | 15,010 |  |  |
| 14 | 15 | 7 | 16 | 409,101 | 406,861 | 2,240 |  |
| 13 | 3 | 8 | 18 | 30,252 | 29,945 | 307 |  |
| 12 | 87 | 9 | 20 | 693,987 | 679,352 | 14,635 |  |
| 11 | 154 | 10 | 22 | 1,102,469 | 1,092,392 | 10,077 |  |
| 10 | 2,792 | 11 | 24 | 7,439,427 | 7,407,022 | 32,405 |  |
| all | 3,052 | | | 9,690,246 | 9,630,582 | 59,664 |  |

**The 5,904 level** (T = 20), first in the same way for the 201 new chains of up to 36 rows (main paths of value 26 − V to the rows of 3.8): 52,076 main paths fit, 52,004 fail the first test and 72 are dead.

Those lists stop at 30 to 34 rows of the main path, and a chain of value 10 cut open at its [4321] join is itself a main path of value 15 with 32 to 40 rows: a second chain of value 11 beside it would be T = 20, and the lists above are too short to hold it. So the 5,904 level was run again for all 3,059 chains with main paths of the record's make (rows 6/4/3, joins 321 and [4321]) and eight more rows, up to 40. `chain_beside.py` has the first test compiled for that (with the fault above when this run was made).

| value of the chain | chains | value of the main path | rows up to | main paths that fit | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|
| 15 | 3 | 11 | 32 | 849,851 | 849,816 | 35 |  |
| 14 | 15 | 12 | 34 | 633,598 | 633,598 |  |  |
| 13 | 3 | 13 | 36 | 17,959 | 17,959 |  |  |
| 12 | 87 | 14 | 38 | 564,978 | 564,943 | 35 |  |
| 11 | 154 | 15 | 40 | 1,696,088 | 1,696,026 | 62 |  |
| 10 | 2,797 | 16 | 40 | 2,474,407 | 2,474,392 | 15 |  |
| all | 3,059 | | | 6,236,881 | 6,236,734 | 147 |  |

**Two chains and no main path.** Two closed chains tied by loops are a closed tour, and the string is the tour cut at a join: T = V1 + V2 − 6 for a cut at a join of three letters, and 5 more at a [4321] join. (It is the first chain cut open as the main path with the second beside it, so most of this is in the tables above; the direct count has no limit of rows.) Values that add up to 26 are the 5,904 level: of 1,773 pairs of chains, 27 can be laid without meeting, in 105 different ways (two ways that a symmetry maps to each other count once), never sharing just one 1-cycle; all 105 fail the first test. A chain of value 10 with one of value 11 is the 5,905 level, and the 5,904 level when one of them has a [4321] join: of 430,738 pairs, 11,815 fit, in 21,129 different ways (550 sharing one 1-cycle). 20,785 fail the first test, in 338 both chains leave the shared 1-cycle from the same permutation, and the other 6 are dead.

**A chain alone, with loops.** A closed chain with loops hung on it is a closed tour as well, and the tour cut at a join of the chain is a string: T = V at a join of three letters, and 5 more at a [4321] join. A loop brings five new 1-cycles, so only the values 10 and 15 can be finished this way, and one cut answers for every cut of the chain: a finish of a chain of value 10 would be a string of 5,906, and of 5,905 when the chain has a [4321] join; of value 15, 5,905 and 5,904. (For the chains of the catalogue that is 3.13.) Of the 2,800 chains, 1,781 strand a 1-cycle and need no search, 686 are dead by the search within 100,000 steps, 9 are chains of the catalogue that 3.13 proved dead, and 319 are dead by the SAT finisher; 5 chains of value 10, with 30 to 36 rows, are left open by the SAT finisher (18 were open after one minute, 7 after ten minutes; 2 of those then had up to an hour, by the clock of a machine that ran other work beside it, and 2 more are dead, after 2.8 and 7.6 million conflicts; the other 5 had ten minutes). The three chains of value 15 are among the dead (one strands a 1-cycle, two are in 3.13), so nothing of this kind is left at the 5,905 or 5,904 level but the open chains of value 10 that have a [4321] join (3 of the 5). The open chains: `336646664666466466646664664666`, `366466646646664666466446663666`, `34666466646646666[4321]666646664666466`, `4664666466646666[4321]666646664666[4321]6666`, `36646666[4321]6666446646664666466466644666`.

**The 5,906 level** (T = 10) has main paths of value 16 − V beside the chain, which are many and short, and short main paths are slow to decide. It was run in three samples only. The 36-row chain of value 12 with main paths of value 4 in the wide make: the first 3,012 of 178,179 main paths, 2,170 fail the first test and 842 are dead. The 30-row chain of value 10 with every main path of value 6 of the record's make with up to 12 rows: 9,232 main paths, 7,514 fail the first test and 1,718 are dead. The 33-row chain of value 15 with main paths of value 1 of up to 8 rows, the first 391 of 5,040 starting permutations (the run was stopped there): 1,542 cases pass the first test; 97 of them are the single row `6`, which is a loop cut open, so that the structure is the chain alone with loops and dead by the paragraph above; the other 1,445 are dead. In all three samples a few cases were open after 3 to 10 seconds of the SAT finisher and died in a pass of 300 seconds.

**Stored strings as closed tours.** The same view gives a check of every string we have: if the step from its last permutation back to its first is lighter than its heaviest step, the closed tour cut at the heaviest step is a shorter string. `closed_chains.py closing` finds no such string among 5,168 strings (the corpus, the known strings and the string files of this branch): the strings of 5,905 have a heaviest step of 4 and close with 6 or 7, those of 5,906 have 3 or 4 and close with 5 to 7, and the strings of 5,907 and 5,908 close with at least their heaviest step.

### 3.17 Chains that gain less than 4, and chains that cost

3.16 stops at value 10 because the number of closed chains grows quickly as the value falls. The same lister (`closed_chains.py list`) gives every closed chain of value 7 or more with up to 32 rows (1,121,049,955 steps, 28,621 closing main paths, 487 chains, of which 296 have value 7, 166 value 8 and 5 value 9; the other 20 are in 3.16), and every closed chain of value 4 or more with up to 26 rows (202,621,933 steps, 28,202 closing main paths, 594 chains: 476 of value 4, 25 of value 5 and 80 of value 6). The catalogue of repeated units had 13 of the 467 chains of value 7 to 9, and 3.12 had 10 of the 80 chains of value 6 and 11 of the 476 of value 4. A chain of value V in place of a loop changes T by V − 6: value 7 to 9 gains 1 to 3, value 6 is free, value 5 costs 1 (the whole 3-cycle is the smallest) and value 4 costs 2.

| value | chains | rows | the shortest |
|---|---|---|---|
| 4 | 476 | 10: 1, 12: 1, 18: 4, 20: 6, 22: 10, 24: 73, 26: 381 | `3666636666` (10 rows) |
| 5 | 25 | 5: 1, 25: 24 | `66666` (5 rows) |
| 6 | 80 | 22: 2, 24: 10, 26: 68 | `3664666466366636663666`, `4466466646644664666466` (22 rows) |
| 7 | 296 | 21: 3, 23: 3, 25: 4, 27: 16, 29: 62, 31: 208 | `346664666466646636666`, `363666466646646664666`, `364666466646664636666` (21 rows) |
| 8 | 166 | 16: 1, 24: 1, 26: 1, 28: 5, 30: 9, 32: 149 | `4666466646664666` (16 rows) |
| 9 | 5 | 27: 1, 31: 4 | `446664666446664666446664666` (27 rows) |

(Rows: number of chains.) 871 of the 1,048 strand no 1-cycle, 294 have a four-letter join, and 102 have a symmetry of their own (a unit walked several times, or the chain is its own mirror image).

**Beside a chain that gains 1 to 3**, exactly as in 3.8 and 3.16: one chain of value 7 to 9 and every main path that fits beside it, free or sharing one 1-cycle, with rows of 6, 5, 4 and 3 and every join, to the rows of 3.8. The 5,905 level needs a main path of value 21 − V, the 5,904 level one of value 26 − V. Both runs were made with the compiled first test before its correction; the main paths that share a 1-cycle were run again with the corrected test, and the numbers below are the corrected ones. One case passes only with the corrected test, the only one in all the runs that were replayed (3.16 has the others): `66664666463664666466636666` from permutation 2982 beside the chain `364666466646646664466646666[4321]6666` at the 5,905 level. It is dead after 2 steps of the search.

| level | value of the chain | chains | value of the main path | rows up to | main paths that fit | sharing a 1-cycle | fail the first test | dead | open |
|---|---|---|---|---|---|---|---|---|---|
| 5,905 | 7 | 296 | 14 | 30 | 950,027 | 122,406 | 932,890 | 17,137 | 0 |
| 5,905 | 8 | 166 | 13 | 28 | 775,899 | 137,515 | 735,454 | 40,445 | 0 |
| 5,905 | 9 | 5 | 12 | 26 | 66,427 | 14,803 | 57,746 | 8,681 | 0 |
| 5,905 | all | 467 | | | 1,792,353 | 274,724 | 1,726,090 | 66,263 | 0 |
| 5,904 | 7 | 296 | 19 | 40 | 11,126 | 1,165 | 11,118 | 8 | 0 |
| 5,904 | 8 | 166 | 18 | 38 | 10,352 | 506 | 10,205 | 147 | 0 |
| 5,904 | 9 | 5 | 17 | 36 | 1,605 | 489 | 1,605 | 0 | 0 |
| 5,904 | all | 467 | | | 23,083 | 2,160 | 22,928 | 155 | 0 |

Nothing works and nothing is open. A chain with a symmetry of its own meets a main path in the same way under each of its symmetries, so for those chains "main paths that fit" counts a structure more than once.

**Two chains and no main path** (as in 3.16, each different structure once). Values that add up to 21 are the 5,905 level, and 3.16 has 10 + 11. The other sums, over all chains of both lists and of 3.16: of 5,613 pairs of chains 917 fit, in 2,219 different ways (73 sharing one 1-cycle).

| values | pairs that fit | structures | sharing a 1-cycle | fail the first test | leave the shared 1-cycle from one permutation | dead | open |
|---|---|---|---|---|---|---|---|
| 6 + 15 | 98 | 259 | 1 | 256 | 0 | 3 | 0 |
| 7 + 14 | 755 | 1,863 | 68 | 1,860 | 1 | 2 | 0 |
| 8 + 13 | 31 | 43 | 0 | 43 | 0 | 0 | 0 |
| 9 + 12 | 33 | 54 | 4 | 54 | 0 | 0 | 0 |

## 4 Reading of the results

- The 3-cycle is the part that works. It costs 1, so two of them need a main path of value 12 for 5,906 and of value 17 for 5,905. Main paths of value 12 exist from 20 rows and those are easy to finish; the shortest of value 17 has 31 rows, and none of the 7,098 passing cases on palindromes of value 17 has any finish.
- The 16-row chain gains 2 but takes 88 1-cycles in a rigid shape. Beside a main path almost nothing passes the first test, six of them leave no room for a main path of value 4, and what passes is refuted quickly, also at the 5,907 level (3.6, 3.7). We have no string with a 16-row chain at any length.
- So the new strings widen the stock at 5,906 (and show that the census rule "every hung part is a whole 2-cycle" is not a law), but in this make they do not open a way to 5,905.
- What stops everything else is the first test. A closed chain takes many 1-cycles in a rigid shape, and beside it, or beside it and a main path, some 1-cycle is left that no loop can reach. That holds for the chains that gain (3.6 to 3.10), for those that are free or cheap (3.12), and near the record's own main paths (3.11): of the millions of placements listed, a few thousand pass the first test and none of those has a finish.
- The complete list of 3.16 takes away the doubt that the catalogue of repeated units was too narrow. There are a hundred times as many chains that gain 4 or more (3,059 against 28, to 40 rows), and they fail in the same way: beside a chain of 29 to 40 rows almost every main path leaves a 1-cycle that no loop can bring, and of a million main paths the few thousand that pass the first test are refuted quickly.
- All of this keeps the rule that a hung part meets the rest in one 1-cycle. Loops that are crossed three times, which reach the 1-cycles no hanging loop can, are [issue 117](https://github.com/richardms/superperm-search/issues/117).

## 5 Tools

| file | does |
|---|---|
| `parts.py` | `Chains(text)`: every placement of a closed chain (`mirrored=True`: and of its mirror image); `touching`, `floating`; `tree_problem` (any finish, floating chains as one vertex); `chain_pairs`, `pair_problem`, `lift` (finish in pairs under a symmetry); `build` (the string); `actions`, `stabiliser`, `involutions` (the 10,080 symmetries on 1-cycles) |
| `pal_chain.py MODE KMAX VMIN CHAIN OUT` | compiled list of the palindromes of value VMIN, VMIN + 5, ... with at least one placement of the chain left (`touch`, `float`, `pair`) |
| `paths_of_value.py VALUE MMAX OUT` | every main path of one value, no symmetry asked (from `every_path/allpaths.py`) |
| `chain_verdicts.py one\|pairs\|harvest\|any ...` | verdicts: one chain with any finish; mirror pairs with a finish in mirror pairs (optionally with barred symbols; `chains=TEXT[,TEXT]` for other chains than the 16-row chain and the 3-cycle); every search order; the cases of a pairs run for any finish |
| `two_chains.py CHAIN` | two chains without a main path: packing facts, classes, verdicts, centre loops |
| `ring_centre.py RINGS OUT ...` | a ring as the centre with swapped pairs of chains |
| `beside.py NCHAINS VALUE MMAX OUT` | the chains laid first: classes of sets of pairwise disjoint placements, every main path of one value that fits beside a set (`free_paths`, with the bound table `gtable`), the finish problem of any set of walks (`problem`), verdicts; `beside.py only NCHAINS NTHREE OUT` for chains and 3-cycles without a main path |
| `one_change.py list OUT_PREFIX`, `one_change.py two IN OUT CAP SAT_SECONDS` | the main paths one change away from the known main paths of 5,905, by value; two whole 3-cycles beside any main path, any finish |
| `cut_open.py count`, `cut_open.py run OUT CAP SAT_SECONDS` | the chains of the catalogue cut open at every join of a unit: the main paths by value, and their finish with loops |
| `small_chains.py N K MMAX NCHAINS` | the scale model: every main path of value K at small n with NCHAINS whole 3-cycles in place of loops, any finish |
| `chain_flips.py STRINGS OUT` | four-loop flips on a finish with closed chains (`Root`) or with loops that meet the main path twice (`RingRoot`); writes one string a new class |
| `closed_chains.py list MMAX CMIN OUT [PART NPARTS]`, `classes OUT LISTED...`, `alone OUT CHAINS`, `closing STRINGS...` | every closed chain of the record's make with a value of CMIN or more and up to MMAX rows (compiled, the search of `every_path/allpaths.py` without its first test); one text for a chain and its mirror image, with the 1-cycles it strands; the chains as main paths for a finish with loops alone (for `long_palindromes/decide.py`); the check of stored strings as closed tours |
| `chain_beside.py beside CHAINS OUT TARGET ...`, `fit CHAINS OUT SUMS`, `pairs FIT OUT` | one chain at a time with every main path of the value that makes TARGET (`make=wide` or `record`, `plus=P` for more rows), the first test compiled, only the passing cases written; the pairs of chains that fit together without a main path, and their verdicts |
| `read_back.py STRINGS` | reads a string as main line and excursions, independent of the rest |

To find structure A again (about a minute):

    echo '{"route": "66664666466466646666", "rows": 20, "value": 12}' > /tmp/p20.jsonl
    python experiments/chain_parts/chain_verdicts.py pairs /tmp/out.jsonl 2e5 1 10 1 1 /tmp/p20.jsonl

## 6 Data

- `strings.jsonl`: the strings, with their make.
- `strings_flips.jsonl`: the seven flip relatives of 3.15, with the stored string each comes from (`flipped_from`) and the number of loops changed.
- `strings_one_change_5906.jsonl`: the 14 strings of 3.11 (the record's main paths with one join a letter longer; not new in substance).
- `verdicts.jsonl.gz`: one line for every case that passed the first test, in every run above (`run` names the run; `chain_start` and `starts` are the permutations the chains' walks start from, as `parts.Chains(text).by_start`). The lines come from the first versions of these tools, which were scripts outside the repository; the tools here were checked against them (same cases and verdicts on the 20-row palindrome, on the 63 smallest rings and on the 14 classes of two chains, and the same counts of the lister on three runs).
- `catalogue_u22.jsonl.gz`: the 2,518 closed chains of 3.10 and 3.13 (unit, turns, rows, value).
- `closed_chains_to_40.jsonl.gz`: the 3,059 chains of 3.16, one a line: the text cut at a 321 join, rows, value, four-letter joins, whether the catalogue has it, its 1-cycles and the 1-cycles it strands.
- `closed_chains_counts.json`, `closed_chains_verdicts.jsonl.gz`: the totals of the runs of 3.16 and one line for every case that passed the first test (`run` names the run; for `alone_with_loops` one line a chain).
- `low_value_chains.jsonl.gz`: the 1,048 chains of 3.17 (value 4 to 6 with up to 26 rows, value 7 to 9 with up to 32), one a line as in `closed_chains_to_40.jsonl.gz`, with the number of symmetries of the chain's own walk.
- `low_value_counts.json`, `low_value_verdicts.jsonl.gz`: the totals of the runs of 3.17 and one line for every case that passed the first test.
- `small_n.json`: the counts of the scale model at n = 6 (3.14).
- `counts.json`: the totals of every run, checked against the lines by the tests. For the runs of `beside.py` (3.6, 3.8) the cases that fail the first test are counted there (`fail_the_first_test`) and have no line.

## 7 Not done

- A string of 5,907 with a mirror pair of 3-cycles: the palindromes of value 7 with 26 to 35 rows (4,902 with 26 to 33 rows) were run in samples only (3.2), and on the short ones the search leaves nearly every case open.
- Main paths without a symmetry and two or more 3-cycles: no finisher of ours decides them at these lengths ([the wall](path_pieces.md)).
- Other makes of main path (rows of 5, other joins, end parts as in the record) were tried for a mirror pair of 3-cycles only (3.2).
- Chains hung on chains. Closed chains of small cost that are no repeated unit (61 chains of value 4 with 11 and 13 rows in the census of 12 Dec), and the chains of 3.12 beside main paths that are no palindromes.
- Pairs of the chains of 3.16 with a main path beside them (3.9 has the pairs of the 87 chains known then), three and more different gaining chains together, chains of value 10 and more with more than 40 rows, of value 7 to 9 with more than 32 and of value 4 to 6 with more than 26 rows that repeat no unit.
- The 5,906 level with a chain that gains: three samples only (3.16). The 5 chains of value 10 that the SAT finisher leaves open alone with loops (3.16) are main paths of 30 to 36 rows without a symmetry, [the wall](path_pieces.md) again.
- Main paths of small value beyond the rows given in 3.9 and 3.10 (a main path of value 2 or less can be long; the room is the only limit).
- One 3-cycle tied on by loops beside the main paths of value 16 that are no palindromes: most cases need the SAT finisher (about 45 cases a main path, 1,388 main paths to 36 rows).
