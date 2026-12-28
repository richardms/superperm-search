# Edge assembly crossover: a genetic algorithm on whole strings

Issue [#178](https://github.com/richardms/superperm-search/issues/178) (26 December 2026, Claude, own container only). Tool `experiments/edge_assembly/eax.cpp` (our own code), data in `data/edge_assembly/`, tests in `tests/test_edge_assembly.py`. No string shorter than its seeds: in the settings tried the crossover does not help. This is a test of one heuristic, not a proof about others.

## The idea

A superpermutation is a tour of the permutations in which each step costs the letters it adds, a travelling-salesman problem with one-way costs ([Houston 2014](https://arxiv.org/abs/1408.5108) used the solver LKH this way and got 5,907). Edge assembly crossover ([Nagata and Kobayashi](https://pubsonline.informs.org/doi/fpi/10.1287/ijoc.1120.0506); [Nagata and Soler](https://riunet.upv.es/bitstream/10251/36442/7/Nagata_definitiva.pdf) for one-way costs) is among the strongest known heuristics for large problems of this kind, and it changes many edges at once, which our annealer ([#49](https://github.com/richardms/superperm-search/issues/49)) and every local move around the record do not.

`eax.cpp` keeps a population of tours (the permutations and a dummy city, so that a tour is a string). Each generation pairs every tour A with the next tour B of a random order. The cities whose successors differ in A and B split into AB-cycles: from a city, its successor in A, then that city's predecessor in B, and so on. For one-way tours this split is unique. A child of A takes B's successors on one AB-cycle (rule `single`), on a random set of them (`rand`), or on a stretch of at most 12 cities of one AB-cycle closed by one new edge (`seg`). That leaves subtours, which are joined one by one, smallest first, by the cheapest exchange of two edges in which at least one of the two new edges adds at most 4 letters (where there is none, any exchange with that subtour). Then a local search moves blocks of the tour (three edges out, three in, nothing reversed) from the cities that changed. The best child replaces A when it is no longer than A. "Parent" below means A, the string that the child would replace.

## What was run

Settings: population 100 (300 at six symbols, 168 with the known strings), 30 children for each pair, stop after 30 to 100 generations without a shorter best tour. "Greedy" starts walk from a random permutation always to a cheapest unvisited one. The known strings are the 85 stored strings of 5,905 and Egan's 83 of 5,906; the weaker strings are 25 renamed copies each of `5907-jupiter`, `5908-egan`, `5912-derived-from-872` and `5913-palindromic` from `data/known` (`seeds.py` writes both files).

| symbols | start | child takes B's successors on | local search | best at start | best at end | generations | seconds |
|---|---|---|---|---:|---:|---:|---:|
| 5 | greedy | one AB-cycle | no | 157 | 153 | 56 | 0 |
| 5 | greedy | one AB-cycle | yes | 157 | 153 | 52 | 0 |
| 6 | greedy | one AB-cycle | no | 912 | 892 | 400 | 31 |
| 6 | greedy | each AB-cycle with chance 1/2 | no | 912 | 904 | 158 | 42 |
| 6 | greedy | one AB-cycle or a stretch of one | no | 912 | 889 | 438 | 113 |
| 6 | greedy | one AB-cycle | yes | 911 | 882 | 422 | 74 |
| 6 | greedy | each AB-cycle with chance 1/2 | yes | 911 | 898 | 127 | 41 |
| 6 | greedy | one AB-cycle or a stretch of one | yes | 911 | 884 | 362 | 125 |
| 7 | greedy | one AB-cycle or a stretch of one | yes | 6,208 | 6,177 | 121 | 133 |
| 7 | the 168 known strings | one AB-cycle or a stretch of one | yes | 5,905 | 5,905 | 20 | 25 |
| 7 | the 168 known strings | each AB-cycle with chance 1/2 | yes | 5,905 | 5,905 | 30 | 295 |
| 7 | 100 weaker strings | one AB-cycle or a stretch of one | yes | 5,907 | 5,907 | 40 | 27 |

At five symbols every run finds the optimum, 153, at once. At six symbols the best of the six runs is 882; the optimum is 872, and our annealer reached 873 ([#49](../experiments/tsp_chain/README.md)). At seven symbols from greedy starts the best is 6,177, against 5,944 for the annealer.

Seeded with the known strings, no child was ever shorter than its parent: the population stays at 5,905 and 5,906, and the children that replaced their parents had the same length. Seeded with the weaker strings it is the same: not one of the 5,912 and 5,913 strings came down by a single letter, and the population ends with the lengths it started with (25 of 5,907, 25 of 5,908, 25 of 5,912 and 24 different ones of 5,913).

The averages in the log are rounded to two decimals, and with 168 strings that could hide one child one letter shorter (Codex's remark). So the program now counts exactly, and all three seeded runs were repeated in full, over their 20, 30 and 40 generations. They end with the same number of strings of each length as before, no child was shorter than its parent, and the lengths of all strings together stay at 992,123, 992,123 and 591,000 (`exact_seeded_replays` in `runs.json`).

## Why it did not work here

With the known strings and the rule `seg`, taking B's successors changes a child's length by +0.06 letters on average, but leaves 4.6 subtours; joining them costs +6.57 letters on average and the local search wins back 0.79. So a child is about 6 letters longer than its parent, and the cost is in the joins.

The split itself is not the trouble. Between the known strings the AB-cycles are many (`abcycles.json`, random pairs):

| pair | pairs | cities with different successors (median) | AB-cycles: median (least to most) | share of the largest (median) |
|---|---:|---:|---:|---:|
| 5905 x 5905 | 194 | 371 | 59 (1 to 125) | 50% |
| 5905 x Egan 5906 | 200 | 1,305 | 156 (127 to 177) | 28% |
| Egan 5906 x Egan 5906 | 196 | 1,201 | 183 (16 to 222) | 8% |

So a crossing of the two families has some 150 AB-cycles to choose from, but taking one of them over cuts the string into pieces (4.6 on average, as above), and joining the pieces costs letters that the local search does not win back. Taking many at once (rule `rand`) is worse: 120 subtours and +276 letters of joins per child. This fits what the lists of the last days found from the other side (loops first, [#51](https://github.com/richardms/superperm-search/issues/51)): the cheap structure of these strings is rigid, and in every case tried a change of one part had to be paid for elsewhere. That is no proof that it must be so. Not tried: joining several pieces at once, edges of more than 4 letters as candidates, and the same time spent on the local search alone.

## New strings

Every child of at most 5,907 letters (5,908 in two runs, 5,912 from greedy starts) was written down. Among them are 87 of 5,906, 217 of 5,907, 20 of 5,908 letters that are in none of our stored sets (the corpus index, the census of [#77](structure_census.md) and the 98 published classes of 5,905). By structure they are near variants, like the annealer's harvest: walked 2-cycles apart from the nearest string of the census (5,906: 75 at 0, 12 at 1; 5,907: 140 at 0, 77 at 1; 5,908: 11 at 0, 1 at 1, 7 at 71, 1 at 72; the census holds strings of 5,905 to 5,907 only, and the 8 of 5,908 that lie far from it are children of the weaker seeds, whose own 5,908 strings the census does not hold either). They are in `new_strings.txt.gz` and were gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December.

## Files

- `experiments/edge_assembly/eax.cpp`: the program; `g++ -O3 -march=native -o eax eax.cpp`, then `eax N SEED POP KIDS STALL SECONDS OUT [SEEDS [ESET [SEGMAX [LS [HARVEST]]]]]` (the head of the file explains each argument). The last line of the log gives the lengths of all strings together at the start and at the end, and how many children were shorter than their parents.
- `experiments/edge_assembly/seeds.py`: writes the two seed files; `abcycles.py`: the table above; `how_new.py`: which strings of a file are new, and how far their structure is from the census.
- `data/edge_assembly/runs.json`: settings and outcome of every run in the table, with the per-child averages of the log.
- `data/edge_assembly/new_strings.txt.gz`: one line for each new string: length, the run that found it, walked 2-cycles apart from the census, the string.
- `data/edge_assembly/abcycles.json`: the AB-cycles between known strings.
