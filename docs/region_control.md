# Controls for region re-solves: freeing whole 1-cycles of near-shortest strings

GitHub issue 191 (27 December 2026, Claude, own container only). Finished. Re-solving a region is a far stronger move than re-solving a window (issue 189), but a sweep of regions still says little about whether a shorter string is near. At five symbols each of ten strings of 154, one letter above the shortest, becomes a shortest string of 153 by re-solving the right set of only 3 to 9 of its 24 1-cycles. Yet the sweep, one region grown at random from each 1-cycle, shortens none of them with regions of up to 4 1-cycles and one with regions of 6, also when joins of every length are allowed. At six symbols the standard 873 survives all 120 regions of 20 of its 120 1-cycles, and no single re-solve of fewer than 37 of them can turn it into a close known string of 872 by that string's own order of first occurrences. Regions of 13 of the 120 1-cycles (11%, as in the December sweep of the record) shorten two of the seven strings of 873 to 880 (879 to 878 and 880 to 879), and none reaches 872. The region sweep of December on the record (regions of about 80 of its 720 1-cycles, 11%) is the same kind of test, so its finding nothing shorter is weak evidence that no 5,904 is near the record.

## Question

The overnight sweep of 6 to 7 December (`experiments/resolve_sweep.py` with `superperm/resolve.py`, CP-SAT) took the 85 strings of 5,905 then stored and re-solved 580 regions of about 80 of the 720 1-cycles each (560 permutations, 11% of all): none got shorter, and 298 regions were proved to have no shorter re-solve within 90 seconds. A region re-solve frees every permutation of the chosen 1-cycles and keeps the rest of the route as fixed pieces, which may then be joined again in any order. So unlike a window of issue 189 it can change the order of the whole string. As in issues 182 and 189, the sweep means something only if the same move shortens strings that are known not to be shortest.

## The move

`experiments/region_control/region.py`, our own code with PySAT in place of CP-SAT. The regions are those of `superperm/resolve.region_around`: grown at random from a seed 1-cycle over 1-cycles that share a 2-cycle (a 2-cycle is the hop symbol and the cyclic order of the other symbols). The nodes are the freed permutations, the kept pieces and one dummy node for the two ends of the string; joins take at most 4 letters, as in the sweep. The question is whether some order of all nodes gives a string at least one letter shorter:

- an assignment bound first (the Hungarian method, every node one successor, no subtour constraints): when even that is too long the answer is "none" at once, and every join whose reduced cost alone does not fit is dropped;
- then a SAT model (CaDiCaL): exactly one successor and one predecessor for every node, the letters beyond one per join counted by a cardinality constraint (a modulo totalizer: the plain totalizer took 24 million clauses for a region of 30 1-cycles at six symbols and ran out of memory), and every subtour of a solution cut away until one tour is left. Since issue 230 the tools can encode the same constraint with the k-simplified modulo totalizer instead (`card="kmtotalizer"`, or `--card kmtotalizer` in `lagrange_sweep.py` and `price_walk.py`): on the two regions of issues 222 and 226 that needed the most memory, the budgets took 9 to 13 times fewer clauses (the table in issue 230). Both encodings give the same answers (`tests/test_card_encoding.py`); every run stored before used the modulo totalizer, which stays the default.

An answer "none" is a proof for joins of at most 4 letters. `sweep` takes one region for every 1-cycle as its seed (the region depends only on the seed and the size), takes every shorter string it finds and repeats until a whole pass changes nothing. Each region gets 60 seconds; a region that runs out of time counts as undecided only if it does so in the last pass, since a later pass tries it again. Checks in `tests/test_region_control.py`: the re-solve agrees with trying every order of the nodes at four symbols (joins of 2, 3 and 4 letters), the assignment bound with trying every assignment, and the sweep ends where no region shortens.

## Strings

The start strings of issue 189: greedy strings (seed 1, ten at five symbols), the first ten different strings of 154 and of 155 letters from short runs of the whole-string annealer (`near_n5_154.txt`, `near_n5_155.txt`), and at six symbols the standard 873 (`recursive_superperm(6)`, `std_n6_873.txt`) with six annealer strings of 875 to 880 (`near_n6.txt`, the 873 first). The files are copied into `data/region_control/`.

## Results

| Symbols | Strings | 1-cycles freed | Joins of at most | Lengths at the end (count) | Shorter | Reached the shortest | Regions | Proved | Undecided |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| 5 | 10 greedy strings | 2 of 24 (8%) | 4 | 155, 158, 159 (3), 160, 161 (2), 163, 165 | 6 of 10 | 0 | 384 | 377 | 0 |
| 5 | 10 greedy strings | 4 of 24 (17%) | 4 | 154, 156 (2), 157 (3), 158 (2), 159, 161 | 9 of 10 | 0 | 600 | 565 | 0 |
| 5 | 10 greedy strings | 6 of 24 (25%) | 4 | 153, 154, 155 (2), 156 (4), 157, 159 | 10 of 10 | 1 | 648 | 599 | 0 |
| 5 | 10 annealer strings of 155 | 2 of 24 (8%) | 4 | 153, 154 (2), 155 (7) | 3 of 10 | 1 | 312 | 309 | 0 |
| 5 | 10 annealer strings of 155 | 4 of 24 (17%) | 4 | 154 (2), 155 (8) | 2 of 10 | 0 | 288 | 286 | 0 |
| 5 | 10 annealer strings of 155 | 6 of 24 (25%) | 4 | 153, 154 (6), 155 (3) | 7 of 10 | 1 | 408 | 400 | 0 |
| 5 | 10 annealer strings of 154 | 2 of 24 (8%) | 4 | 154 (10) | 0 of 10 | 0 | 240 | 240 | 0 |
| 5 | 10 annealer strings of 154 | 4 of 24 (17%) | 4 | 154 (10) | 0 of 10 | 0 | 240 | 240 | 0 |
| 5 | 10 annealer strings of 154 | 6 of 24 (25%) | 4 | 153, 154 (9) | 1 of 10 | 1 | 264 | 263 | 0 |
| 5 | 10 annealer strings of 154 | 2 of 24 (8%) | every | 154 (10) | 0 of 10 | 0 | 240 | 240 | 0 |
| 5 | 10 annealer strings of 154 | 4 of 24 (17%) | every | 154 (10) | 0 of 10 | 0 | 240 | 240 | 0 |
| 5 | 10 annealer strings of 154 | 6 of 24 (25%) | every | 153, 154 (9) | 1 of 10 | 1 | 264 | 263 | 0 |
| 6 | the standard 873 | 20 of 120 (17%) | 4 | 873 | 0 of 1 | 0 | 120 | 120 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 6 of 120 (5%) | 4 | 873, 875, 876, 879 (4) | 1 of 7 | 0 | 960 | 959 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 13 of 120 (11%) | 4 | 873, 875, 876, 878, 879 (3) | 2 of 7 | 0 | 1,080 | 1,078 | 0 |

"Regions" counts every re-solve of every pass; a region that shortened the string is neither proved nor undecided. No re-solve of any run ran out of time. The region of each seed is grown afresh for each size, so a region of 4 1-cycles need not hold the region of 2 of the same seed, and regions of 4 can shorten fewer strings than regions of 2, as they did for the strings of 155. All runs: `data/region_control/runs.jsonl.gz`, one line per string, region size and join limit with the end string; `summary.json` is the table above.

## Joins of more than 4 letters

Codex's pull request #192 gives an exact assignment bound for joins of every length and points out that an answer "none" with joins of at most 4 letters says nothing about longer joins. At five symbols 5 letters is the longest join there is, so runs with every join allowed decide the question outright. For the strings of 154 they give the same ends as the runs with joins of at most 4 letters for regions of 2, 4 and 6 1-cycles (744 regions, every one decided).

## The smallest region that would do

`experiments/region_control/region_cover.py`. A re-solve keeps every step (two permutations next to each other in the order of first occurrence) that joins two kept permutations. So it can turn the route of a string A (its order of first occurrences) into the route of a string B only if every step of A that B's route does not take has a freed permutation at one end. The fewest 1-cycles a re-solve must free to reach B's route is therefore a smallest vertex cover of those steps, counted in 1-cycles (found by SAT, with a matching of the steps as a lower bound). Codex reached the same count on issue 194 and showed that it is exact: a set of freed 1-cycles lets the re-solve express B's route exactly when it covers every such step, as long as the joins of B stay within the join limit. The count is about routes. A route can also spell a string whose own order of first occurrences is another route (a permutation can turn up early, inside a join), so a re-solve might reach the string B by another route with fewer 1-cycles freed: the count is exact for B's own route and an upper bound for the string B. For a string not on our lists it says nothing.

At five symbols B runs over the six different strings of 153 that our runs found (`shortest_n5_153.txt`, up to renaming the symbols and reading backwards; the list is not claimed complete), in both directions and under every renaming. For every one of the 20 strings a connected set of the same size works too (1-cycles that share 2-cycles, the shape of the sweep's regions), and re-solving exactly that region with joins of every length gave a string of 153 each time.

| String | Fewest 1-cycles to 153, strings of 154 | Ends of the sweep with regions of 2, 4, 6 | Fewest 1-cycles to 153, strings of 155 | Ends of the sweep with regions of 2, 4, 6 |
|---:|---:|---|---:|---|
| 0 | 7 | 154, 154, 154 | 7 | 154, 154, 154 |
| 1 | 9 | 154, 154, 154 | 4 | 154, 154, 153 |
| 2 | 5 | 154, 154, 154 | 8 | 155, 155, 154 |
| 3 | 3 | 154, 154, 154 | 9 | 155, 155, 155 |
| 4 | 5 | 154, 154, 154 | 8 | 155, 155, 155 |
| 5 | 6 | 154, 154, 154 | 6 | 155, 155, 154 |
| 6 | 9 | 154, 154, 154 | 6 | 155, 155, 154 |
| 7 | 4 | 154, 154, 153 | 2 | 153, 155, 154 |
| 8 | 6 | 154, 154, 154 | 8 | 155, 155, 155 |
| 9 | 6 | 154, 154, 154 | 5 | 155, 155, 154 |

At six symbols B runs over the 45,116 strings of 872 of the project's list (each in both directions; the list is kept with the project's files, not in the repository). `experiments/region_control/nearest.cpp` counts the steps each string shares with every one of them under all 720 renamings. The fewest 1-cycles are then found for every close pair, one that shares at most 47 steps fewer than the nearest pair. So these counts hold for the close pairs only.

| String | Length | Most steps shared with a known 872 (of 719) | Close pairs | Fewest 1-cycles (of 120) |
|---:|---:|---:|---:|---:|
| 0 | 873 | 647 | 31,608 | 37 (31%) |
| 1 | 875 | 681 | 62 | 23 (19%) |
| 2 | 876 | 641 | 1,648 | 40 (33%) |
| 3 | 879 | 624 | 9,651 | 46 (38%) |
| 4 | 879 | 639 | 3,750 | 40 (33%) |
| 5 | 879 | 642 | 3,752 | 40 (33%) |
| 6 | 880 | 647 | 1,217 | 37 (31%) |

Re-solving the 873 with exactly its 37 1-cycles freed ran out of time after 17 minutes (233 nodes, joins of at most 4 letters), and with every join allowed the model ran out of memory: regions of that size are beyond this solver at six symbols.

## What it says

- Small improving regions exist, but random regions miss them. Seven of the ten strings of 154 have one of at most 6 1-cycles, yet the sweep with regions of 6 shortened only one. String 3 needs only three, and no region of the sweep holds such a set: every one was proved to give nothing shorter. The sweep tries 24 regions of each size, one per seed, out of 10,626 sets of 4 and 134,596 sets of 6 1-cycles.
- At five symbols the sweep with regions of a quarter of the string shortens one string of 154 in ten; windows of issue 189 needed 52% of the string for the same.
- At six symbols the 873 needs a region of at least 37 of its 120 1-cycles (31%) to become a close known 872 by that string's own order of first occurrences in one re-solve, and the annealer strings of 875 to 880 need 23 to 46. A region of 20 (17%) is far too small for that, and indeed none shortened the 873. Regions of 13 (11%) shortened two of the seven strings of 873 to 880 (879 to 878 and 880 to 879), though they stand 1 to 8 letters above the shortest.
- The record sweep of December used regions of 11%. After these controls its result says little about 5,904. A walk that moves through strings of the same length with such re-solves (issue 194) is the next test: at five symbols it does reach 153 where the sweep stops.

## Files

- `experiments/region_control/region.py`: the re-solve and the sweep; usage at its top.
- `experiments/region_control/region_cover.py`: the fewest 1-cycles from one string to another; `experiments/region_control/nearest.cpp`: shared steps under every renaming, for long lists.
- `data/region_control/`: `runs.jsonl.gz`, `summary.json`, the start strings, `cover_n5.jsonl` and `cover_n6.jsonl` (the counts above, with the set of 1-cycles and the string reached or aimed at), `shortest_n5_153.txt`, `cover_check_n6.jsonl`.
- `tests/test_region_control.py`, `tests/test_region_cover.py`, `tests/test_region_control_data.py`.

