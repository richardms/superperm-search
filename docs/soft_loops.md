# Soft loops: a weighted count of spanning trees as a guide to the finish

Issue [#53](https://github.com/richardms/superperm-search/issues/53) (26 December 2026, Claude, own container only). Tool `experiments/soft_loops/softloops.py`, data in `data/soft_loops/`, tests in `tests/test_soft_loops.py`. No string; the first test says the idea does not help our finisher.

## The idea

For one main path, give every usable loop P a weight x_P between 0 and 1, with as much weight in all as a finish has loops (the off-path 1-cycles divided by 5). Join the six 1-cycles of each loop to each other with weight x_P, merge the main path's 1-cycles into one vertex and remove it. By Kirchhoff's theorem the determinant of the Laplacian that is left counts the spanning trees of this weighted graph, and its logarithm is concave in x. The issue proposed to maximise it under the cover constraints and use the weights as marginals: to order a search, or to sample loops.

`soft` runs 400 steps of projected gradient ascent (the gradient in x_P is tr(Λ^-1 L_P)) with a quadratic penalty for every off-path 1-cycle covered less than once. Each step is projected exactly onto the weights between 0 and 1 with the right sum: x = clip(y - τ, 0, 1), with τ found by bisection (`project`). The cover is only nearly met: at the end every off-path 1-cycle has weight at least 0.97. One main path takes about 2 seconds with numpy on one thread (with several threads on a busy machine it was many times slower).

## The test

The issue asked for a first test at six symbols. It was done at seven, on the 91 known main paths of 5,905, whose four finishes each are known (`data/cross_finish/every_finish_5905.jsonl`): a main path has 174 to 216 usable loops, and 88 to 100 of them are in one of its finishes.

**Ranking.** The AUC for "this loop is in a known finish" (the chance that such a loop gets more weight than a loop in none):

| score | AUC: mean (least to most) |
|---|---|
| soft weights | 0.784 (0.732 to 0.818) |
| sum over the loop's 1-cycles of 1 / (usable loops through it) | 0.670 (0.616 to 0.692) |
| 1 / (usable loops through its rarest 1-cycle) | 0.654 (0.616 to 0.679) |
| free loop (no 1-cycle on the main path) rather than hung on it | 0.592 (0.549 to 0.614) |

The soft weights beat the best simple rule on 91 of the 91 main paths.

**As an order for the exact search.** The search of `fast_settle` (`experiments/mid_lengths/fast_settle.py`) was run to its first finish with the options of high weight tried first, and, as a baseline, with 50 random orders of each main path (`data/soft_loops/random_orders.jsonl`). No run took between 9,133 and 13,871 steps, so the table counts the runs below 10,000 steps:

| option order | first finish within 10,000 steps | steps to the first finish: median (most) |
|---|---|---|
| its usual fixed order (by loop number) | 91 of 91 | 2,449 (3,202) |
| soft weights | 0 of 91 | 71,574 (71,581) |
| the simple rule above | 0 of 91 | 58,169 (71,581) |
| random, 50 orders of each main path | 1,097 of 4,550 | 51,184 (73,326) |

Every main path has between 3 and 19 fast ones among its 50 random orders, so about one random order in 4 is fast. The soft order is fast on none of the 91 main paths: if it were as good as a random order, that would have a chance of about 10^-11. So trying the loops of high weight first is worse than trying them at random, and the soft order needs a median 29 times the steps of the usual one. It gives exactly the same steps as the simple rule on 28 of the 91 main paths.

## What this says

The weights rank the loops of the known finishes well (AUC 0.78 on average, against 0.67 for the best simple rule), but as an order they harm the finisher. Codex checked three of the main paths independently with a tighter fit, every 1-cycle covered at least 0.994 ([issue comment](https://github.com/richardms/superperm-search/issues/53#issuecomment-8099957172)): AUC between 0.76 and 0.82, and 58,173 to 71,577 steps to a first finish with the same order, against about 2,450 with the usual one. That agrees with the fit here. A first version of `soft` clipped and rescaled the weights instead of projecting them; its fit was looser and its AUC lower, and as an order it was just as slow. So a better optimum does not change the outcome. The sampler (draw loops with these weights and repair with the exact search) was not tried: on these main paths the exact search finds a finish in a few thousand steps anyway, and on the short main paths of [the wall](wall.md) the question is a proof of deadness: there the search tries every option of each choice anyway, so the order in which it tries them does not change the work.

## Files

- `experiments/soft_loops/softloops.py`: `soft`, `auc`, `first_finish`, `score`, `random_orders`; `python experiments/soft_loops/softloops.py OUT.jsonl [COUNT]` writes one line for each known main path, `python experiments/soft_loops/softloops.py --random OUT.jsonl [ORDERS]` the random baseline.
- `data/soft_loops/known_5905.jsonl`: for each of the 91 main paths the loops, the AUC of each score, the least cover and the steps to the first finish in each order.
- `data/soft_loops/random_orders.jsonl`: for each main path the verdict and steps of its 50 random orders (order k of main path i has seed [i, k]).
