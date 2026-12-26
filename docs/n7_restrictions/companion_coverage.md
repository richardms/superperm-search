# Which classes must the main path visit?

For the ordinary **16-row companion with 13 holes and no pure loops**, the main path must visit **at least 10 of 22 classes**. The set of 22 depends on the reading. For the 12-row companion with eight holes and no pure loops, the main must visit one of eight classes, even though each has two eligible suppliers.

These are necessary conditions in the [mixed family](README.md#the-mixed-family) at length 5,904. The test gives a positive lower bound for every reading of **29 of the 126** options with at most 16 companion rows in [mixed_options.csv](mixed_options.csv). It does not remove any option or establish that a surviving forest extends to a route. The counts refer to the 21 December table, before any [exchange](exchange.md) filters.

## A bound from the incidence forest

Fix a companion with class set $C$. A complete support or pure loop is eligible if it meets $C$ in at most one class. For $i=0,1,2$ let $Z_i$ contain the classes outside $C$ in exactly $i$ eligible **complete** supports. Use $Z=Z_0\cup Z_1\cup Z_2$ as the target. These classes need not be missing positions on the companion's own circles.

Choose up to seven complete supports and up to $B$ pure loops. Keep $C$ and require the incidence graph of the chosen pieces and their classes to be a forest. If the maximum number of distinct targets covered is $q$, the main must visit at least $|Z|-q$ targets.

**Proof.** Delete the main path from the [incidence tree](README.md#why-a-tree-is-enough) and discard any pieces besides the companion that miss $Z$. Deletion cannot create a cycle. The remaining pieces therefore give a candidate in the maximisation. Every target they miss must have been covered by the main. This also explains why choosing fewer than seven complete supports is allowed.

To add a piece, check each current component separately. Two different classes of the new piece in one component close a cycle along the path already connecting them. Otherwise adding the piece simply joins the components it touches, along with any new classes. Several pieces can meet at the same class. A pairwise intersection test alone misses longer cycles.

The [checker](companion_coverage.py) tries the complete supports first and then the loops. It skips a piece if it adds no new target, since deleting it preserves feasibility. At any branch the sum of the largest remaining individual target counts, up to the two budgets, bounds the possible gain from above. This ignores conflicts and counts overlaps repeatedly, so pruning when even this gain cannot improve the best coverage is safe.

## Why the 16-row bound improves

Take `6664466644666364` starting at `1234567`, with 13 joins `321` followed by `213`, `312`, `321`. There are 205 eligible complete supports. One outside class has no supplier and 16 have exactly one.

Consider those 17 targets first. Of the 11 relevant supports, five pairs compete. Each pair shares three classes, so at most one member of each pair can be used.

| Targets covered | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Pair 5 |
|---|---|---|---|---|---|
| Two | `15743` | `12675` | `13426` | `17534` | `14362` |
| One | `12576` | `14753` | `15267` | `16752` | `17435` |

The remaining support `13624` covers one. Covering 11 targets would require all five two-target supports. But `12675` and `17534` meet at `1267534`, `17534` and `13426` at `1753426`, and `13426` and `12675` at `1342675`. These three distinct classes close a cycle. With $B=0$, at least **seven of the 17** must therefore be on the main.

Adding the five classes with two suppliers gives 22 targets. Only 16 eligible supports meet them. For each of the two distinct class sets from the four cyclic readings, the [tests](../../tests/test_companion_coverage.py) try all 26,333 subsets of at most seven of these supports. They check acyclicity independently by counting edges, vertices and components. The largest coverage is 12, so **ten of the 22** must be on the main. Both bounds apply. Do not add them, since the two target sets overlap.

For this companion the CSV gives $(r,G)=(81-B,9+B)$ for $B=0,\ldots,5$. The corresponding lower bounds on hits among the 22 are **10, 7, 4, 3, 1, 0**.

## Two checks on the method

- For `6646664666466` with closing join `4231`, the six classes in [the report](README.md#six-holes-in-the-13-row-companion) are exactly $Z$. The bounds are four hits for $B=0$ and three for $B=1$.
- For `664664664664` with all joins `321`, both $Z_0$ and $Z_1$ are empty. The eight members of $Z_2$ have 16 different suppliers. No eligible complete support can cover two, so seven pieces leave at least one for the main when $B=0$. This applies to both Stage 7 at $(r,G)=(84,3)$ and Stage 8 at $(85,2)$.

## Independent sets and partial rows

For [#22](https://github.com/richardms/superperm-search/issues/22), take a set $W$ outside the companion with at most one member in each eligible complete support and each eligible pure loop. The main must visit at least $|W|-7-B$ members. **This does not limit a main row to one hit.** A short row can use part of a circle that meets the companion twice.

For the 13-row companion above, the [test](../../tests/test_companion_coverage.py) checks a 26-class set, so the main needs at least $19-B$ hits. The five marks starting at `3174562` visit three targets (`1745623`, `1374562`, `1743562`) and just one companion class (`1734562`). The sixth mark would visit a second companion class. This is a local example only.

For this set, checking all 5,040 starts gives maxima **1, 2, 2, 3, 3, 1** for row lengths one through six with at most one companion class. At a row boundary with $k$ rows left, at most $3k$ more hits are possible. For a tighter bound, maximise the sum of the row maxima over lengths with the required remaining mark total. Ignoring joins and repeated classes can only increase this upper bound. Recompute the maxima for each companion and target set.

## All short options

$t$ counts rows, $h$ counts unused row positions and $y$ counts joins of shift four. **Readings** counts row words with their joins modulo cyclic shifts. **Eligible** counts complete supports. Ranges are over readings. The last column gives the minimum number of main hits across readings, in order from $B=0$ to the largest recorded $B$. A zero means only that this test gives no uniform positive bound.

The 126 CSV rows comprise 119 different $(t,h,y,B)$ choices. Seven choices occur in both stages. Count both rows when applying a bound to the CSV. In particular, the ordinary 13- and 14-row cases with $h=10$ and $11$ have $B=0$ at $(r,G)=(84,6)$ and $(83,7)$ respectively.

| t | h | y | Options | Readings | Eligible | Z₀ | Z₁ | Z₂ | Main hits from B = 0 upwards |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1 | 0 | 13 | 1 | 480 | 0 | 0 | 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 2 | 2 | 0 | 11 | 4 | 440-457 | 0 | 0 | 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 4 | 0 | 1 | 4 | 1 | 398 | 0 | 0 | 0 | 0, 0, 0, 0 |
| 5 | 1 | 1 | 3 | 2 | 383 | 0 | 0 | 0 | 0, 0, 0 |
| 6 | 6 | 0 | 7 | 4 | 368-372 | 0 | 0 | 0 | 0, 0, 0, 0, 0, 0, 0 |
| 6 | 7 | 0 | 4 | 4 | 385 | 0 | 0 | 0-1 | 0, 0, 0, 0 |
| 7 | 8 | 0 | 3 | 16 | 363-370 | 0 | 0-1 | 0-1 | 0, 0, 0 |
| 10 | 6 | 0 | 19 | 2 | 308-315 | 0 | 0 | 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 10 | 10 | 0 | 3 | 3 | 299-302 | 0 | 1-3 | 2-5 | 1, 0, 0 |
| 11 | 11 | 0 | 2 | 4 | 283 | 0 | 1 | 2 | 1, 0 |
| 12 | 8 | 0 | 15 | 1 | 272 | 0 | 0 | 8 | 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 12 | 12 | 0 | 1 | 23 | 259-275 | 0-2 | 0-2 | 0-12 | 0 |
| 13 | 6 | 1 | 4 | 1 | 250 | 2 | 4 | 0 | 4, 3, 2, 1 |
| 13 | 10 | 0 | 9 | 1 | 261 | 4 | 4 | 2 | 4, 3, 2, 1, 0, 0, 0, 0, 0 |
| 14 | 11 | 0 | 8 | 4 | 256 | 4 | 3 | 1 | 5, 4, 3, 2, 1, 0, 0, 0 |
| 15 | 8 | 1 | 2 | 4 | 222-230 | 6-8 | 2-4 | 0-2 | 6, 5 |
| 15 | 12 | 0 | 7 | 24 | 213-268 | 0-4 | 0-18 | 0-6 | 0, 0, 0, 0, 0, 0, 0 |
| 15 | 14 | 0 | 1 | 5 | 236-241 | 2-4 | 4-6 | 10-12 | 4 |
| 16 | 9 | 1 | 1 | 18 | 210-224 | 5-9 | 0-5 | 0-8 | 6 |
| 16 | 13 | 0 | 6 | 4 | 205 | 1 | 16 | 5 | 10, 7, 4, 3, 1, 0 |
| 16 | 14 | 0 | 3 | 10 | 215-232 | 3-9 | 3-6 | 3-8 | 5, 4, 3 |

## Replay

After $i$ rows with $h_i$ holes, put $d_i=t h_i-i h$. Since $d_0=d_t=0$, cutting just after a maximum gives a cyclic reading with all prefix values nonpositive. Relabelling its first mark to `1234567` preserves intersections. The search enumerates all such prefixes without a repeated class, tries all five ordinary join codes and all 23 codes for a required four, and checks exact closure. It removes duplicate cyclic shifts, keeping the joins attached to their rows. With one four it then starts immediately after the four to match the report's class names.

Run from the repository root with Python 3.10 or later. The first command prints the table rows. The second lists the targets, their suppliers and the hit bounds for each reading. Substitute any triple from the first three columns.

```sh
python docs/n7_restrictions/companion_coverage.py
python docs/n7_restrictions/companion_coverage.py --show 16 13 0
python -m pytest -q tests/test_companion_coverage.py
```
