# Stage 8 at its open pairs only

GitHub issue 246 (28 to 31 December 2026, Claude; Richard's PC and own container). Programs: `experiments/open_pairs/`. Data: `data/open_pairs/`. Tests: `tests/test_open_pairs.py`.

In Stage 8 the main path, seven complete closed pieces, one other closed piece (the companion) and B pure loops share the 720 1-cycles. After the finished searches, including those reported in issue 12, the [option table](n7_restrictions/mixed_current.md) leaves 286 options with an ordinary main. They lie in 87 pairs r:m, where r is the number of rows of the main and m its number of marks. These searches list every main at one of those pairs and nothing else, and try to finish it.

**49 of the 87 pairs, with 88 options, have no finish at 5,904.** 38 pairs with 9 to 36 rows and 198 options are left, 79 of them with a four on the companion.

| Rows of the main | Pairs | Options | Mains listed | Finishes |
|---|---:|---:|---:|---:|
| 81 to 96 | 17 | 34 | 0 (none has room) | - |
| 50 to 76 | 19 | 28 | 1,915,157 | 0 |
| 42 to 49 | 8 | 17 | 545,572 | 0 |
| 37 to 41 | 5 | 9 | 121,244 | 0 |

This is provisional. It rests on the option table with the searches reported in issue 12, on the published chain row and on the reductions in the [overview](n7_restrictions/README.md). No second program has repeated a whole run. `check_current.py` does not count these results yet.

## The test that makes it fast

Give every 1-cycle off the main a weight of at least 0, so that no insertion circle weighs more than 1. A main of r rows leaves 97 - r rows and loops outside the seven complete pieces. Each of them lies on one insertion circle, so it takes a weight of at most 1. A complete piece takes at most the weight of its support. So a main can be finished only if the sum of all weights is at most

    97 - r + the seven largest weights of supports that meet the main at most once.

The same holds for the first i rows of a main, with i in place of r, whatever follows. The best weights solve a linear program, and a primal-dual method comes close in about 0.3 ms. Any weights give a valid test, so they need not be the best. A further row of weight u uses up 1 - u of what is left, so one set of weights serves many longer prefixes.

The program has to be solved properly. A few rounds of dividing each weight by its fullest circle end about 3 units short of the best, and the test then drops almost nothing.

The other tests on a prefix are older: the published chain row, the union of the supports still possible, and seven supports that fit two at a time. They are described at the top of `open_pairs.cpp`.

## The finish test

`finish.cpp` takes a main with room and goes through the sets of seven complete supports that join it without a cycle, with new weights after each of the first two supports. For each number B of loops in the option table it looks for the companion: a closed chain of 97 - r - B rows that, with B pure loops, joins all pieces into one tree and takes every 1-cycle that is left. It starts at the free 1-cycle with the fewest rows and loops through it, and drops rows that waste more than the weights allow. A search that reaches 5 million rows would be reported as open. None was.

| Pair | Mains | Sets of seven left by the weights | Companion searches | Rows |
|---|---:|---:|---:|---:|
| 42:228 | 12,864 | 374,387,470 | 1,123,060,383 | 2,029,863,708,419 |
| 43:233 | 30,096 | 487,569,976 | 975,127,138 | 589,497,831,495 |
| 44:238 | 110,306 | 934,086,803 | 934,086,803 | 202,169,157,117 |
| 45:244 | 24,321 | 155,094,088 | 465,279,766 | 58,423,821,945 |
| 46:249 | 51,788 | 136,358,570 | 272,716,459 | 13,883,825,283 |
| 47:254 | 188,830 | 197,588,721 | 197,588,721 | 4,551,073,393 |
| 48:260 | 40,163 | 24,001,078 | 72,003,074 | 525,224,615 |
| 49:265 | 87,204 | 10,499,369 | 20,998,701 | 137,071,839 |
| 50:270 | 292,048 | 6,679,695 | 6,679,695 | 42,421,954 |
| 51:276 | 61,514 | 261,617 | 784,851 | 5,371,564 |
| 52:281 | 126,916 | 63,610 | 127,220 | 762,352 |
| 53:286 | 415,243 | 16,706 | 16,706 | 10,242 |
| 54 to 70 rows, 13 pairs | 1,019,436 | 0 | 0 | 0 |

At 73:394 and 76:410 no main has room. From 54 rows on the weights of the main alone decide every case, so those pairs do not need the searches of short companions.

## A faster finish test for 41 rows and fewer

The number of sets of seven and the work for each companion both grow as the main gets shorter. `finish_groups.cpp` answers the same question as `finish.cpp` with a stronger bound, and with one set of weights for many sets at once.

The new rows follow on from each other, and everything is covered exactly once. Take

- a weight w for every missing 1-cycle and one for every component (the main with the complete pieces joined to it, or a piece not yet joined),
- a number u for each of the 840 join blocks. A block holds six ends and six starts, and a join leads from an end to a start of its block,
- a number h of at least 0 for every end and start of one 1-cycle in the same block, because a row may not start in the 1-cycle where the last one ended.

Round the closed companion the u cancel. The companion and the B loops together with the missing 1-cycles and the components form a tree, so they meet them (number of missing 1-cycles + number of components + B) times. With t = 97 - r - B rows, Q the largest value of a row, L the largest loop and m the smallest weight or 0, a finish needs

    sum of w over the missing 1-cycles + the least w on each component + m B  <=  t Q + B L.

The value of a row is the sum of its w, plus u at its end, minus u at its start, plus what the h of its first block allow. The header of `groups.hpp` gives it in full. Any values give a valid test. A primal-dual method proposes them in floating point, and whole numbers decide.

Only the left side depends on the set of seven. So one set of weights is compared with up to 300,000 sets, and the solver works on the 300 with the most room. A row that wastes more than any set left can afford is dropped for good. When the weights stop getting better, a large rest is split by one of its supports. A small rest goes to the companion search, where every row costs what it wastes under the same weights (`priced.hpp`).

| Pair | Mains | Sets of seven, over all numbers of loops | Companion searches | Rows | Leads or open |
|---|---:|---:|---:|---:|---:|
| 37:201 | 8,048 | 3,748,217,100 | 993,028,951 | 572,997,867,279 | 0 |
| 38:206 | 30,831 | 4,472,574,156 | 315,196,513 | 67,885,339,964 | 0 |
| 39:212 | 7,311 | 2,428,142,106 | 445,918,663 | 254,158,765,841 | 0 |
| 40:217 | 16,037 | 2,156,333,222 | 102,624,099 | 10,163,747,943 | 0 |
| 41:222 | 59,017 | 2,513,483,078 | 17,388,415 | 1,186,662,775 | 0 |

37:201 took 5 hours and 47 minutes on 11 threads of the PC, 39:212 4 hours and 20 minutes on 11 threads and later 3 or 4, 38:206 an hour and a half on 10 or 11 threads after half an hour on one, the other two 1 hour and 31 minutes on 3 threads of a container. The first 24 mains of 37:201 were run on both machines. Both go through the same number of sets of seven in all 12 files and find nothing. The numbers of companion searches and rows differ in 11 of the 12 files, mostly by a few per cent, at most by 30% and 45%, because the two builds round the proposed weights differently and so leave different sets to the searches. The same comparison of 1,968 mains of 38:206 in 123 files gives the same mains, sets of seven and results in every file, and rows that differ by 0.4% in total.

## The long pairs

At 81 to 96 rows not one main has room: the searches never reached the last row of any target. The eight pairs of 81 to 87 rows took 292 billion prefixes and the nine of 88 to 96 rows 152 billion. The work is very uneven. One of the 8,192 parts of the first run, number 5788, took 60 billion prefixes. It was cut into 8,000 pieces (`SPLIT` in `open_pairs.cpp`), of which the largest took 10 billion.

## Fifteen more pairs, if the reports are not used

Without the companion searches reported in issue 12, 15 more pairs are open: 59:318, 60:323, 61:328, 61:329, 62:333, 62:334, 63:338, 63:339, 64:343, 64:344, 65:348, 65:349, 66:353, 66:354 and 67:358. No main with room was found at any of them, so these pairs are empty whatever companions are allowed. The search took 482 billion prefixes. One of its 2,048 parts, number 1735, was cut into 8,000 pieces.

## Checks

- `plant.cpp` hides a random companion with loops among random pieces. All 700 with 4 to 22 rows and up to 8 loops were found since the change to whole numbers. Longer trials, from 23 rows on, ran out of time and say nothing.
- `check_finish.py` is a second program in plain Python with another solver (HiGHS). It agrees on 131 mains, 43 of which reach companion searches.
- HiGHS also agrees on which of 84 mains have room.
- Codex confirmed the option list, and showed with whole-number certificates of its own that all 683 archived mains at 73:394 and 76:410 are dead (issue 246).
- The enumerator gives the same counts as `short_companions.c` at 28:153, 35:190 and 43:233. It finds the leads of Stage 8 stored at 28:150, 31:166, 37:198, 40:214 and 41:220.
- 2,898 pieces of part 5788 were searched on both machines. All agree on the result, and 2,754 files are the same to the byte. The others differ slightly in the number of prefixes, because the weights come from floating-point steps.
- `plant_groups.cpp` hides a random companion with loops the same way and runs the faster test. Of 1,828 with companions of 8 to 24 and 56 to 62 rows, 1,677 were found, 151 reached the 5 million rows of the companion search and none was lost.
- The faster test goes through the same sets of seven as `finish.cpp` on four mains (302,196 sets).
- `check_groups.py` is a second program in plain Python. It works out the rows, blocks, supports, sets of seven and all sums again from the definitions, and confirms every set of weights that the faster test used on a whole main at 39:212: 9,662 sets of seven with three numbers of loops each.
- `check_parts.py` checks receipt structure, recorded counts and run/part identity for new-build files. It detects copied/swapped indexed receipts and missing listed mains. It does not check that the reported traversal was actually performed. The archived runs above predate indexed receipts; the two original PC long-run archives do not even have a run header. The stored runs of `finish_groups.cpp` (versions 1 and 2, commits c5e2725, c6ba414 and 1e8410e) have a run line but no index either and need `--legacy`. The present version 3 writes the index. The test itself is unchanged.

## What is not covered

- The lists of mains, and all parts of the other searches except numbers 5788 and 1735, come from an earlier build. It compared floating-point sums with a margin of 0.01. The finish test and those two parts compare whole numbers. For mains of at most 76 rows that build listed every main that passes the two support tests. The current one also drops mains without room, so it gives shorter lists: at 43:233 it lists 29,295 of the 30,096, at 44:238 98,059 of the 110,306. To get the lists with the hashes of `mains.tsv.gz`, use the first version (commit 385ee3d).
- The searches cover ordinary mains. The five options with a four on the main belong to Stage 7.
- The pairs of 36 rows and fewer. At 36:196 (3,206 mains) six mains took 12 minutes on one thread and the seventh was not done after half an hour. The work at 35:190 is very uneven. At 34 rows and fewer a main has too many sets of seven for this program. Ruling out sets when only two supports are placed gave nothing at 32 rows. For mains of at most 34 rows, companions with a four would need a program of their own.
- Of the 7,021 result files of 43:233 and 44:238, 21 pairs with support sets to test have identical counts (found by Codex). The 42 groups of mains were run again from the ordered lists: all 21 pairs came out identical again, and none of them shares a main, so the files are no copies. In six of the 42 groups the Linux build tested one or two support sets more than the Windows build, because the two round the proposed weights differently. Each exclusion is compared in whole numbers in both.

## Data and replay

`data/open_pairs/parts.tsv.gz` has a line for every part file: prefixes, prefixes dropped by the two support tests, and the ends and mains at each pair. The runs `short` and `middle` listed the mains of 70 pairs with at most 76 rows, `long81`, `long88` and `part5788` are the long pairs, `extra` and `part1735` the fifteen more. `finish.tsv.gz` has a line for every file and pair of the finish test, `groups.tsv.gz` one for every file of the faster test, `mains.tsv.gz` the number of mains and a hash of the sorted list for each pair. `m42_ordered.txt.gz`, `m43_ordered.txt.gz` and `m44_ordered.txt.gz` hold the mains of 42:228, 43:233 and 44:238 in the order of the finish test, 4, 20 and 20 for each file, so they fix which mains belong to which line. `m37_ordered.txt.gz` to `m41_ordered.txt.gz` do the same for `groups.tsv.gz`, with 2 mains for each file at 37 rows and 16 at the others.

```
cd experiments/open_pairs
MAINS=1 ./open_pairs 50:270,51:276 THREADS OUT 256 0 256
./finish MAINS THREADS OUT CHUNK
./finish_groups MAINS THREADS OUT CHUNK
python check_parts.py finish OUT MAINS CHUNK
```

New-build receipts include the part/chunk number and (for main enumeration) listing mode.
Their run version is different: use a **new output directory** for new builds,
and the original binary for resuming existing runs; do not rewrite old receipts.
New builds also reject weighted look-ahead at or before root generation
(`LF <= ROOTS` unless `PLAIN=1`), which can duplicate or renumber roots.
The normal setting `LF=44` is unaffected for ROOTS=8 or 14.
For an explicitly legacy structural check of earlier files, use:

```
python check_parts.py parts OLD_OUT PARTS --legacy --listing
python check_parts.py parts OLD_LONG_OUT PARTS --legacy --counts-only
python check_parts.py finish OLD_OUT MAINS CHUNK --legacy
```

Legacy hashes/manifests and independent replay remain separate checks: legacy
files cannot bind the body to a specific part, and pre-header files cannot bind
it to a run. The check compares the recorded run headers; it does not recompute the run digest
from its original parameters or independently attest the calculation. Neither
mode is a proof of a traversal or an exclusion on its own.
