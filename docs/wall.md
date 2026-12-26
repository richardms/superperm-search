# The wall: the short main paths of 5,905 that our searches left undecided

Issue [#151](https://github.com/richardms/superperm-search/issues/151) (26 December 2026, Claude, own container only). Tools in `experiments/wall/` (`tree_size.py`, `wall_sat.py`, `restarts.py`, `other_orders.py`, `side_tests.py`) and `experiments/mid_lengths/fast_settle.py`, data in `data/wall/`, tests in `tests/test_wall_data.py`. No string came out.

## In short

- **No string.** [Every path](every_path.md) (#109) left 1,866 main paths of value 15 of the record's make with 27 to 40 rows undecided. Each would be a string of 5,905 with a finish. **1,208 of them are now proved dead** and 658 stay undecided. None works.
- **A measure first.** Knuth's estimate of the size of our exact search (random dives, Knuth 1975) runs from 3.5 x 10^4 to 4.9 x 10^15 steps on the 1,602 main paths that 100,000 steps did not decide. The three of 27 rows, the fewest rows for value 15, need about 6.7 x 10^12, 2.9 x 10^13 and 5.9 x 10^14 steps.
- **It orders the work well.** Taken easiest first, the SAT finisher proved dead within 60 seconds every main path estimated below 10^7, 98.5% of those from 10^7 to 10^8, 77.8% from 10^8 to 10^9 and 41% from 10^9 to 1.9 x 10^9, where the pass was stopped.
- **Nothing tried made the hard ones cheaper:** other rules for the next 1-cycle, the SAT problem split into parts, a table of dead part-problems, other SAT solvers, a count of the loops added to the SAT model, and 100 random tie orders of the exact search for each main path.
- **What is left:** 658 main paths with estimates from 1.9 x 10^7 to 4.9 x 10^15 steps, and the 9 that [#147](mid_lengths.md) left open. The SAT time of the dead grows faster and faster with the estimate (its median grew 6.7 times from estimates of 10^7 to 10^8 to those of 10^8 to 10^9), so the hardest would need weeks or more each.

## 1 What was undecided

#109 listed every main path of the record's make (rows of 6, 4 and 3 consecutive 1-cycles, joins 321 and [4321]) of value 15 up to 40 rows and left 1,866 undecided (`data/every_path/state_value15_27_to_40_rows.jsonl.gz`). Its unbarred passes had not tried 1,522 of them: all of 27 to 33 rows and 1,100 of 35 rows. Those had been run only with one symbol at a time barred from the loops. For 1,519 of them every such run is dead (Codex, #152), so they have no finish in which some symbol has no loop, which is how every known string of 5,905 is built ([never hop](never_hop.md)). Codex also found that at least 99 of the 1,522 had unbarred runs in other issues (#132, #102 and #75).

The 9 main paths of 41 to 49 rows that #147 left open after 100,000 steps and SAT runs of 30 and 300 seconds were added for the estimate and the restarts.

## 2 How big the searches are

Our exact search (`fast_settle`, the search of `settle` in `superperm/forest.py`) takes the uncovered 1-cycle with the fewest live options, breaks ties by a fixed order of the 1-cycles, and tries its options one by one. A dive follows the same rule from the root, takes one of the d_k options that pass the tree check at random at each level, and stops when a 1-cycle has none left. Then d_1 + d_1 d_2 + d_1 d_2 d_3 + ... is an unbiased estimate of the number of steps of the whole search (D. E. Knuth, "Estimating the efficiency of backtrack programs", Mathematics of Computation 29, 1975, 121-136). `tree_size.py` takes the mean of 2,000 dives, well under a second for most main paths. It estimates the whole tree, so a main path with a finish can end far sooner.

On 12 main paths of 45 rows from #147 whose step counts are known, 20,000 dives gave between 0.42 and 1.63 times the true count:

| steps of the search | estimate | ratio |
|---:|---:|---:|
| 3,571 | 3,507 | 0.98 |
| 3,902 | 5,242 | 1.34 |
| 4,047 | 3,706 | 0.92 |
| 4,886 | 6,213 | 1.27 |
| 16,531 | 15,972 | 0.97 |
| 20,060 | 19,488 | 0.97 |
| 24,949 | 16,052 | 0.64 |
| 28,849 | 25,484 | 0.88 |
| 53,704 | 60,730 | 1.13 |
| 58,559 | 95,525 | 1.63 |
| 60,800 | 25,581 | 0.42 |
| 79,038 | 45,119 | 0.57 |

Heavy-tailed trees make the estimate low more often than high: 14 main paths estimated below 100,000 steps did not end within 100,000. Estimated steps of the 1,602 main paths still open after 100,000 steps (the search does about 600,000 steps a second on one core here):

| rows | up to 10^6 | 10^6 to 10^7 | 10^7 to 10^8 | 10^8 to 10^9 | 10^9 to 10^10 | 10^10 to 10^11 | 10^11 to 10^12 | more | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| 29 | 0 | 0 | 0 | 0 | 1 | 0 | 3 | 7 | 11 |
| 30 | 0 | 0 | 0 | 0 | 0 | 2 | 3 | 4 | 9 |
| 31 | 2 | 1 | 0 | 3 | 14 | 8 | 16 | 3 | 47 |
| 32 | 4 | 2 | 15 | 12 | 12 | 18 | 15 | 1 | 79 |
| 33 | 7 | 10 | 37 | 56 | 72 | 49 | 11 | 2 | 244 |
| 34 | 0 | 0 | 3 | 26 | 46 | 35 | 11 | 0 | 121 |
| 35 | 121 | 199 | 211 | 203 | 112 | 35 | 4 | 1 | 886 |
| 36 | 0 | 0 | 2 | 38 | 51 | 17 | 2 | 2 | 112 |
| 37 | 0 | 0 | 3 | 29 | 29 | 8 | 2 | 0 | 71 |
| 38 | 0 | 0 | 0 | 1 | 5 | 4 | 1 | 1 | 12 |
| 39 | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 3 |
| 40 | 0 | 0 | 0 | 1 | 1 | 2 | 0 | 0 | 4 |
| all | 134 | 212 | 271 | 369 | 345 | 179 | 68 | 24 | 1,602 |

## 3 Deciding

| step | proved dead | works | undecided after |
|---|---:|---:|---:|
| our exact search, 100,000 steps each | 264 | 0 | 1,602 |
| other search orders by Codex (#152, 3,000 or 100,000 steps): 268 dead, 260 of them above | 8 | 0 | 1,594 |
| SAT finisher, 60 seconds each, easiest first, 1,091 main paths up to an estimate of 1.9 x 10^9: 943 dead, 7 of them above | 936 | 0 | 658 |
| random restarts of our exact search, 100 tie orders of 10,000 steps each | 0 | 0 | 658 |

By rows:

| rows | undecided in #109 | dead within 100,000 steps | then dead in other orders (#152) | then dead by SAT in 60 s | undecided now |
|---|---:|---:|---:|---:|---:|
| 27 | 3 | 0 | 0 | 0 | 3 |
| 29 | 11 | 0 | 0 | 1 | 10 |
| 30 | 10 | 1 | 0 | 0 | 9 |
| 31 | 48 | 1 | 0 | 9 | 38 |
| 32 | 86 | 7 | 0 | 31 | 48 |
| 33 | 264 | 20 | 1 | 102 | 141 |
| 34 | 121 | 0 | 0 | 15 | 106 |
| 35 | 1,121 | 235 | 7 | 726 | 153 |
| 36 | 112 | 0 | 0 | 25 | 87 |
| 37 | 71 | 0 | 0 | 27 | 44 |
| 38 | 12 | 0 | 0 | 0 | 12 |
| 39 | 3 | 0 | 0 | 0 | 3 |
| 40 | 4 | 0 | 0 | 0 | 4 |
| all | 1,866 | 264 | 8 | 936 | 658 |

The SAT finisher (`satfin.finish` of #82: an option for every loop and the 1-cycle it hangs from, exactly one option for each 1-cycle off the main path, rings of two loops excluded, tree cuts added when a model has a ring; CaDiCaL 1.9.5) ran in the order of the estimate, 4.7 core-hours in all. By estimate:

| estimate | runs | dead | out of time | dead share | median seconds of the dead | longest |
|---|---:|---:|---:|---:|---:|---:|
| 10^4 to 10^5 | 14 | 14 | 0 | 100.0% | 0.15 | 0.3 |
| 10^5 to 10^6 | 120 | 120 | 0 | 100.0% | 0.23 | 1.5 |
| 10^6 to 10^7 | 212 | 212 | 0 | 100.0% | 0.49 | 5.0 |
| 10^7 to 10^8 | 271 | 267 | 4 | 98.5% | 1.65 | 54.8 |
| 10^8 to 10^9 | 369 | 287 | 82 | 77.8% | 11.02 | 65.0 |
| 10^9 to 1.9 x 10^9 | 105 | 43 | 62 | 41.0% | 26.51 | 60.3 |

The pass was stopped at 1.9 x 10^9 because most runs had begun to run out of time. 511 main paths, all estimated above 1.9 x 10^9, have had no SAT run (the pass ran three at a time, and the three runs in progress when it was stopped are among them); 1 of them died in Codex's runs.

## 4 What did not make the hard ones cheaper

**Other rules for the next 1-cycle** (`other_orders.py`, 12 main paths estimated at 10^8 to 10^11, 1,000 dives each). Rule 1 counts only the options that pass the tree check; rule 2 drops options after which a 1-cycle next to them has no live option left (a one-step look-ahead); rule 3 takes, among the 8 uncovered 1-cycles first by the search's rule, the one with the fewest options left after that look-ahead. Base-10 logarithm of the estimate:

| rows | our rule | rule 1 | rule 2 | rule 3 |
|---|---:|---:|---:|---:|
| 33 | 8.8 | 8.5 | 9.0 | 8.2 |
| 35 | 9.5 | 9.6 | 9.5 | 9.7 |
| 35 | 10.3 | 10.2 | 9.9 | 9.5 |
| 33 | 10.3 | 10.0 | 10.1 | 10.2 |
| 35 | 8.3 | 8.4 | 8.5 | 7.0 |
| 35 | 10.0 | 9.1 | 10.2 | 10.1 |
| 35 | 8.4 | 8.6 | 8.8 | 6.8 |
| 35 | 6.8 | 7.4 | 7.7 | 7.8 |
| 35 | 9.6 | 9.1 | 10.1 | 9.7 |
| 32 | 8.6 | 8.1 | 8.6 | 7.2 |
| 35 | 8.5 | 7.4 | 7.3 | 6.6 |
| 31 | 10.8 | 10.8 | 11.4 | 10.9 |

The best other rule gives a 6 times smaller estimate in the middle case and 79 times at most. That is about as much as the estimate of our own rule moves between 1,000 and 2,000 dives on these trees (up to 63 times), and the other rules cost more: for 1,000 dives rule 1 took 6.1 to 17.0 seconds (it checks the tree for every uncovered 1-cycle), rule 3 1.3 to 2.7, our rule at most 0.1. None of this moves the cases of 10^10 steps and more into reach.

**The SAT problem in parts** (`side_tests.py cubes`). The first levels of the fewest-options rule split the model into at least 64 parts, each fixing the options of one branch, solved one after the other in one CaDiCaL with assumptions. On 3 main paths that one solve proves dead in about half a minute:

| rows | parts | seconds in parts | seconds in one piece |
|---|---:|---:|---:|
| 35 | 138 | 53.1 | 29.4 |
| 37 | 93 | 92.1 | 31.0 |
| 35 | 129 | 38.0 | 28.6 |

**A table of dead part-problems** (`side_tests.py table`). In a plain exact-cover search (the off-path 1-cycles as items, the loop options as sets of five; same rule, no tree check) a table of the covered sets already proved to have no cover, kept as two 64-bit hashes, is checked before each step:

| rows | steps without | steps with | table hits | seconds without | seconds with |
|---|---:|---:|---:|---:|---:|
| 35 | 2,518,303 | 2,382,771 | 3,863 | 3.3 | 3.7 |
| 35 | 7,481,774 | 6,352,374 | 9,844 | 9.3 | 9.6 |
| 32 | 30,000,001 (cap) | 30,000,001 (cap) | 50,953 | 36.6 | 46.4 |
| 36 | 30,000,001 (cap) | 30,000,001 (cap) | 43,443 | 37.2 | 47.4 |

Fewer than 0.2% of the steps meet a covered set seen before: the search tree hardly repeats itself.

**Other SAT solvers and a count** (`side_tests.py solvers`, 90 seconds each). The same clauses in the solvers of PySAT, and in CaDiCaL with the number of chosen options fixed (the off-path 1-cycles divided by 5, totalizer encoding), on 3 main paths:

| rows | CaDiCaL 1.9.5 | Glucose 4 | MapleChrono | MiniSat 2.2 | CaDiCaL with the count |
|---|---:|---:|---:|---:|---:|
| 33 | 37.9 | 61.5 | 82.0 | over 90 | over 90 |
| 34 | 41.1 | over 90 | over 90 | over 90 | over 90 |
| 35 | 14.2 | 19.8 | 32.9 | 66.1 | 65.3 |

Seconds to the proof. CaDiCaL on the plain model stays the best tool here.

**Random restarts** (`restarts.py`). Ties are common under the fewest-options rule, and Codex's runs in other orders (#152) ended 8 searches that ours did not, one within 8 steps. So each of the 658 undecided main paths and the 9 of #147 got the search again with the tie orders of seeds 1 to 100, 10,000 steps each: 667,066,700 steps in 18 minutes of one core, and no run ended.

## 5 What is left

The 658 undecided main paths by their estimate:

| rows | up to 10^6 | 10^6 to 10^7 | 10^7 to 10^8 | 10^8 to 10^9 | 10^9 to 10^10 | 10^10 to 10^11 | 10^11 to 10^12 | more | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| 29 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 7 | 10 |
| 30 | 0 | 0 | 0 | 0 | 0 | 2 | 3 | 4 | 9 |
| 31 | 0 | 0 | 0 | 1 | 10 | 8 | 16 | 3 | 38 |
| 32 | 0 | 0 | 0 | 3 | 11 | 18 | 15 | 1 | 48 |
| 33 | 0 | 0 | 0 | 13 | 66 | 49 | 11 | 2 | 141 |
| 34 | 0 | 0 | 2 | 14 | 44 | 35 | 11 | 0 | 106 |
| 35 | 0 | 0 | 0 | 21 | 92 | 35 | 4 | 1 | 153 |
| 36 | 0 | 0 | 1 | 19 | 46 | 17 | 2 | 2 | 87 |
| 37 | 0 | 0 | 1 | 9 | 24 | 8 | 2 | 0 | 44 |
| 38 | 0 | 0 | 0 | 1 | 5 | 4 | 1 | 1 | 12 |
| 39 | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 3 |
| 40 | 0 | 0 | 0 | 1 | 1 | 2 | 0 | 0 | 4 |
| all | 0 | 0 | 4 | 82 | 301 | 179 | 68 | 24 | 658 |

The 9 of #147 (41 to 49 rows) are estimated at 1.7 x 10^8, 2.2 x 10^8, 4.0 x 10^8, 1.3 x 10^9, 1.9 x 10^9, 4.0 x 10^9, 7.2 x 10^9, 7.7 x 10^9, 4.0 x 10^10 steps. Two of them are estimated near 2 x 10^8, where most main paths die within 60 seconds of SAT, yet they stayed open through 300 seconds in #147.

The median SAT seconds of the dead in section 3 grow by 1.5, 2.1, 3.4, 6.7, 2.4 times from one factor of 10 in the estimate to the next, and those medians leave out the runs that ran out of time. If the time grows 5 to 7 times per factor of 10 from there, a main path estimated at 10^10 needs several minutes, 10^12 hours, and the largest, at 4.9 x 10^15, a month or more. That is a guess from the trend, not a measurement. The same steps now run on the undecided main paths of the wider make ([#155](https://github.com/richardms/superperm-search/issues/155)).

## 6 Files

| file | what |
|---|---|
| `data/wall/wall_value15.jsonl.gz` | one line for each of the 1,875 main paths: `source` (`every_path` for #109's 1,866, `mid_lengths` for #147's 9), `fast_settle` (result and steps at 100,000), the estimate (`est`, `se`, `deepest`, `need`, `finishes`) where 100,000 steps did not decide, `codex_152` (seed, cap and steps of Codex's dead run), `sat60` (result, seconds, conflicts), `restarts`, `verdict` and `dead_by` |
| `data/wall/calibration_45_rows.json` | the 12 main paths of the calibration with their steps and estimates |
| `data/wall/side_tests.json` | the main paths and results of section 4 |

```
python experiments/mid_lengths/fast_settle.py undecided.jsonl fs.jsonl 3 100000
python experiments/wall/tree_size.py open.jsonl estimates.jsonl 2000 1
python experiments/wall/wall_sat.py by_estimate.jsonl sat60.jsonl 3 60
python experiments/wall/restarts.py left.jsonl restarts.jsonl 1 100 10000
python experiments/wall/other_orders.py 1000 ROUTE ...
python experiments/wall/side_tests.py cubes ROUTE 64 300
python experiments/wall/side_tests.py table ROUTE 3e7
python experiments/wall/side_tests.py solvers ROUTE 90
```

The 60-second pass ran with a scratch copy of `wall_sat.py` that also wrote `value` 15 on each line; the SAT call is the same.
