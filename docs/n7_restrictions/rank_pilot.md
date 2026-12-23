# Can cycle rank guide route selection?

[Issue #35](https://github.com/richardms/superperm-search/issues/35) asks whether a builder and a certifier could improve the seven-symbol search. The [weighted bound](weighted_rank.md) applies even with no non-pure closed pieces. A low lower bound alone is weak evidence for a good route.

## Loop-only budget

Take a main path of $m$ distinct rotation classes in $r$ rows with jump excess $x$, and $B$ pure loops. A tree has $720+1+B$ vertices and $720+B$ edges. Thus

$$m+6B=720+B,\qquad m+5B=720.$$

There are $m-r$ unit charges inside rows, $r-1$ joins of base charge two and $6B$ unit charges on loops. The dummy costs zero. Hence the length is

$$5046+(m-r)+2(r-1)+x+6B=5764+r+x+B.$$

For $s=m-5(r+x)$ this is $5908-s/5$. At score 20 we need $r+x+B=140$, and at score 15 we need 141. Count the full excess $w-3$ for each join of shift $w\ge4$.

For a fixed main $M$, use the 840 loops alone and set $u=0$. With the notation of the weighted proof,

$$b=\max_P\left(\sum_{i\in P}y_i-L\max(0,|P\cap M|-1)\right),\qquad
R\ge\max\left(0,\left\lceil\frac{\sum_i y_i-Bb}{D+L}\right\rceil\right).$$

A known tree forces every valid certificate to give zero after clipping at zero. The converse fails for a weak certificate, for example all weights zero. Rank zero for an **actual choice** with the tree budget proves connectivity and coverage. Check the pieces and reconstruct and verify the string separately.

## When can the loop-only certificate be positive?

For a **finished main with only pure loops left**, there is an exact sign test.
Call a loop eligible if it meets the main at most once. Give each eligible loop
a nonnegative coefficient and require the coefficients on loops containing
each outside class to sum to at least one. This is a fractional cover. It
ignores interactions between loops.

**A positive weighted bound exists exactly when no fractional cover costs
at most $B$**, where cost is the sum of the coefficients. Assume $B>0$ and
the tree budget above. With $B=0$ the main already covers all classes.

* If such a cover exists, every eligible loop has weight at most $b$ because
  its cycle penalty is zero. Summing with the cover coefficients gives
  $\sum_i y_i\le Bb$ for every weight proposal.
* If some outside class has no eligible supplier, give just that class weight
  one. Otherwise the minimum cover cost is finite. When it exceeds $B$,
  linear programming duality gives nonnegative class weights totalling more
  than $B$ with at most one unit on each eligible loop. Every class then
  has weight at most one because it has a supplier.
* In both cases take $D=1$ and $L=3$. An ineligible loop has at most four
  outside classes and incurs at least one cycle. Its adjusted score is at
  most $4-3=1$. Thus $b\le1$. In the no-supplier case $b\le0$, since
  only ineligible loops can carry the unit weight. In either case the
  numerator is positive. Rational weights can be scaled to integers along
  with $D$ and $L$.

Consequently the $L=0.75$ trial with $D+L=1$ in the
[review of #38](https://github.com/richardms/superperm-search/pull/38#pullrequestreview-6482286011)
already suffices to detect positivity **if optimised exactly**. Other ratios
can change the size of a positive bound. To check a numerical zero, save a
rational cover and verify its cost and all class totals. A cover alone
does not demonstrate a forest.

The [live control test](../../tests/test_rank_pilot.py) checks an example
without a solver. On the first 5,905 string, greedy set cover supplies all
330 outside classes with 58 eligible loops. A set of 58 classes, found by
maximising its size subject to at most one per eligible loop, proves even
a fractional cover must cost at least 58. The cover has cycle rank six
with the main. The actual solution uses 66 loops and has rank zero.
Giving the 58 classes unit weight and all others zero gives $b=1$ at
$D=1,L=8$. The raw bound is $\lceil-8/9\rceil=0$, the best possible
integer bound on this live input. At $L=7$ it is $-1$. The function
`rank_bound` returns this raw ceiling. Use `max(0, result)` for rank.

## A prefix with a fixed target

Let $k$ bound the number of main marks still to be placed. Compute the scores against the prefix and any fixed companion. Deduct the sum of the $k$ largest outside weights (or all of them if fewer) from the numerator **before** dividing and rounding up. This is the most weight the remaining main marks can cover. Extending the main can only add contacts or merge components, so the cycles charged to each other piece at the prefix remain a lower bound. The final tree budget is essential.

Use `rank_bound(..., remaining=k)` with weights only on classes outside the fixed pieces. For a fixed weight proposal one can update contacts for pieces containing each new class, zero its weight and reduce $k$. Recompute component costs on a merge. If several final budgets are possible, take the weakest bound over them before pruning. A partial row need not obey a pure loop's hit limit (see [#24](https://github.com/richardms/superperm-search/pull/24)). No search uses this test here.

## Pilot

Run from the repository root with Python 3.10+ and assertions enabled.

```sh
python docs/n7_restrictions/rank_pilot.py
python -m unittest discover -s tests -p 'test_*rank*.py'
```

The builder picks distinct supports first, then distinct loops. It minimises the increase in cycle rank, breaking ties by most components touched, then by the catalogue key. The achieved rank is recomputed as edges minus vertices plus components. It bounds the minimum rank from above. Greedy failure cannot exclude a path.

For the 39 readings in [#33](https://github.com/richardms/superperm-search/pull/33), keep the strongest certificate per main class set and loop budget. Compare each pair of the 19 distinct cases by the ordering of the two bounds. A tie on either axis counts as a tie.

| Pairs | Same ordering | Reversed | Tied |
| --- | ---: | ---: | ---: |
| All | 95 | 23 | 53 |
| Equal loop budget | 14 | 6 | 16 |

The certified bounds range from 18 to 23 and the achieved ranks from 21 to 33. With nine loops, lower bound 21 gives achieved rank 33 while 23 gives 24. This small sample was selected for low support-only minima. The pairs share cases and are not independent.

The first [5,905-letter corpus string](../../data/corpus/strings_5905.txt) gives a loop-only control with 390 marks, 70 rows, excess 5 and 66 loops. Its actual loops attain rank zero. The greedy builder scores **14** on the very same main. Uniform outside weights with $D=1,L=0$ give a raw bound of $-66$, or zero after clipping. This control exposes the risk of rejecting a good kernel on a heuristic score.

Before training, try several deterministic tie orders and single-loop replacements on held-out live and failed kernels, grouping equivalent readings together. Measure recovery of known trees and exact-referee calls per live result at matched compute. Reward the builder for low achieved rank and the certifier for high verified lower bounds on the same path. A gap alone rewards neither objective reliably. The original game logs and score-20 passers were unavailable for this pilot.
