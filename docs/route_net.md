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

`experiments/route_net/`: `engine.py` (moves and beam), `net.py`, `train.py`, `evaluate.py` and `table.py` (gaps), `judge.py`, `judge7.py` and `simple.py` (works or dead). Weights: `data/route_net/n6_s0.pt` and `n6_s1.pt`. Needs torch and numba.

```sh
python experiments/route_net/train.py OUT.pt 12 0 4
python experiments/route_net/evaluate.py data/route_net/n6_s0.pt OUT.jsonl 7 val_ends 24 1,2,3,4 0 1
python experiments/route_net/table.py OUT.jsonl
```
