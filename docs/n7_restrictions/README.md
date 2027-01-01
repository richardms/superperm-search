# Seven-symbol superpermutations at length 5,904

**Research report · Updated 24 December 2026 · Computer-assisted necessary conditions**

The [project corpus](../../data/corpus/first_corpus/strings_5905.txt) contains two words of length 5,905. Each contains all 5,040 permutations. Can we save one more character?

**If the minimum is 5,904, a shortest order chosen to maximise one-letter shifts has at most eight non-pure closed pieces. If it has eight, at least seven must be complete.** This leaves two families at that ceiling.

| Family at 5,904 | What remains | Strongest restriction on the jumps |
|---|---|---|
| Seven complete pieces and one companion | **154 main profiles** with **666 companion options** | At most one shift of four in the entire decomposition. All remaining joins between rows have shift three. |
| Eight complete pieces | **19 combinations** of jump excess and pure-loop count | At most two units of jump excess. A shift of five is possible only with zero or one pure loop. |

The minimum remains open. Cases with fewer closed pieces, including zero non-pure closures, fall outside this two-family count. An open case has survived the recorded tests. We have no construction at 5,904 from any of them.

**24 December.** The [short-companion searches](short_companions.md) rule out 85 options across sixteen fully eliminated ordinary-main profiles and several partially covered profiles. The [peak searches](mixed_current.md#why-the-peak-range-is-exhaustive) independently remove the four options in the last three score-four profiles with a four on the main. The table above counts these disjoint results. If we also accept the [long-companion reports](long_companions.md), **291 options in 91 profiles** remain. Those traversals have yet to be repeated independently. All six searches in the [queue projection](queue_projection.md) are finished and counted here. So is a seventh search, beside the five classes of the one-row companion, which the projection does not list.

[Mixed results and replay](mixed_current.md) · [Search completions and next stages](results_2026-12-23.md) · [Profile history](mixed_profiles.csv) · [21 December option catalogue](mixed_options.csv) · [All-complete cases](all_complete.csv) · [Run the checks](#verification)

One earlier result explains why the search looks beyond the known construction. If a main path contains the specific consecutive 390-mark segment of the 70-row construction, up to relabelling, the project’s covering bound already forces length at least 5,905. This requires the ordered marks and joins. Sharing its row lengths or its rotation classes alone is insufficient.

The wider search across lengths gives the following upper bounds on $u$, the number of non-pure closed pieces. The open path and pure loops are excluded from $u$.

| Hypothetical minimum length | 5,901 | 5,902 | 5,903 | 5,904 |
|---|---:|---:|---:|---:|
| Upper bound on $u$ | 4 | 6 | 7 | 8 |

## From an order to rows

Choose one occurrence of each permutation and order them by position. For consecutive permutations $p,q$, let $w(p,q)$ be the least positive number of letters to append to reach $q$ using suffix–prefix overlap. The merged length is $7+\sum w$. Using these shortest shifts cannot increase the length of the original word, even when it contains repeated permutations.

A **rotation class** consists of the seven cyclic rotations of a permutation. There are $5040/7=720$ classes. A shift of one follows the class around. Mark each source of a larger shift and also the final permutation.

Close the order temporarily with a dummy edge. If $P$ is this cyclic successor map and $R$ rotates one place to the left, set $S=R^{-1}P$. The unmarked permutations are fixed by $S$. Its cycles on the marks give the pieces. Opening the cycle containing the dummy gives the **main path**. The others are **closed pieces**.

| Term | Meaning in this report |
|---|---|
| Row | One to six successive marks on an insertion circle. Within the row, `abcdefg` steps to `acdefgb`. The first letter is the pivot. |
| Pure loop | A six-mark closed circuit of shift-two steps. $B$ counts these separately. |
| Complete piece | A non-pure closure with five full rows covering all 30 classes that induce a given circular order on five fixed letters. |
| Companion | In the mixed family, the eighth non-pure closure alongside the seven complete pieces. |
| Support | The set of rotation classes occupied by a piece. |
| Reading | A particular sequence of marked rows and joins. Different readings can have the same support. |

A row word lists mark counts. A join code lists the positions of the dropped letters in their new order. For example, `321` drops three letters, appends them in reverse order and moves the last appended letter to the front to obtain the next mark. It retains the pivot. The code `4231` is one specific shift of four.

### Why a tree is enough

Make a bipartite graph with a vertex for each piece and each class. Every mark is an edge between its piece and its class. The graph is connected because a component would be invariant under both $R$ and $S$, hence under the single cycle $P$.

The project uses the following reduction. Choose a shortest order, breaking ties by maximising unit shifts. The graph of that order must be a tree.

1. Charge a marked arc $p\to q$ the amount $D(p,q)=w(p,Rq)-1$, with zero charge for the dummy. If $a=w(p,Rq)$ and $b=w(q,Rz)$, composing the overlaps gives $w(p,Rz)\le a+b-1$. For $a+b-1\ge7$ this follows immediately. Otherwise the shared substring of $Rq$ ends before its wrapped letter. Thus $D$ obeys the triangle inequality.
2. Choose a spanning tree. Delete marks on all other edges, retaining the original order within each piece. Shortcutting a deleted mark cannot increase charge. On the open path a deletion at an end just drops a nonnegative charge.
3. The retained lists still define a single route. Start with the rotation cycles and process the tree from a root class outwards. Each piece joins its parent orbit to distinct untouched child orbits. Opening the new dummy gives an order no longer than the original. Every deleted mark becomes a unit shift, contradicting the tie-break if any deletion was necessary.

In particular a piece cannot visit one class twice, and two pieces cannot share two classes. This reduction concerns a representative of minimum length. An arbitrary order of the same length need not have the same structure.

### Two ways to prove that too little space remains

Root the tree at the main path. A complete piece uses 30 classes, one parent and 29 children. Seven complete pieces therefore need **203 distinct outside classes**. Eight need **232**. Discard any prospective support meeting the main twice. If the union of those remaining cannot supply the required outside classes, the branch fails immediately.

There are $\binom{7}{5}4!=504$ complete supports and $7\cdot5!=840$ insertion circles. For a second test, give uncovered classes nonnegative integer weights summing to at most 6,144 on each insertion circle. Every remaining row or pure loop can supply at most 6,144 units. If the uncovered weight exceeds that capacity, the branch fails. A complete piece costs five rows but supplies only 29 child classes. Reserving the difference between $5\cdot6144$ and its 29 largest class weights strengthens the test. Taking the cheapest eligible losses is conservative.

## The mixed family

Let $r,m$ be the main row and mark counts. A join of shift $w\ge4$ spends $w-3$ units of **jump excess**. Write $x$ for the main excess, $y$ for the companion excess including its closing join, and $X=x+y$. This use of excess differs from the route-length statistic in the annealing experiments and from the graph's number of surplus edges.

A row of $k$ marks scores $3k-16$. A full row gains two points, a five-mark row loses one, and a four-mark row loses four. The uncharged main score $U$, charged score $G$ and auxiliary score $J$ are

$$
U=3m-16r,\qquad G=U-15x,\qquad J=8m-43r-33x,\qquad 8G=3J+r-21x.
$$

For a companion with $t$ rows and $h$ holes relative to six marks per row, write $g=2t-3h-15y$. The mixed family at 5,904 satisfies

$$
r+t+B=97-X,\qquad t+g=99-r-G.
$$

The total budget is $132-X$ rows and pure loops, including 35 rows in the seven complete pieces. A **profile** fixes the main parameters. An **option** additionally fixes $t,y,B,g,h$. In the CSV files, `required_t_plus_g` is the right side of the second identity.

### Why a dense ring can still fail

The identities give $G=2+X+B-g$. They allow isolated rings with $g>2$. The [companion replay](mixed_replays.md#dense-rings) tests whether each such ring can coexist with **seven complete pieces** in the incidence tree at length 5,904. It also tests the companion bound $J_c=5t-8h-33y\le-1$ for nonpositive scores.

The three words in [#3](https://github.com/richardms/superperm-search/issues/3) really close. The 27- and 33-row rings score 6 and 12. With either fixed, no open path meets the required integer price threshold. For the 16-row ring scoring 8, 94 readings pass the price, mark-count and support-count tests. Their largest eligible union supplies **175 of the 203** required groups. These counts come from a dedicated mixed-family replay. The earlier 74,052-reading test allowed more general closures and used different filters.

The replay generates 1,466 positive-score types and one further type with $J_c\ge0$. After removing one complete type, only two types survive, both $(t,h,y,g)=(10,6,0,2)$. Thus every candidate companion has $g\le2$, so $G\ge x$. This check addresses compatibility in the specified family. It makes no general bound of two on isolated rings.

### What was eliminated

Earlier work excluded nine or more non-pure closures at 5,904. For exactly eight, the last six-complete search accounted for all 8,896,401 Stage 4 readings, including the difficult subset of 131. That closed the six-complete family. The following table begins later. The 18 December mixed checks reduced 871 profiles to 601 by removing 178 on main score, 57 on the companion bound and 35 on exact segment tests. The stage numbers below refer to the mixed search.

| Checkpoint | Stage 6, $x=2$ | Stage 7, $x=1$ | Stage 8, $x=0$ | Total |
|---|---:|---:|---:|---:|
| Main score capped at 16, companion and segment checks applied | 141 | 192 | 268 | 601 |
| Stage 6 closed and other profile tests applied | 0 | 122 | 241 | 363 |
| Short companions and main-path tests | 0 | 61 | 166 | 227 |
| High $J$ and $G=11$ tests | 0 | 51 | 166 | 217 |
| Stage 7 scores 10 and 9 excluded | 0 | 41 | 166 | 207 |
| Score 8 excluded | 0 | 33 | 166 | 199 |
| Score 7 excluded | 0 | 25 | 166 | 191 |
| Score 6 excluded | 0 | 19 | 166 | 185 |
| Score 5 excluded | 0 | 13 | 166 | 179 |
| Six more profiles at scores 4 and 3 excluded | 0 | 7 | 166 | 173 |
| [Short companions](short_companions.md), including the second 13-row search, five searches of the 24 December queue and the search beside the one-row class set | 0 | 7 | 150 | 157 |
| [Remaining Stage 7 score-four profiles](mixed_current.md) | 0 | 4 | 150 | **154** |

The profile count fell by **447 of 601 (74.4%)**. At the 227-profile checkpoint there were 1,650 companion options. Since then **984 of 1,650 (59.6%)** have been eliminated. These counts measure parameter labels. Each can represent a very different number of paths. The original CSV files stop at 173 profiles and 755 options. [The combined checker](check_current.py) applies the last two rows to those same inputs.

For Stage 6 the original worker reported 14,554,494 readings. After recovery and screening, 513 still needed a companion test. Of these, 504 admitted no compatible closure. The other nine gave 86 closures. With both components fixed, at most one of the 203 children of the complete pieces can lie on the companion. At least 202 outside classes are therefore needed. The best union supplied only 66.

### Stage 7 · One four on the main

Only **four main profiles and five options** remain. Each needs an ordinary companion. The main has $G\le3$ and $J\le-10$. Since $3m=16r+15+G$, the row count determines its number of marks.

| Main rows $r$ | Marks $m$ | $G$ | $J$ | Allowed $(t,B)$ |
|---:|---:|---:|---:|---|
| 75 | 406 | 3 | −10 | (21, 0) |
| 84 | 454 | 3 | −13 | (10, 2), (12, 0) |
| 85 | 459 | 2 | −16 | (10, 1) |
| 86 | 464 | 1 | −19 | (10, 0) |

**At most two pure loops are possible.** If there is even one, the main has 84 or 85 rows and the companion has ten rows and six holes. Its score is $g=2$, giving $G=1+B$. A 12- or 21-row companion has $g=0$, so $G=3+B$ forces $B=0$.

The last three $G=4$ profiles had 74, 83 and 95 rows. Their two sides had to score 19 in total. The larger outward peak therefore had to be at least 10. Combining the [15–20 replay](mixed_replays.md#stage-7-peaks) with [all five lower peaks](mixed_current.md#why-the-peak-range-is-exhaustive) gives 1,435,500 endpoint visits. Of these, 195,952 had at least seven eligible complete supports. **None survived**. The separate six-length historical run is excluded from these totals.

For a split after row $a$, the [block ceilings](#score-bounds) require $H(a)+H(r-a)\ge G+15$. This puts at least three rows on each side when $G=3$ and at least two when $G=2,1$. At $G=3$, if the larger peak is exactly nine, **both outer rows are full and both side lengths are multiples of three**. See [the minimum-peak argument](mixed_current.md#the-smallest-possible-peaks) for the bounds at all three scores.

**The three $G=10$ cases failed in different ways.** At 89 rows each ending had at most one eligible complete support. At 80 rows the best union reached 192 of the required 203 classes. At 77 rows twelve readings passed that test, but none survived companion placement.

**The 61-row case illustrates the difference between stages.** At $G=8$ in Stage 7 the main has 333 marks. After its 61 rows and 35 rows for the complete pieces, only $131-61-35=35$ units remain. Of 17,548 arrangements that reached seven supports, 13,789 failed the direct capacity test. Each of the remaining 3,759 left at least $720-333-7\cdot30=177$ classes uncovered. Among them the search found 36 with no two on one insertion circle. Those 36 alone need at least 36 units. This excludes all 13 companion options for that profile.

In **Stage 8**, the 61-row $G=8$ main has $x=0$ and $J=1$. It still permits seven ordinary companions, with $t=30,\ldots,36$. Nine of the twelve Stage 8 profiles at $G=8$ remain open, with 40 ordinary options in total. The profiles with $r=85,88,94$ were already absent at the 227-profile checkpoint.


### Stage 8 · Ordinary main

The main has no shift above three between rows. Of its **150 profiles**, 121 allow only ordinary companions and 29 allow either kind. None requires a companion with a four any more. This gives **582 ordinary and 79 single-four options**. Together with the five Stage 7 options these give 666.

Under the [exchange rule](mixed_current.md#a-restriction-on-ordinary-mains), only **five of the 582** ordinary options have a surviving Stage 7 partner. Every other ordinary option forbids all three patterns that would introduce a four on the main without changing the piece words. In 498 options neither piece can contain such a pattern.

The largest main scores force long companions. At $G=16$ the only main lengths are 20, 23 and 26. At $G=15$ they are 24 and 27. Every one of these five profiles needs a companion of at least 65 rows.

**How the exceptional joins disappeared.** The earlier mixed bound $X\le3$ left several ways to spend the companion excess. The three-unit possibilities were eliminated. At two units a single five failed, then all 44 remaining two-four options failed. The last three shared a 32-row companion with $g=-2$. Its two ordinary intervals had to score 28 in total. The score permits six splits, $5+27$, $8+24$, $9+23$, $12+20$, $13+19$ and $16+16$. Only $12+20$ closed. The checker derives the maximum ordinary score for each shorter length and tries all 23 codes at each four-join. Its two readings are reversals. Neither orientation could coexist with the required main and seven complete pieces.

**One four on the companion.** Fix the occupied classes of each closed companion up to relabelling and reflection. Several readings can use the same set, so a single main-path test can cover them all. In an ordinary main of positive score, cut after the last minimum of the partial sums. The suffix has strictly positive nonempty prefix scores. Restoring the omitted part backwards can never add a positive cumulative score. This gives a way to enumerate the promising end first without losing a feasible path.

| Companion rows $t$ | Before the single-four checks | 21 December | 23 December | 24 December |
|---|---:|---:|---:|---:|
| 4–5 | 9 | 7 | 7 | 0 |
| 13–16 | 14 | 7 | 0 | 0 |
| 17–51 | 135 | 0 | 0 | 0 |
| 53–60 | 9 | 0 | 0 | 0 |
| 62–71 | 49 | 49 | 49 | 49 |
| 72–87 | 30 | 30 | 30 | 30 |
| **Total** | **246** | **93** | **86** | **79** |

The fixed-companion tests remove 138 options. A separate score bound removes 15, nine already counted. For lengths 53, 54, 56, 57, 59 and 60, none of 465,948 closed readings passes both coverage and weight checks. That removes another nine. The 21 December total was $138+15-9+9=153$. The [short-companion tests](short_companions.md) then removed all seven remaining options at 13–16 rows, bringing the total to 160 of 246. On 24 December two searches beside the classes of the four-row companion removed all seven options at 4–5 rows, whose mains have 89 to 92 rows. The total is now **167 of 246 (67.9%)**. Lengths 52 and 61 were already absent from the input.

A surviving single-four companion has $62\le t\le84$ or $t=87$. Its main has **at most 34 rows**. For the 30 options with $t\ge72$, enumeration gives 271 normalised readings across 15 main profiles. In 28 options every main join must be `321`. The other two, $(r,G)=(21,12)$ and $(24,12)$, allow at most one `312`, only between rows of lengths `64`, `44` or `46`. For $(r,G,t)=(24,15,72)$ all eleven gaps in the main insertion circles must be supplied by the companion.

## Three profiles with only one way forward

On 21 December three mixed profiles required a four on the companion. The [fixed-companion tests](short_companions.md) have since closed all three rows, the last on 24 December. **No remaining profile requires a four on the companion.** The calculations below explain the original restriction and are retained for replay. Normalise its first mark **immediately after that shift** to `1234567`. The row words below are forced. All ordinary joins are `321`.

| $r$ | $G$ | $t$ | $B$ | Companion word | Closing join |
|---:|---:|---:|---:|---|---|
| 82 | 11 | 13 | 1 | `6646664666466` | `4231` |
| 83 | 10 | 13 | 0 | `6646664666466` | `4231` |
| 92 | 10 | 4 | 0 | `6666` | `3421` |

Both companion lengths have uncharged score eight. Rotate a proposed cycle just after a minimum of $tU_i-8i$, where $U_i$ is the uncharged score after $i$ rows. Every new prefix satisfies $tU_i\ge8i$. The checker enumerates those readings, forbids repeated rotation classes, requires exactly one four and checks exact return to the starting mark. Rotating back to the exceptional join gives one word and join sequence for each length.

### Six holes in the 13-row companion

The companion uses 72 of the 78 places on its insertion circles. Of the 504 complete supports, 250 intersect the companion at most once. Number each class by its rotation beginning with `1` and each support by the circular order of its five fixed symbols.

| Holes | Eligible complete supports, respectively | What the main and pure loops must supply |
|---|---|---|
| `1263745`, `1526374` | None for either | Both |
| `1347526`, `1374562` | `13476`, `13762` | At least one |
| `1475263`, `1745623` | `14763`, `17623` | At least one |

The two supports in each of the last two rows share six classes. The incidence tree forbids selecting both. No eligible pure loop covers two holes. The **83-row main must cover at least four**, including both in the first row. The **82-row main must cover at least three**, since it can use one pure loop.

### If four holes fall in two consecutive rows

For the 83-row profile, enumerate every starting mark, every pair of lengths from one to six and all five ordinary joins. Reject repeated classes and a second hit on the companion. Just **six** two-row readings cover at least four holes, all with join `321`.

| Row lengths | Possible starting marks | First row index, inclusive | Exclude within range | Count of indices |
|---|---|---|---|---:|
| `22` | `1347526`, `1526374` | 21–62 | 22, 23, 60, 61 | 38 |
| `23` | `1347526`, `1526374` | 14–69 | 16, 19, 64, 67 | 52 |
| `32` | `1452637`, `1634752` | 14–69 | 16, 19, 64, 67 | 52 |

To see the positional restriction, let $H(k)$ be an upper bound on the score of an ordinary block of $k$ rows, with $H(0)=0$. If rows $i,i+1$ have lengths $a,b$, the flanking runs have $i-1$ and $82-i$ rows. To finish at score ten we need

$$
H(i-1)+3(a+b)-32+H(82-i)\ge10.
$$

The row indices start at one. A surviving position passes only this inequality. The main may instead distribute its required hits over more than two rows.

<a id="score-bounds"></a>
<details>
<summary>Score bounds used to calculate the indices</summary>

For an ordinary block, maximise $3m-16k$ over integer $k\le m\le6k$ subject to the following earlier ceilings on $8m-43k$.

| $k$ | 1–5 | 6–8 | 9–12 | 13–19 | 20–23 | 24–30 | 31 and above |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ceiling | $5k$ | 25 | 29 | 33 | 36 | 40 | 43 |

For unrestricted ordinary chains the bound 20 holds through 49 rows. The all-`321` chain `66664666466646646664666466466626664664666466646666` has 50 rows and 274 marks, hence score 22. Row 0 of [Table D](https://github.com/jhalfar/superpermutations/blob/507371d10375cd0906c3b0c0033f22a81136dd7b/proofs/n7_5901/table/capD.txt) gives an upper bound of 24 through 95 rows. For $h$ holes, compare $k$ to the entry at $h$ and use $U=2k-3h$. See [the table's assumptions, §1.2](https://github.com/jhalfar/superpermutations/blob/507371d10375cd0906c3b0c0033f22a81136dd7b/proofs/n7_5901/PROOF_5901.md#12-table-d).

For a feasible mixed order with **positive** total jump excess the project uses 20 even for long ordinary segments. Cutting after the last minimum of the running score would leave a strictly positive-prefix suffix scoring at least 21 if this failed. In the 18 December `Prefix16.cpp` catalogue, every one of the 377 such ordinary readings of length $k$ needed at least $132-k$ other units by the weight test. Only $132-X-k$ are available. A separate 18 December mixed-family test also covered $X=0$. Of 32,654 positive-prefix suffixes scoring at least 17, 1,384 passed the space test. The stronger weight test removed 573, including every survivor scoring above 20.

For **positive** total excess, further mixed-family checks lower the ceiling to 14 for 46–95 rows and 13 for 70–88. At lengths 70, 73, 76, 79, 82, 85 and 88 that last bound becomes 11 because $U\equiv-k\pmod3$. The bounds of 14 and 13 use at most 131 units of capacity and cannot be transferred directly to $X=0$.

For the 70–88 result, take the shortest pieces from each end attaining at least 14. Read from the interior outwards, both have positive prefixes. The candidates have scores 14 or 15. Endpoint filters leave 5,139 records. Containment reaches at most 49 rows and strict overlap at most 64. Of 1,116,052 disjoint placements, 807,319 pass coverage and 195,613 pass pricing. The two-sided extension visits 9,714,385 states with zero successful joins. A repeat of the more expensive partition with different pricing also gives zero.

</details>

## The all-complete searches

At 5,903 this section covers only the family with seven non-pure closures, all complete. Its results give no exclusion for any other family at 5,903 or for shorter lengths. The unit counted is a triple $(L,X,B)$ with all $u$ non-pure pieces complete. For $d=5904-L$ and $u=8-d$, the main requires $r=140-d-6u-X-B$ and $J=-260+43d+26u+10X+3B$.

| Length $L$ | $u$ | $X$ | Open $B$ | Permitted exceptional joins | Triples |
|---:|---:|---:|---|---|---:|
| 5,903 | 7 | 0 | 0–2 | None | 3 |
| 5,903 | 7 | 1 | 0–2 | One four | 3 |
| 5,904 | 8 | 0 | 0–8 | None | 9 |
| 5,904 | 8 | 1 | 0–5 | One four | 6 |
| 5,904 | 8 | 2 | 0–1 | One five or two fours | 2 |
| 5,904 | 8 | 2 | 2–3 | Two fours only | 2 |

The positive-excess queue has 37 of 41 groups complete and the zero-excess queue has 11 of 15. The 48 completed groups cover **205 of 230 scheduled triples**. The [seven additional cases](boundary_cases.csv) outside that queue were excluded separately. Together this accounts for **212 of 237 listed triples**. Six remain open at 5,903 and 19 at 5,904. At 5,904, all $X\ge3$ cases at this ceiling are excluded subject to the inputs below. No partial group is counted.

On 23 December, group 37 completed $X=1$, $B=6$–$9$ with 6,953,464,815,551 prefixes, 284,603,372 exact endings, no union passes and no leads. The maximum union was 222, below the 232 required for eight complete pieces. Its empty saved frontier and offline check were verified. [The completion record](results_2026-12-23/gpu37.json) identifies the checkpoint and receipt digests. Group 38 remains incomplete and is not counted.

For example, the final $X=3$, $B=0$–$2$ group at 5,904 reached 29,596,612 exact endings. The best union covered 186 classes, short of 232. The $X=2$, $B=4$–$6$ group reached 67,647,361 endings and a maximum of 216. A separate single-five search rules out that join at $B=2,3$.

### What was outside the queue

The queue limits describe which cases reached the workers. Isolated main paths exist beyond them. At 5,904 an earlier `Bound.cpp` calculation in the range $6X+B\ge36$ found 48 readings and rejected them by weight. That left $6X+B\le35$.

At 5,903 each ordinary run of $k$ rows satisfies $J\le k+20$ by the envelope above. Summing over at most $X+1$ runs gives $-33+11X+B=(J+33X-r)/4\le5(X+1)$, hence $6X+B\le38$.

At both lengths, combine the corresponding limit on $6X+B$ with $J\le43$ and, **only for $X>0$**, the project bound $G=X+B-8+7d\le20$. For example, at 5,904 with $X=1,B=28$, we have $6X+B=34$ and $J=42$, but $G=21$. The last bound explains why this queue stops at 27. The scheduled maxima in increasing order of $X$ from zero are $31,27,23,17,11,5$ at 5,904 and $26,20,19,16,12,8,2$ at 5,903.

The new `--frontier` replay checks **every** unscheduled pair at both lengths without using the earlier score or weight bounds. A main needs $m=488+29d-5B$ marks in $r=92+5d-X-B$ rows, hence $h=64+d-6X-B$ holes. Nonnegative holes give $X\le10$. Outside the schedules $h\le38$.

1. Find the least holes in an ordinary run of each length, stopping at 39 as a lower bound. Dropping the last row cannot increase holes. Each probe fixes its first mark by relabelling, tries all row lengths and ordinary joins, and uses only shorter suffix bounds. A witness ends a successful probe. Absence requires exhausting it.
2. Split into $z+1$ nonempty ordinary runs at the $z$ exceptional joins. Minimise the sum of their hole bounds over all splits, ignoring collisions between runs. Every unscheduled case fails this bound for every $z<X$, ruling out shifts of five or more there.
3. For $z=X$, enumerate the remaining cases with all 23 codes of shift four, rejecting repeated classes. Only seven cases have paths, all at 5,904. The largest union is 225, below 232. The separately recorded counts are unpruned by orientation. The original worker counters stay unchanged.

### What the workers counted

`exact_endings` counts readings that reach the exact row, excess and score target **after** the group's prefix tests and **before** coverage. Both orientations may survive. Different group boundaries can change the count. A zero maximum is also recorded when there are no endings.

* For a target $S=J$, put $K=\lfloor r/2\rfloor$ and $F=\lceil(S-43)/2\rceil$. At least one direction has all its first $K$ prefix scores at least $F$. Otherwise the two disjoint deficient ends plus a middle worth at most 43 fall short. Reversal reflects the last six symbols of each mark and preserves incidence.
* Among directions meeting this floor choose one with the largest minimum prefix score. Let $p_i$ include charges on entry and $M=\max(0,p_1,\ldots,p_{i-1})$. Require $p_i\ge\min(F,S-M)$ until some earlier $j\ge r-K$ has $p_j\ge S-F+1$. If this inequality fails, $p_i<F$ implies every later score is at most $p_i+43\le S-F$. Opposite prefixes cutting at $j$ have score at least $S-p_j$. The opposite direction then meets the floor and improves the minimum, a contradiction. The worker relaxes these limits over all targets in the group.
* The replay uses the project's segment envelope for $J$ and the earlier exclusion of shifts above five. At 5,903 a six would give at most $86-99=-13$ against a target of at least $-5$. At 5,904 the only equality case under the positive-excess segment bound $G\le20$ is $X=3,B=0$, with both sides scoring 20. Its exclusion uses the earlier disjoint-pair test. In retained mode the $G$ bound also tightens suffixes when $X>0$. These historical bounds remain inputs to the group replay.

For [#2](https://github.com/richardms/superperm-search/issues/2), at $(X,B)=(2,22)$ the first two of 18 listed readings need a 50-row suffix scoring 22 after the second four. The retained count is 16. At $(4,11)$ readings 1 and 5 of 24 reach $J=-15$ at row 15, below the group floor of $-14$. The retained count is 22. In both examples the reflected readings survive.

### How the last coverage test works

The [group table](group_results.csv) gives one row per completed group, reconciled with its completion log, empty pending queue and per-$B$ counts. At 5,903 no ending in the 24 groups passed union. At 5,904, 12 of 24 groups had no union passes. In the other 12 groups (54 triples), **6,254 retained endings** passed union. All failed the following supplier test.

Keep the union of **all** complete supports that meet the main at most once. If $B>0$, add **every** insertion circle meeting the main at most once. Every class outside the main must now be covered, since those are all its possible suppliers. This relaxation even allows mutually incompatible choices. A single uncovered class rules out that ending. These groups needed no pricing certificate.

## Verification

Run from the repository root with Python 3.10 or newer, using only the standard library.

```sh
python docs/n7_restrictions/check.py
python docs/n7_restrictions/check_current.py
```

The first checker uses the original 21 December mixed tables and the updated all-complete tables. It verifies the table arithmetic, tests the six splits of the 32-row companion, reproduces both forced companion words, constructs the 504 supports and 840 insertion circles, and independently enumerates the six local readings and their possible positions. The placement test takes the stated block ceilings as inputs. It also audits the [Stage 7 job ledger](peak_jobs.txt), checking the join partition, endpoint balances, sample and totals. This accounting check does not regenerate the search.

The second checker reconciles completed short-companion tests and the peak ledger, checks exchange partners and prints both sets of updated totals. Use `check_current.py --csv` to list the status of each original option and any separate issue 12 evidence. See [the replay guide](mixed_current.md#replay) for the worker sources and the scope of the checks.

### Replaying the mixed-family checks for #3 and #5

Run these from the repository root with a C++17 compiler. The first command after compilation runs **all of #3** and **five jobs of #5**. The second runs the full independent #5 search, which can take hours. No GPU, solver, cached catalogue or network access is needed.

~~~sh
c++ -O3 -std=c++17 docs/n7_restrictions/replay_rings.cpp -o rings
c++ -O3 -std=c++17 -pthread docs/n7_restrictions/peaks.cpp -o peaks
python docs/n7_restrictions/check.py --rings ./rings --peaks ./peaks --sample
./peaks
~~~

See [proofs, inputs and expected outputs](mixed_replays.md) for the focused 16-row check, historical replay and live thread control. Other mixed-family exclusions and the ceilings used for the two-row positions remain project inputs.

### All-complete replay and table guide

| File | How to read it |
|---|---|
| [mixed_profiles.csv](mixed_profiles.csv) | History through 21 December for all 601 profiles at the score-16 checkpoint. `first_absent_at_profile_count` identifies the first later table in the chronology that no longer contains that profile. |
| [mixed_options.csv](mixed_options.csv) | One row per option open on 21 December, including companion length, score, excess, holes and pure-loop count. The first six columns identify the profile. |
| [all_complete.csv](all_complete.csv) | All 230 scheduled triples. Blank search fields indicate an open case. Group maxima apply to the whole named group. Three individual cases were ruled out by score before enumerating endings. |
| [boundary_cases.csv](boundary_cases.csv) | All seven additional triples with main readings. The union maximum is per triple. |
| [group_results.csv](group_results.csv) | Retained prefixes and endings, union maxima and passes, leads after the supplier test and the worker's order-independent endpoint checksum. |
| [check.py](check.py) | Local replays, original mixed tables and updated all-complete counts. |
| [check_current.py](check_current.py) | Current mixed counts, remaining Stage 7 profiles and Stage 8 exchange restrictions. |
| [replay.cpp](replay.cpp) | Single-threaded C++17 verification of the schedule boundary or a selected group. |

To replay both boundaries and two complete groups, compile the optional verifier. It reads no checkpoints. Run from the repository root.

```sh
c++ -O2 -std=c++17 docs/n7_restrictions/replay.cpp -o replay
python docs/n7_restrictions/check.py --replay ./replay
```

The two groups at 5,904 have 74 retained endings versus 76 before the extra cuts for $X=1,B=25$–$27$, and 42 versus 50 for $X=2,B=21$–$23$. The first exercises the supplier test. The checker compares the retained counts, maxima, union passes, leads and checksums with the tables. Checksums help compare runs. They cannot establish completeness.

To inspect readings directly, run `./replay 5904 2 21 23 --list` and repeat with `--raw --list`. Raw mode removes the orientation and $G$ cuts but still assumes the $J$ envelope and shifts through five. Use the original group range for receipt comparisons. Large groups can require trillions of prefixes.

**Evidence boundary.** The separate CPU Stage 7 run saved only a sample of its leads. The peak results come from dedicated searches. CPU Stage 8, GPU group 38 and incomplete companion searches contribute no exclusions here. Traversals can overlap, so their raw counts cannot be added.

A next test is to search the 75- and 84-row mains at $G=3$. The target before charging the four drops to 18 and the larger peak can be as low as nine. The score-19 computation does not cover these cases. See [next stages](results_2026-12-23.md#proposed-next-stages). The other target named there, the forced four-row companion for the 92-row ordinary main, has since been [searched without a lead](short_companions.md).

## Follow-up notes

[Piece words, valid windows and the exchange rule](exchange.md) proves an exchange rule for the marks of a shortest order and applies it to the 21 December mixed catalogue. The [updated partner counts](mixed_current.md#a-restriction-on-ordinary-mains) use the same rule. Its checks are in [exchange_check.py](exchange_check.py). They take about a minute, or a few seconds with `--quick`.

[Which classes must the main path visit?](companion_coverage.md) gives bounds for the original 126 options with at most 16 companion rows. In the 16-row, 13-hole case without pure loops, the main must visit at least ten of 22 classes. [Run the coverage check](companion_coverage.md#replay) to see the classes for each reading.

[Main paths beside the short companions](short_companions.md) includes both 13-row searches, five searches of the [24 December queue](queue_projection.md) and a search beside the five classes of the one-row companion. The second 13-row search adds three direct exclusions and two more by nesting. The five queue searches add eleven direct exclusions and sixteen by nesting. Two of them run beside the 24 classes of the four-row companion alone. Together they settle its own options with main paths of 89 to 92 rows and the main paths of 88 to 91 rows beside the three larger companion types that contain those classes. The five classes of the one-row companion lie in every short companion. The search beside them lists the main paths of 85 to 87 rows. It adds three direct exclusions and seven by nesting, for the companions of two, six and twelve rows with as many holes. The sixteen profiles with no options left are $(92,10)$, $(91,11)$, $(90,12)$, $(89,13)$, $(88,14)$, $(87,12)$, $(86,13)$, $(85,14)$, $(84,6)$, $(83,7)$, $(83,10)$, $(82,11)$, $(82,14)$, $(81,9)$, $(81,12)$ and $(80,7)$. The ten-row companion with six holes comes closest. Six complete supports fit beside 35 main paths of 73 to 79 rows. Even the best seven supports close at least five cycles with the main and companion, whereas the incidence tree allows none. [Replay the checks](short_companions.md#replay) for the saved main paths.

[The published capacity tables](published_tables.md) compares the limits above with Halfar's tables and applies them to fixed long companions.

[Main paths beside the long companions](long_companions.md) covers ordinary companions of 17 to 38 rows. The two long-companion studies report 34 and 341 exclusions respectively. Taken together with the short runs, they leave 295 options in 94 profiles before the Stage 7 peaks. The four peak exclusions are disjoint. [Check the long-companion accounting](long_companions.md#replay) and [the combined counts](queue_projection.md). All six projected jobs in the queue are finished and counted here, and so are the ten options of the search beside the one-row class set, which the projection does not list.

[The space test on partial main paths](prefix_space.md) applies the union test at every prefix with `--cover`. With no pure loop, no sampled prefix got past row 64 of 92. Two-stage sampling estimates about $2\cdot10^{13}$ prefixes for $X=B=0$. This sampling leaves the case open.
