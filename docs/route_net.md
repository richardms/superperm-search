# A small network trained at n=6 only

The first network on the [route training set](route_training_set.md). It has 124,082 weights and passes messages between 1-cycles and 2-cycles, so the same weights run at n=6 and n=7. It learned from n=6 training gaps and n=6 training routes and saw nothing of n=7. It has two outputs: a choice of the next row in a gap, and a works-or-dead score for a whole route. Two training runs (seeds 0 and 1, 12 passes, 11 minutes each on 4 CPU cores) show how much varies by luck. The final weights are reported, not the best ones.

## Rebuilding cut routes

All methods use the same legal moves and a beam of 32. **Random** picks any legal row. **Habit** uses how often a join and row length follow the row before in n=6 training routes. The table gives the share of gaps with at least one confirmed working fill among the first ten. The evaluator reuses the gap’s listed answers and dead fills. For other fills it calls the exact solver, which can return `open` if it reaches the search limit. The gaps have 4 to 15 rows, except in the last line, where they have 4 to 31.

| Held-out gaps | Number | Random | Habit | Network, seeds 0 / 1 |
|---|---:|---:|---:|---:|
| n=6, both sides fixed | 158 | 9% | 30% | 54% / 61% |
| n=6, open end | 240 | 71% | 98% | 98% / 99% |
| n=7, 5,905 family (`val_ends`) | 73 | 36% | 58% | 89% / 89% |
| n=7, 5,906 and 5,907 family (`test`) | 93 | 25% | 49% | 65% / 52% |

- Shorter gaps are nearly all solved by every method at n=7, because few fills are legal.
- On the 5,906 and 5,907 family the second run is no better than habit (48 against 46 gaps). The gain there is **not established**.
- Many fills in that family stay undecided. The final attempt has a 300,000-node limit after shorter attempts at 3,000 and 100,000 nodes. An open fill earns no credit. A zero for a gap does not prove that its fills are dead or that the gap cannot be repaired.
- The gaps come from few routes, so they are not independent.

## Works or dead

AUC: 0.5 is chance, 1 is perfect.

| Routes | Score and row count | Best simple count | Network, seeds 0 / 1 |
|---|---:|---:|---:|
| n=6 `test`, 819 work of 2,397 | 0.897 | 0.930 | 0.964 / 0.965 |
| n=6 `test`, only among routes of equal score and rows | 0.5 | | 0.868 / 0.872 |
| n=7 `val_ends`, 36 work of 120 | 0.715 | | 0.958 / 0.890 |
| n=7 score 15: the 91 working routes against the 32,949 dead ones that pass the fast test | | 0.505 | 0.967 / 0.934 |

The simple counts are the usable loops left, the mean and least number of usable loops for a 1-cycle still to be covered, and how many 1-cycles have two or fewer. At n=7 they were taken on every eighth route.

The last line matters most: earlier learned rankers did not transfer to n=7 as search guides, and the fast test cannot separate these routes. But 1,069 and 2,252 dead routes still rank above the median working one. **The 91 working routes are one family**, so this may be one structure recognised many times. Every known score-20 route is dead, so nothing here shows that the network can find a 5,904.

## Files

`experiments/route_net/`: `steer.py` (search), `engine.py` (moves and beam), `net.py`, `train.py`, `evaluate.py` and `table.py` (gaps), `judge.py`, `judge7.py` and `simple.py` (works or dead). Weights: `data/route_net/n6_s0.pt` and `n6_s1.pt`. Needs torch and numba.

```sh
python experiments/route_net/train.py OUT.pt 12 0 4
python experiments/route_net/evaluate.py data/route_net/n6_s0.pt OUT.jsonl 7 val_ends 24 1,2,3,4 0 1
python experiments/route_net/table.py OUT.jsonl
```

## Steering a search

`steer.py` takes a known kernel, cuts a stretch out, refills it at the wanted score and checks each new kernel once per run, up to reversal. All four kinds ran for the same time on one core each. Settings were fixed after short trials with other seeds.

- **none**: random legal fills, any kernel found so far is changed next
- **simple**: fills from the habit table, kernels that pass the fast test preferred
- **mixed**: fills from the habit table, kernels the network scores higher preferred
- **net**: fills from the network, kernels it scores higher preferred

At n=7 the fast test runs first. A rejection is logged as `dead` with the pass flag and solver node count both zero. Only passers reach the exact forest solver. At n=6 every candidate reaches it. If the solver reaches its limit, the result stays `open` and gives no exclusion.

"Checked" gives the reported number of settled kernels summed across runs. "Working" counts distinct kernels. When recounting the logs, count only `works` and `dead` as settled. The n=7 fast test uses `gprop` from the shared project folder. Neither that dependency nor the per-run logs are included here.

| Search | | none | simple | mixed | net |
|---|---|---:|---:|---:|---:|
| Control n=6, goal 872, dead starts, 2 runs of 40 s | checked | 6,332 | 9,625 | 8,125 | 825 |
| | working, of the 40 known | 40 | 39 | 40 | 40 |
| Control n=7, goal 5,905, dead starts near the known family, 2 runs of 4 min | checked | 41,229 | 47,314 | 22,867 | 1,468 |
| | working, all known before | 5 | 8 | 4 | 6 |
| n=7, goal 5,905, starts outside the known family, 1 run of 5 min | checked | 20,926 | 13,119 | 5,775 | 557 |
| | working | 0 | 0 | 0 | 0 |
| **n=7, goal 5,904, 3 runs of 6 min** | checked | 80,302 | 32,872 | 62,978 | 1,262 |
| | pass the fast test (different ones) | 373 | 518 | 402 | 166 |
| | **working** | **0** | **0** | **0** | **0** |

The 5,904 runs reported 120,142 distinct score-20 kernels as dead and none as open. Only 520 distinct kernels passed the fast test and reached the forest solver.

- **In equal time the network adds nothing measurable.** It needs far fewer checks: at n=6 about an eighth of what the unsteered search used, and at n=7 6 working routes in 1,468 checks against 5 in 41,229. But it is slow and the exact solver takes milliseconds, so the plain searches check 26 to 64 times as many at n=7.
- The n=7 control is noisy: the network found all 6 in one run and none in the other. The network had seen most of the 40 working n=6 routes in training.
- **The four searches keep meeting the same few kernels.** Together they found only 520 different score-20 kernels that pass the fast test, and the simple one alone found 518. Starting near known kernels looks used up at this step size.
- These are searches near known kernels, not a proof that no 5,904 kernel exists.
- 243 score-15 kernels were undecided at 300,000 steps. At 20 million steps about 200 are dead, none works and about 40 stay undecided.
