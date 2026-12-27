# Count each symbol's loops: rare symbols and the pigeonhole in the SAT finisher

Issue [#138](https://github.com/richardms/superperm-search/issues/138) (26 December 2026, Claude, own container only). Tool `experiments/sat_finish/sat_few.py`, census `experiments/sat_finish/least_hops.py`, data in `data/loop_counts/`, tests in `tests/test_sat_few.py`. No string came out; the point is how far a cheap restriction decides the short main paths that our finishers leave open.

## In short

- **A symbol with at most one loop is almost as cheap to rule out as a barred symbol.** Of the 1,866 main paths of value 15 that stay open for any finish in #109 ([every path](every_path.md), section 7), 1,799 have no finish in which some symbol has one loop or none, and so do 484 of the 498 short main paths that #132 left without a verdict (median 0.1 seconds a case).
- **At most two loops** is dearer: of the 183 main paths of 36 and 37 rows that stay open after 60 seconds, 157 are dead for every symbol (median 0.4 seconds, mean 3 seconds a case), against 182 at one loop.
- **The pigeonhole does not get through the wall.** A finish with N loops has a symbol with at most floor(N/7) of them, so a main path is dead if every symbol is dead at that cap. On a hard 37-row main path (N = 104, cap 14) every symbol stays open after 60 seconds, also with Codex's split into seven disjoint parts. The same holds for the other side ("some symbol has at least ceil(N/7) loops").
- **Rare symbols are the rule among the optima we know.** At six symbols at least 33,636 of the 45,116 strings of 872 have a symbol with at most one loop and every one has a symbol with at most four; Egan's 83 strings of 5,906 have one with at most two loops in 60 cases; every stored string of 5,905 has a symbol with none.

## 1 Idea

Every known string of 5,905 has a symbol that never hops ([never hop](never_hop.md)), and with one symbol barred from the loops our SAT finisher decides short main paths almost at once ([every path](every_path.md) section 3.3, [near palindromes](near_palindromes.md)). A finish need not have such a symbol, but a symbol that hops rarely is common (section 3). So instead of barring a symbol z, allow it at most k loops: one cardinality constraint on the options whose loop is of class z. k = 0 is the barred case.

A loop of class z makes z hop 6 times (5 times at six symbols). The main path adds hops of its own, including those at the permutations inside a join such as 213, so a symbol with h hops on the main path and L loops hops h + 6L times in the string (Codex, #139). The caps here are on L.

**Pigeonhole.** A main path that leaves 5N 1-cycles off it needs exactly N loops, among 7 classes, so some class has at most floor(N/7) loops and some at least ceil(N/7). If every symbol is dead at the cap floor(N/7), the main path is dead. Clause learning is known to be poor at counting arguments of this kind, so stating it might help the solver.

## 2 The tool

`sat_few.py IN OUT K SECONDS [PROCS] [SYMBOLS]` runs the clause-learning finisher of `satfin.py` (exact cover of the 1-cycles off the main path by options "loop, 1-cycle it hangs on", lazy cuts for rings that do not reach the path) with one extra constraint per case:

| K | constraint on the loops of z |
|---|---|
| `k` | at most k (PySAT's sequential counter; k = 0 is `sat_bars.py`) |
| `+k` | at least k |
| `kf` | at most k, and at least k + 1 loops of every symbol before z (Codex's split: when 7(k + 1) > N the seven parts cover every finish, each finish in exactly one part) |

"dead" for (z, k) proves only that no finish has at most k loops of z (at least k for `+k`). The options of one loop exclude each other in the cover, so counting options counts loops. A finish found is built and checked as a string.

## 3 How the optima look

`least_hops.py N FILE...` counts, for each string, how often its least-hopping symbol hops (`data/loop_counts/least_hops.jsonl`):

| strings | least hops of a symbol: number of strings |
|---|---|
| all 45,116 optima of 872 at six symbols (both reading directions) | 0: 16,494; 5: 17,140; 9: 2; 10: 8,278; 15: 3,026; 16: 40; 20: 136 |
| Egan's 83 of 5,906 | 0: 44; 12: 16; 24: 15; 30: 2; 36: 2; 48: 1; 60: 3 |
| the 85 stored published strings of 5,905 | 0: 85 |

Hops bound loops from above (5 hops a loop at six symbols, 6 at seven). So at six symbols at least 33,636 optima (75%) have a symbol with at most one loop, at least 41,914 (93%) one with at most two, and all of them one with at most four. Of Egan's strings, 44 have a symbol with no loop and 16 more one with at most two.

## 4 The pigeonhole on a hard main path

`3666636664666466466646646664664666466` (37 rows, value 15, 200 1-cycles on it, so N = 104 loops) stays open for any finish after 60 seconds (#109, section 7). Each part 60 to 70 seconds:

| constraint | z = 1 to 7 |
|---|---|
| at most 1 loop of z | all 7 dead, at most 8 s each |
| at most 2 | 6 dead, 1 open (30 s) |
| at most 4 | 4 dead, 3 open |
| at most 14 (the cap) | all 7 open (60 to 65 s, 0.70 to 0.80 million conflicts each) |
| at most 14 and at least 15 of every symbol before z (Codex's split) | all 7 open (62 to 68 s, 0.50 to 0.80 million conflicts) |
| at most 15 | all 7 open |
| at least 15 (the other side) | all 7 open |

On three easier main paths (35 to 37 rows) every symbol was dead up to 8 loops within 14 seconds, and at the cap for the two that were run there: 15 for the 36-row one (N = 105, at most 17 seconds a symbol) and 14 for the 37-row one (N = 104, at most 0.3 seconds). But the plain finisher proves those paths dead in 13.5, 0.2 and 0.4 seconds (36, 37 and 35 rows): they were only untried before. So the pigeonhole costs more than it saves. The split's extra constraints also make each conflict dearer.

As a finder the cap does not help either: on Egan's 18-row main path `666646664466646666`, which has 194 finishes, at most 2 loops of symbol 5 is still open after 120 seconds.

## 5 Rare symbols on the main paths left open

All runs 30 seconds a case, one process.

| main paths | cap | main paths dead for every symbol | cases dead | median, mean a case |
|---|---|---:|---:|---|
| 183 of 36 and 37 rows open after 60 s (#109) | at most 1 | 182 | 1,280 of 1,281 | 0.1 s, 0.8 s |
| the same 183 | at most 2 | 157 | 1,248 of 1,281 | 0.4 s, 3.0 s |
| 1,664 of 27 to 35 rows open for any finish in #109 | at most 1 | 1,601 | 11,552 of 11,648 | 0.1 s, 0.7 s |
| 19 of 38 to 40 rows open for any finish after 300 s (#109) | at most 1 | 16 | 129 of 133 | 0.1 s, 2.6 s |
| 498 of 29 to 40 rows without a verdict in #132 (5,905, almost mirror-symmetric) | at most 1 | 484 | 3,460 of 3,486 | 0.1 s, 0.6 s |

The open case at one loop among the 183 is `66646646666[4321]6666466644666466466646666` with symbol 6. The 67 main paths of #109 still open at one loop are mostly the shortest: all 3 of 27 rows, 4 of 11 of 29, 6 of 10 of 30, 14 of 48 of 31, 7 of 86 of 32, 17 of 264 of 33, then 7 of 34, 5 of 35, 1 of 36, 2 of 38 and 1 of 39 rows. 79 of #132's 498 main paths are also among #109's open ones (they are of the record make), and each of them is dead for every symbol in both runs or open in both. No run found a finish.

## 6 What this says

Capping a symbol at one loop decides nearly as many main paths as barring it, at nearly the same cost. So on the short main paths of 5,905 that our finishers leave open, almost every finish would need every symbol to have at least two loops: unlike every stored string of 5,905, and unlike at least 33,636 of the 45,116 optima at six symbols. That is a fact about where a finish could still be, not a proof that none exists. The cost rises fast with the cap (at most two loops: mean 3 seconds a case; at most four on the hard main path: 3 of 7 open after 60 seconds), while the pigeonhole needs a cap of about 14 to cover every finish. So the wall stays where it was. On the 1,799 main paths ruled out at one loop, a finish would need at least two loops of every symbol; like every finish with N loops it would have some symbol with at most floor(N/7) of them (about 14 here), but the other symbols may have more.

## 7 Files and commands

| file | what |
|---|---|
| `least_hops.jsonl` | section 3, one line per family |
| `at_most_k_loops.jsonl.gz` | section 5, one line per case: main path, rows, symbol z, cap k, verdict, seconds, conflicts, and which set it belongs to |
| `counts.json` | section 5's table: for each set and cap, main paths run, dead for every symbol, verdicts and seconds, also by rows |
| `single_paths.jsonl` | section 4: every case run on the hard main path, the three easier ones and Egan's 18-row main path |

```
python experiments/sat_finish/least_hops.py 6 n6_minimal_872_all45116.txt.xz      # project files, data/known/
python experiments/sat_finish/least_hops.py 7 data/known/egan_7_5906_all83.txt data/known/5905
python experiments/sat_finish/sat_few.py PATHS.jsonl OUT.jsonl 1 30 1     # at most one loop of each symbol
python experiments/sat_finish/sat_few.py PATHS.jsonl OUT.jsonl 14f 60 1   # Codex's split at 14
```
