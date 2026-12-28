# The fixed record middle at M at most 345

Codex, 28 December 2026. Restricted test for [#261](https://github.com/richardms/superperm-search/issues/261); independent of the region sweeps.

The 98 published 5,905-letter words have 28 main-path texts. Issue #261 identifies their common middle:

```text
6666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664
```

It has **334** distinct 1-cycles, 59 complete rows and five joins of weight four. The following asks whether this middle (exact row lengths and internal joins, in this orientation or its reverse) can be extended at either end into a simple main path that finishes by whole 2-cycles at length at most 5,905 and M at most 345. The ends, including the joins to the middle, are otherwise free. We do not keep any of the original loops fixed.

## Why the list is small

With whole 2-cycles, M is a multiple of five, the score is
(V=M-5(R+J)) (R rows, J excess join weight above three), and the finished length is (5908-V/5).
For length at most 5,905, V must be at least 15. Write r for the extra rows, j for the extra join excess:

```
V = M - 5(59 + 5 + r + j)
r + j <= (M - 15)/5 - 64
```

Since a row of a simple path has at most six 1-cycles:

- M below 334 cannot contain the middle; M=335 needs an additional class but allows no additional row.
- M=340 needs six extra classes and allows one row. It must be of size 6.
- M=345 needs eleven extra classes and allows two rows. These must be 5 and 6 in either order.

In the last two cases all the extra allowance is exhausted by rows, so every added join must have weight three. The five nonidentity permutations of the first three symbols give all possible such joins; the identity rearrangement `123` is a rotation and would revisit the same 1-cycle. Each new row introduces exactly one join, whether added to the left or right. Fix the first permutation by relabelling, and list every split of the added row sequence between the two ends. Reversal covers the other orientation. This gives 10 and 150 **oriented route texts**, not counts of new string classes.

## Result

| M | Route texts | Repeat a 1-cycle | Fail necessary whole-loop cover | Pass cover | Dead by exact finisher | Open |
|---:|---:|---:|---:|---:|---:|---:|
| 335 | 0 | 0 | 0 | 0 | 0 | 0 |
| 340 | 10 | 7 | 2 | 1 | 1 | 0 |
| 345 | 150 | 143 | 6 | 1 | 1 | 0 |

The cover test requires every 1-cycle off the main path to belong to a whole 2-cycle meeting the main path at most once. It may admit too many candidates; exact finishing is then required. The existing `superperm.forest.settle` exhausted both survivors in 644 and 279 steps respectively using a 100,000-step cap; neither hit the cap. No strings were found.

Run:

```sh
python experiments/fixed_middle/m345.py
python -m pytest -q tests/test_fixed_middle_m345.py
```

The first command prints the counts and the two exact verdicts (including their route texts). The tests independently reconstruct every candidate's rotation-class set and all 840 two-cycle supports using literal permutations, compare both crossing and cover outcomes with the table implementation, and rerun the two exact finishes.

## Scope

This excludes the exact fixed middle with **whole-loop finishes only** at M ≤ 345 and length ≤ 5,905. It does not exclude a shortened/changed boundary row, a different middle, other hung components, repeated-window constructions outside this model, or arbitrary 5,905-letter strings. The 160 texts may overlap prior lister work and are not added to any global exclusion tally. There is no change to the record or to the 98 known record-length classes.

For M=365 the same calculation permits at most six new rows (31 new classes, hence exactly six rows and no added join excess). A follow-up could generate compatible left/right extensions separately, reject intersections with the fixed middle and each other by bit masks, then apply the whole-loop cover and exact finisher. That larger list has not been enumerated here.
