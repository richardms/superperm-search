# Training set for the route networks

Data for networks that choose or judge routes ([issue #35](https://github.com/richardms/superperm-search/issues/35)). It holds examples only. The first network trained on it is described in [route_net.md](route_net.md).

The files are in `data/route_training_set/`, one JSON object per line, gzipped. `superperm/routes.py` reads them and checks answers. `superperm/forest.py` decides exactly whether a route can be finished with loops.

| File | One line is | Lines |
|---|---|---:|
| `routes.jsonl.gz` | a route, whether it can be finished, and what proves it | 203,725 |
| `solutions.jsonl.gz` | the loops that finish a working route | 62,276 |
| `route_gaps.jsonl.gz` | a working route with some rows cut out and a list of known working fills | 66,331 |
| `loop_gaps.jsonl.gz` | a solution with some loops taken away | 68,353 |

## What the labels prove

| Kind of route | Label | What it means |
|---|---|---|
| kernel | `works` | `solutions` holds loops that build a string with every permutation. The string was built and checked. |
| kernel | `dead` | An exhaustive search found no set of whole 2-cycles that finishes it. Other ways of finishing it were not tried. |
| main | `dead` | No seven complete supports and `loops` pure loops finish it **beside this one companion**. It says nothing about the same path beside another companion. |

`least_cycles` is a proved lower bound on the closed cycles that every choice of finishing pieces leaves. It is 0 for a working route. For a dead kernel it is only 1, meaning "not 0". For main paths it is 14 to 40, from `rank_bound`. It is **not** a distance: the best real choice can be much worse than the bound, and a bound of 0 would not show that a route works.

## What is in it

| | Works | Dead |
|---|---:|---:|
| n=6 kernels, goal 872 (score 4), every one up to 20 rows | 40 | 10,881 |
| n=6 kernels, goal 873 (score 0), every one up to 9 rows, and 6,000 each of 10, 11 and 12 rows | 14,687 | 20,057 |
| n=6 kernel, score 8 (871), every one up to 20 rows | 0 | 1 |
| n=7 kernels, goal 5,905 (score 15) | 91 | 47,949 |
| n=7 kernels, goal 5,904 (score 20) | 0 | 15,343 |
| n=7 kernels, goals 5,906, 5,907, 5,908 and 5,912 | 10 | 0 |
| n=7 main paths beside a companion, goal 5,904 | 0 | 94,666 |

"Every one" means every kernel with the joins 321, 4321, 312, 4312, 132 and 213, up to reading direction. The kernels of all 45,116 best n=6 strings are among the 40, and those strings are in `solutions`.

The main paths are drawn from 5,042,526 on file at 16:00 UTC on 23 December, with equal shares for each companion and size. The ones that earlier measures called nearest are included and marked in `source`. The dead n=7 kernels are those of earlier searches that pass the fast test, plus 15,000 at each score that fail it. 31 of score 15 stayed undecided at ten million steps and are left out.

In `loop_gaps`, start with a random loop. When possible, remove a loop that shares a 1-cycle with one already removed. If none remains adjacent, restart at another random loop. The missing loops can form several connected components.

## Cut routes

In `route_gaps`, rows `from` to `to`-1 of `text` are missing, with the joins on both sides. The rows after the gap stay where they were. If `to` is the number of rows, the end is open. `level` rises with the gap: 1 row, 2 to 3, 4 to 7, 8 to 15, 16 to 31, 32 or more. Gaps at the start are the same as gaps at the end of the reversed route, so they are not listed.

`answers` lists whole routes that fit and work, the original first. `dead_fills` lists routes that fit, have the same number of rows and the same score, and are proved dead. At most 50 and 20 are listed; `answer_count` and `dead_count` are the full counts. If `answers_complete` is true, `answer_count` counts all working fills with that number of rows and score. **Only treat `answers` as exhaustive if `answers_complete` is true and `len(answers) == answer_count`.** Otherwise check unlisted fills with `settle` and leave open results undecided. In training gaps, fills that belong to a held-out route are left out of the lists but kept in the counts.

At n=7 the complete gaps have nearly always one answer (3,948 of 4,060). At n=6 about half have more than one.

## Held-out families

| Split | n=6 works / dead | n=7 kernels works / dead | n=7 main paths |
|---|---:|---:|---:|
| `train` | 10,439 / 17,430 | 56 / 19,643 | 73,479 |
| `val` | 396 / 768 | 0 / 512 | 2,058 |
| `val_ends` | | 36 / 84 | |
| `test` | 819 / 1,578 | 8 / 6,178 | 5,598 |
| `buffer` | 3,073 / 11,163 | 1 / 36,875 | 13,531 |

- **No training route shares with a `val` or `test` route a stretch of rows, read in either direction, that covers two thirds of the held-out route.** Kernels that visit the same 1-cycles under other names are kept together too. Routes that break the rule are in `buffer`. Do not train on `buffer` if you will report `val` or `test`.
- n=6: `test` is every route with a middle join of `5[4321]5`, `5[4312]5` or `2-3` (321). `val` has `3-3` or `2-4`. Routes with one of these joins elsewhere are in `buffer`.
- n=7 working routes: `train` has the 5,905 family and the 5,908 route. `test` has Egan's seven 5,906 kernels and the 5,907 kernel. `val_ends` holds 5,905 routes with three end pieces never seen in training. They share the middle with `train`, so they test new ends, not a new family.
- n=7 main paths: splitting by companion does not work. 40,409 of 54,525 training paths then shared such a stretch with a test path. The split goes by content instead: 48-row stretches link most paths into one large group (`train`), and the small groups outside it are held out.

## Limits to keep in mind

1. **There is one family of working 5,905 routes.** A good score on `val_ends` does not show that a network can find another family.
2. **Do not mix the kinds when judging "works or dead" at n=7.** Every main path is dead and has a companion, and every working route is a kernel without one. A network could answer from the format alone. The same goes for score: at n=7, everything at score 20 is dead, and the working routes in `test` have scores 5 and 10, where there are no dead ones. So `test` at n=7 is for rebuilding cut routes, not for works-or-dead.
3. **At n=6 the number of rows already tells much.** Guessing from the score and the row count alone gives an AUC of 0.90 on `test` and 0.88 on `val` (0.72 on `val_ends` at n=7). Compare with that, not with 0.5.
4. **Weigh by family.** 42,288 of the 45,116 best n=6 strings have the kernel `5555`, and the 5,907 and 5,908 strings come from one kernel each.

## Use

```python
from superperm import routes as R
from superperm.forest import settle

routes = {r["id"]: r for r in R.read("data/route_training_set/routes.jsonl.gz")}
gap = R.read("data/route_training_set/route_gaps.jsonl.gz")[0]
before, missing, after = R.cut_rows(gap["text"], gap["from"], gap["to"])
status, loops, steps = settle(gap["text"], routes[gap["route"]]["n"])     # exact
```

A digit is a row of that many 1-cycles. The join after it is in brackets unless it is 321, as in the notes of `docs/n7_restrictions`. `entry` is the permutation where the first row is entered. The notes give the exit of the first 1-cycle instead: their start mark 1234567 is entry 2345671 here.

## Checks

`python experiments/route_training_set/check_set.py data/route_training_set` works from the files alone. It rebuilds and checks every string, lays out every route, checks every fill's place and score, settles about 2% of the gaps again and proves the cycle bound again for a sample of 150 main paths per part. `tests/test_routes.py` compares the solver with the older CP-SAT model. While building, the gap filler agreed with the complete n=6 list on 300 gaps, and the main-path layout agreed with `short_companions.py` on 186 paths.

How it was built: `experiments/route_training_set/README.md`.
