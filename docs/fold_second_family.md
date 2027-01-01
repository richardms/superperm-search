# Does the loop map carry over to the second family of 5,905?

1 January 2027, [issue #364](https://github.com/richardms/superperm-search/issues/364). The [loop map](fold_map.md) predicts in one pass which 2-cycles are pure loops and where each hangs, and the exact solver then tries loops in that order. It was trained on main paths that loops alone finish. The second family ([issue #344](https://github.com/richardms/superperm-search/issues/344), from Julien Launay's [W-0500](https://superpermutations.com/w/W-0500)) also needs two whole 3-cycles and a loop with a hole. Here those three pieces are put in place first, from a known finish, and the map predicts the remaining loops. Nothing was retrained.

**Answer.** The map does carry over: it picks out the right loops far better than chance. **But it is no use here.** With the three pieces in place almost nothing is left to decide. The solver finishes in under 1 ms without help, and one pass of the network takes 11 to 15 ms.

## Results

Steps are the median over three seeds per case, and the solver finished every case with every order. "Right" is the share of the map's first choices (as many as loops are missing) that are loops of a known finish, averaged over the cases.

| | 250 main paths, one place of the pieces each | The path with 31 loops, all 18 places | First family, 36 kernels (control) |
|---|---:|---:|---:|
| Loops missing | 24 to 31 | 31 | 63 to 74 |
| 2-cycles to choose from, median | 54 | 62 | 184 |
| **Right**: by chance | 50% | 51% | 35% |
| blank network, 1 / 4 passes | 43 / 62% | 46 / 62% | 26 / 45% |
| n=6 map, 1 / 4 passes | 71 / 89% | 70 / 89% | 60 / 80% |
| n=6+7 map, 1 / 4 passes | 82 / 84% | 83 / 86% | 90 / 89% |
| **Steps**: perfect order | 27 | 31 | 65 |
| random, one ranking | 50 | 45 | 10,707 |
| `settle`, the standard solver | 50 | 42 | 32,667 |
| blank network, 4 passes | 42 | 66 | 3,438 |
| n=6 map, 1 / 4 passes | 42 / 38 | 53 / 75 | 2,100 / 326 |
| n=6+7 map, 1 / 4 passes | 35 / 35 | 43 / 42 | 95 / 3,501 |

Mean time per case on one core, one job at a time. The first column is a sample of 21 of the 250, the last one 12 of the 36.

| ms | 250 main paths | 31 loops | First family |
|---|---:|---:|---:|
| random, one ranking | 0.9 | 0.8 | 33 |
| `settle` | 1.7 | 1.4 | 41 |
| n=6 map, 4 passes, in all | 58 | 42 | 51 |
| n=6+7 map, 1 pass, in all | 15 | 12 | 17 |

- **Transfer.** The blank network has random weights. It shows what the passes give by themselves, since loops that clash with a chosen one drop out. The trained maps are well above it in both families, and the n=6 map has never seen seven symbols, 3-cycles or holes.
- **The n=6+7 map had learned its own family.** With one pass it has 90% right in the first family and AUC 0.99, against 82% and 0.84 in the second.
- **Little to save.** A perfect order would save about 23 of 50 steps. The n=6+7 map saves about 15 (fewer steps than random on 72% of the 250). The n=6 map saves less, and on the 31-loop path it saves nothing that can be relied on.
- **Why it is so easy.** The pieces settle about 65 of the missing 1-cycles and forbid many 2-cycles. About every second 2-cycle that is still allowed is a loop of the finish, and each place of the pieces has only one or two finishes.
- **The hard part is where the pieces go**, and the map says nothing about that. It was taken from the answer here. The [exact finisher](route_net_second_family.md) finds the pieces and the loops together.

## How it was done

- **Places.** All 20 finishes of each of the 250 main paths were listed again. They put the three pieces in 18 different places per path, 4,500 in all, 16 with one set of loops and two with two. Each whole 3-cycle can be walked in two ways; one that works was taken.
- **Pieces that stand apart.** The two 3-cycles never share a 1-cycle with the main path, and the loop with a hole seldom does; loops link them to it. So the solver treats the main path as one node and each separate piece as one node, and joins all nodes into a tree. It is the same search. Without pieces it takes exactly the same steps as before, and the control repeats the published steps of the first family (10,707, 32,667, 326, 95).
- **What the network sees.** A separate piece is shown as 1-cycles already brought in by given loops, the nearest thing in its training. Showing it as part of the main path instead gives the same picture (70% and 89% right for the n=6 map, 76% and 83% for the n=6+7 map).
- **Every result is checked.** Each finish found was built into a full string and checked.

## Limits

- The 250 main paths are close relatives. Read the counts as one family tested once, not as 250 independent cases.
- The pieces came from known finishes. This does not test finding a finish from nothing, and it cannot lead to a 5,904.
- "Right" counts against the nearest known finish of that place. In the first family the stored list of finishes may be incomplete, so its figures can be slightly low.

## Files

`experiments/fold_second/`: `cases.py` (places of the pieces), `placed.py` (solver and map with pieces in place), `evaluate.py`, `table.py`. `data/fold_second/`: the 4,500 places, the runs, and `alone.jsonl.gz` with the runs used for the times. Main paths from W-0500 by Julien Launay, CC BY 4.0, and the strings made from it. Needs torch, numba and python-sat.

```sh
cd experiments/fold_second
python cases.py ../../data/route_net_second/main_paths.json cases.jsonl.gz
python evaluate.py second second.jsonl
python table.py second.jsonl
```
