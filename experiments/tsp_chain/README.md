# Whole-string annealer (issue 49)

Our own single-chain annealer on the directed graph of permutations, for [issue #49](https://github.com/richardms/superperm-search/issues/49). It knows nothing about kernels, 1-cycles or 2-cycles. One move: take three steps out of the closed tour and reconnect without reversing anything, proposed from lists of cheap successors (1 to 4 letters). A dummy city leaves both ends of the string free.

```
g++ -O3 -march=native -w -o tsp tsp.cpp
./tsp N SEED SECONDS T_START T_END OUT_PREFIX [start_string_file [harvest_margin]]
```

It writes `OUT_PREFIX.log` and `OUT_PREFIX.best.txt`. With a start string and a margin it also writes `OUT_PREFIX.harvest.txt`, one line "length string" for every different tour met within the margin of the start.

## Results of 23 December 2026

From random starts it is not competitive at seven symbols:

| Symbols | Runs | Best | Known best |
|---|---|---|---|
| 5 | 5 seconds | 153 | 153 |
| 6 | nine runs of up to 90 seconds | 873 twice, never 872 | 872 |
| 7 | four runs of 40 minutes, about 2.5e10 proposals each | 5,944, 5,951, 5,954, 5,958 | 5,905 |

The four strings of seven symbols are in `data/tsp_chain/random_starts_n7.txt`. They repeat 8 to 20 permutations, enter about 125 of the 720 1-cycles twice, and none reads as a main path plus whole 2-cycles. The useful temperature is 0.35 to 0.55; below 0.33 the chain is frozen.

Started from a known string at a fixed low temperature (0.25 to 0.30, eight minutes, four chains) it finds nothing shorter, and lists near variants. Counts of strings that differ up to relabelling and reversal:

| Start | 5,905 | 5,906 | 5,907 | 5,908 | 5,909 | 5,910 |
|---|---:|---:|---:|---:|---:|---:|
| the record, 5,905 | 25 | 116 | 46 | 1 | | |
| Egan's 5,906 | | 4 | 25 | 63 | 16 | |
| `5907-jupiter` | | | 4 | 97 | 353 | 399 |
| the five-fold 5,909 of issue 48 | | | | | 1 | 197 |

All 25 strings of 5,905 are among the 98 published ones, so nothing new at the record length. The strings are in `data/tsp_chain/harvest_from_*.txt.gz`, one per line as "length, steps of the start not kept, string"; every one was checked with `is_superpermutation`. They are close to their start (1 to 16 steps differ at the median). The usual move exchanges the successors of two permutations that differ in their first two letters, which repeats a permutation.

## Files

- `tsp.cpp`: the annealer. `run7.sh` and `harvest4.sh` are the runs above.
- `analyse.py N FILE...`: own check of a string, its step lengths, how the 1-cycles are visited, and a try at reading it as a main path plus whole 2-cycles.
- `hv_an.py START HARVEST [MAXLEN [OUT]]`: the different strings of a harvest file.
- `known_cmp.py DISTINCT LENGTH [FOLDER ...]`: compares strings of 5,905 with the published ones in `data/known/5905`.

Not tried: several chains with exchange, and deeper moves (for example re-hanging a whole 2-cycle in one move). Outside solvers such as LKH were not used.
