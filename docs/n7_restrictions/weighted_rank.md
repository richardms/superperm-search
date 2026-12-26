# A weighted lower bound on cycle rank

For the three saved 73-row paths on which seven complete supports can close just
five cycles, adding the required pure loops brings the lower bounds on the full
rank to **18, 20 and 18**. These are the paths starting at `1273546`, `1276453`
and `1764523`, respectively. The [binary test in #14](https://github.com/richardms/superperm-search/issues/14#issuecomment-7985274021)
gave 15 on each. This note checks the extension in [#32](https://github.com/richardms/superperm-search/issues/32).

## Proof

Fix the main and companion. A piece is adjacent to each rotation class it visits.
Suppose the total number of incidences is 720 plus the final number of pieces
minus one, the budget for a tree. Write $R$ for the cycle rank of the final graph,
$U$ for the number of uncovered classes and $c$ for the number of components
containing pieces. Counting edges minus vertices plus components gives
$R=U+c-1\ge U$.

For each candidate piece $P$, count the cycles it adds to the fixed graph alone.
For the class sets $C$ of its components containing pieces, this is

$$w(P)=\sum_C \max(0, |P\cap C|-1).$$

A first contact joins a component and each further contact with it closes a cycle.
Placing other pieces first can add contacts or merge components, so the increment
cannot decrease. Thus the sum of $w(P)$ over all chosen pieces is at most $R$.

Give each class outside the fixed pieces weight $0\le y_i\le D$, with $D>0$.
Other classes have weight zero. Choose $L\ge0$ and take the maximum of
$\sum_{i\in P}y_i-Lw(P)$ over all 504 complete supports and separately over
all 840 pure loops. Call the maxima $a$ and $b$. Include even pieces that would
already close cycles.

Uncovered classes carry weight at most $DU$. Summing the scores for $u$ supports
and $B$ loops counts each covered outside class at least once. Hence

$$\sum_i y_i \le DU + ua + Bb + LR \le ua + Bb + (D+L)R,$$

$$R \ge \left\lceil\frac{\sum_i y_i - ua - Bb}{D+L}\right\rceil.$$

The binary test uses $D=L=1$ and the indicator of a set meeting each piece in
at most $1+w(P)$ classes, so both maxima are at most one.

## Check the examples

Run from the repository root with Python 3.10 or later and assertions enabled.

```sh
python docs/n7_restrictions/weighted_rank.py
python -m unittest discover -s tests -p test_weighted_rank.py
```

The first 28 inputs are the [saved readings](https://github.com/richardms/superperm-search/blob/595615e6e30e1be93f97936b1db2a2b695d73664/docs/n7_restrictions/short_companions_mains.txt)
with a support-only minimum below ten in [the end test of #25](https://github.com/richardms/superperm-search/blob/595615e6e30e1be93f97936b1db2a2b695d73664/docs/n7_restrictions/short_companions.md#the-end-test).
These give 16 distinct main class sets. The last 11 inputs are the
[additional readings supplied in #14](https://github.com/richardms/superperm-search/issues/14#issuecomment-7987020381).
They fell below the saving threshold of seven eligible supports. They add three
distinct main class sets, bringing the total to 19 across 39 readings.

| Additional readings | Rows | Start | Eligible supports | Binary bound | Weighted bound |
| ---: | ---: | --- | ---: | ---: | ---: |
| 5 | 73 | `1276453` | 6 | 16 | 18 |
| 5 | 75 | `1276453` | 6 | 17 | 20 |
| 1 | 75 | `1634527` | 5 | 19 | 22 |

The checker verifies the weighted bound for each
listed reading independently of the selection test. It uses the closed companion
`6666466662` from `1234567`, $u=7$ and $B=87-r$ for a main of $r$ rows.

Each line of [weighted_rank.txt](weighted_rank.txt) gives the main start, row word,
$D$, $L$, claimed lower bound and one base-36 digit per outside class in
lexicographic order after rotating each class to start with 1. Each row digit
gives its length. A bracketed code replaces the outgoing `321` join.
For example, the second reading has $B=14$, $D=32$, $L=4$, total weight 3044,
$a=216$ and $b=60$, giving $\lceil(3044-7\cdot216-14\cdot60)/36\rceil=20$.

| Certified lower bound | Readings |
| ---: | ---: |
| 18 | 21 |
| 20 | 12 |
| 21 | 3 |
| 22 | 2 |
| 23 | 1 |

To find weights, solve a linear programme with $D+L=1$, maximising
$\sum_i y_i-ua-Bb$ subject to the weight bounds and all the piece scores being
at most $a$ or $b$ as appropriate. Allow either maximum to be negative. For
integer scales $q=1,\ldots,127$, then 1000 and 100000, round $qD$ and each
$qy_i$ to the nearest integer. Skip zero caps, clamp the weights to the new cap
and take the new penalty to be $q$ minus that cap. Recompute both maxima exactly
and keep the first scale giving the largest rounded-up lower bound. A different
solver may suggest different weights. Only the integer checks enter the proof.

These bounds need not be attained. They measure cycles at fixed paths and say
nothing about how many edits could produce a lead. All 39 readings reported
below ten support cycles now have a full-rank lower bound of at least 18.
This check does not establish completeness of the original traversals or
remove another option or profile.
