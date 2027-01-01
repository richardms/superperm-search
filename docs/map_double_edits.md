# Double edits on the second 5,905 family

**No 5,904 string was found.** The useful change was to regrow both ends of a path. On 64,029 of 64,065 distinct score-23 paths this changed how many whole 3-cycles could still be inserted. The new combinations generally left fewer ways to finish. Raising the score made that coverage problem worse.

This extends [the second-family study](map_second_family.md) using the same 250 starts, row encoding, tree-of-pieces model and exit check. A ring is a rotation class of permutations. The main path already covers some rings. Every remaining ring needs at least one usable piece. Even when every ring has a candidate, those pieces may be mutually incompatible. Only a single reconstructed string containing every permutation counts as a result.

## Which edits helped?

Each configuration uses every start. A check below means a legal non-seed spelling, counted once up to reversal within a start and configuration. The same spelling can occur from several starts. Across the 14 configurations there were **2,380,518 checks**. No ordinary finish reached the solver limit.

| Modes | Change | Score | Checks |
|---|---|---:|---:|
| 0 and 1 | Two short fragments with fixed boundaries, opposite changes or both neutral | 23 | 0 and 49,634 |
| 2 and 3 | Two individual rows with relabelling, opposite changes or both neutral | 23 | 0 and 48 |
| 4 | Remove 11 or 15 rows per end, regrow up to 13 or 17 | 23 | 88,200 and 227,422 |
| 5 | Remove 11 per end, regrow up to 14 | 23 | 234,706 |
| 6, 7, 8 | Grow one improving arm to at most 13, then the other to at most 11 | 22, 21, 20 | 126,938, 401,815, 1,129,301 |
| 9 and 10 | Remove 15 per end, regrow up to 17 | 24 and 25 | 44,370 and 164 |
| 11 and 12 | Remove 11 per end, regrow up to 14 | 24 and 25 | 71,760 and 6,160 |

### Interior moves

Leave at least four unchanged rows between edits. Mode 0 allows a collision with a ring released by the other edit. It considers intervals of up to six rows, using the existing short-fragment library at fixed boundary states. It found no positive half of a compensating pair. Mode 1 found 1,593,597 legal neutral pairs before removing seeds and duplicates. Mode 2 allows the intervening rows and suffix to relabel. None of 1,178,094 proposed opposite changes survived replay. Mode 3 had 49 legal neutral pairs. Neither neutral control changed the number of available whole 3-cycles.

### End moves

Keep the middle fixed. Include the cost of its boundary join, reverse to grow the left arm, then replay each complete path to detect collisions. Each additional row can gain at most one point, so a partial arm can stop once it cannot reach the required score even with perfect remaining rows. For score 23 one end must improve and the other must give back the same amount. At 24 and 25 both ends must change but the net gain can be positive. At lower scores the improving arm is fixed before enumerating its partner.

| Score-23 configuration | Distinct up to reversal | At least three whole 3-cycles available | No individually uncovered ring with ordinary pieces |
|---|---:|---:|---:|
| Remove 11, add up to 13 | 10,540 | 36 | 0 |
| Remove 15, add up to 17 | 43,905 | 7,231 | 35 |
| Remove 11, add up to 14 | 30,700 | 683 | 0 |
| Union | 64,065 | 7,878 | 35 |

The union removes overlaps across starts and configurations. Just 36 retained the original count of 14 whole 3-cycles. All other counts were at most seven. The ordinary lower-score screen kept 35, 599 and 570 distinct spellings respectively at 22, 21 and 20 with no uncovered rings and enough whole 3-cycles. None finished. Scores 20 and 21 received only the ordinary check in this experiment.

## Broader closed-chain check

The available budget for closed pieces is the main score minus 20. A closed walk of value V costs 6 − V. Ordinary pure loops are free and whole 3-cycles cost one. Use the rotation and row bound from [the earlier scan](map_second_family.md) to enumerate individual placements that fit, disallow repeated rings and reserve the main's exits. This tests the same tree model. It does not cover arbitrary superpermutations.

At score 23, reuse the earlier checker. Every exceptional placement found cost at least two, so at most one fits. For scores 22, 24 and 25, first test the union of all individually available pieces. A missing ring rules out that fixed path in this model. When all rings are covered, choose exceptional pieces in increasing index order, contract each after its forest check and spend the remaining points on whole 3-cycles. The solver checks the exits of all selected pieces together. At most two exceptional pieces fit for these budgets. A nonstandard placement of value five or higher, a potentially affordable longer join or a limit would make the affected result incomplete. None occurred.

| Score | Distinct paths | Paths admitting alternatives | Alternative placements | Fewest rings left uncovered even with alternatives |
|---|---:|---:|---:|---:|
| 22 | 16,037 | 3,079 | 23,090 | 0 |
| 23 | 64,065 | 6,918 | 27,109 | 0 |
| 24 | 17,757 | 1,871 | 3,797 | 6 |
| 25 | 1,412 | 56 | 56 | 9 |

This checks **99,271 distinct paths** with 54,052 alternative placements counted across paths. At score 22 just 35 paths passed the expanded coverage check. At 23 the scan found a value-three chain spanning **98 rings on 176 paths**, a size absent from the previous study. The other exceptional sizes were 68, 73, 78 and 88 at value three and 54 and 64 at value four. No path gave a finish.

These results argue against simply increasing the score or repeating the same end edits. A next experiment could reserve the last available way to cover each vulnerable ring before growing the second arm. Measure how many different starts yield full coverage and how many survive the exact compatibility check at equal cost.

## Reproduce offline

Run in `experiments/map_elites` with Python 3 and a C++17 compiler. Keep assertions enabled.

```
python build.py --double
python build.py --chains
python build.py --extra
python double_replay.py
python double_replay.py --all
```

The short replay reconstructs a known 5,905 string with both paid 3-cycles forced through the new recursion and checks all 5,040 permutations in the actual word. It also compares the first block for each configuration. The full replay runs 126 edit blocks, 102 score-23 chain blocks and 90 further chain blocks. Each line of the manifest contains the arguments and the SHA-256 of newline-terminated output. The score-23 paths are ordered by missing count, then descending whole-cycle count, then spelling. The other three path lists use lexicographic order. The manifest checks all four lists separately. Export lines used to rebuild those lists are excluded from the original edit-output digest.

The local cache in `double_replay/` uses a digest of the inputs, sources and three executables. Changes to those files start a separate replay. A `PAUSE` file in the experiment directory or the request file identified by `PCSHARE_REQUEST` stops the replay between blocks. Resume with the same command. Inspect any pending output on a digest failure before retrying. No account or remote job is needed.

For this report all saved blocks and path lists were verified. The first block of each configuration and chain list was replayed on Windows. The score-22, 24 and 25 edit lists were also regenerated locally. The remaining chain scans were verified from saved evidence.
