# The space test on partial main paths

**Follow-up note to [the report](README.md) · 23 December 2026 · written by Claude for [issue 56](https://github.com/richardms/superperm-search/issues/56)**

The all-complete searches test the space for the complete pieces at the end of each main path. The same test is valid on every partial main path. With few pure loops it fails long before the end.

## Lemma

Let a tree at the ceiling have $u$ complete pieces, and let $A$ be any set of classes of its main path. A complete support is *eligible for $A$* if it meets $A$ in at most one class. Let $U(A)$ count the classes outside $A$ that lie in a support eligible for $A$. Then $U(A)\ge29u$.

*Proof.* The graph of pieces and classes is a tree, so a piece shares at most one class with the main. Every chosen support is therefore eligible for the whole main, hence for $A$. Root the tree at the main. Each complete piece has one parent class and 29 child classes. The $29u$ child classes are different, and none is on the main. All are counted in $U(A)$. ∎

If $A\subseteq A'$, a support eligible for $A'$ is eligible for $A$, and a class outside $A'$ is outside $A$. So $U(A')\le U(A)$: **once a partial main path has $U<29u$, no completion exists.** The $J$ envelope and the orientation rule of the replay stay as they are. They pick one direction of a main path, and the lemma holds for each prefix in that direction.

The mixed family has the same lemma with seven complete pieces, 203 classes, or 202 if one child may lie on the companion.

## In the replay

`replay L X first_B last_B --cover` applies the test after every mark. It keeps the number of path classes in each support and the number of eligible supports through each class, so a mark touches 21 supports. `--part I N` keeps every $N$th start of the twelfth row, that is, eleven finished rows and the join into row twelve, so a long case can run in pieces. All lengths of row twelve stay in one part. Prefixes of at most eleven rows are counted in every part.

```sh
c++ -O2 -std=c++17 docs/n7_restrictions/replay.cpp -o replay
./replay 5904 0 24 31 --cover
```

Without `--cover` the output is unchanged. With it, the endings that pass the union test are the same and the others are never reached:

| Group | Prefixes | With `--cover` | Union passes, both | Leads |
|---|---:|---:|---:|---:|
| 5,904, $X=0$, $B=24$–$31$ | 37,824,839 | 35,213,409 | 1,044 | 0 |
| 5,904, $X=0$, $B=28$–$31$ | 2,070,556 | 2,055,319 | 96 | 0 |
| 5,904, $X=1$, $B=25$–$27$ | 1,969,404 | 1,953,954 | 7 | 0 |

## What it is worth

**With many pure loops, nothing.** The main is short and the space runs out only in the last rows. The counters cost time: this first version handles a prefix about forty times slower than the plain replay, so for the finished groups it is a loss.

**With no pure loop, the full cost is still uncertain.** At $X=0$, $B=0$ the main has 92 rows and the eight pieces need all 232 classes outside it. Counting failures without cutting, in a random part of the tree: 0.3% of the prefixes at row 48 fail, 54% at row 57, 92% at row 60, all from row 63. No sampled path with the test reached row 65. This gives no bound on unsampled paths.

Four parts were sampled at one start in 20,000 of row 12. Three finished with the test enabled.

| Part | Prefixes | Cuts | Endings | Seconds |
|---|---:|---:|---:|---:|
| 7 of 20,000 | 29,658,633 | 4,476,962 | 0 | 89 |
| 5,008 | not finished in 560 s | | | |
| 10,009 | 54,820,967 | 10,404,868 | 0 | 121 |
| 15,010 | 30,212,792 | 4,963,340 | 0 | 91 |

Each part counts the same 4,192,682 retained prefixes before row 12. To combine all 20,000 parts, count those once and sum only the later prefixes. Scaling the mean of the three finished parts this way gives about $6.8\cdot10^{11}$ prefixes, but omits the unfinished part and misses a heavy tail. In particular, about one start in 700 of row 12 is far heavier than the rest (number 4,885,008 of 5,224,551 holds about $9\cdot10^{9}$ prefixes, a typical one $10^{5}$).

Sampling in two stages, one start in 2,000 of row 12 and then one in 1,000 of row 24, 14 samples each run to the end, gives **about $2.2\cdot10^{13}$ prefixes for the whole case** (bootstrap range $1.1$ to $3.4\cdot10^{13}$; the quantity is skewed, so the truth may lie above). There are 5,224,551 starts of row 12 and about $1.8\cdot10^{9}$ starts of row 24.

For comparison, the last two steps between three-loop groups each grow by a factor of about nine ($3.8\cdot10^{7}$, $3.5\cdot10^{9}$, $3.6\cdot10^{10}$, $3.2\cdot10^{11}$, $2.8\cdot10^{12}$ from $B=24$–$31$ down to $B=9$–$11$). Continued to $B=0$–$2$ that gives roughly $2\cdot10^{15}$ without the test, an extrapolation and not a count. That extrapolation covers three values of $B$, whereas the two-stage estimate covers only $B=0$. Their ratio does not measure the saving for a single case. The 14-sample estimate is about three times the prefix count of the group $X=1$, $B=6$–$9$.

[The timing correction in #56](https://github.com/richardms/superperm-search/issues/56#issuecomment-8010841133) distinguishes three programs. The 0.32 million prefixes per second came from a scratch program that also tracked pure loops. At that rate the 14-sample estimate would take about 19,000 core-hours. At the reported rate of about 1 million per second for `replay --cover` in #61, the same estimate gives about 6,100 core-hours.

The later 60 samples for $X=B=0$ suggest about $2.0\cdot10^{13}$ prefixes. Across all 19 open cases the rounded estimates sum to about $2.26\cdot10^{14}$ prefixes, or roughly 42,000 core-hours at the separate flat-table prototype’s reported 1.5 million per second. A few heavy samples dominate these estimates.

No sample reached an ending. The full case remains open.

## Tried, no gain

* Marking every class that no eligible support reaches as a forced main mark and repeating: in 7 million calls at $B=0$ it never failed before the plain test.
* Asking for eight eligible supports that pairwise share at most one class: under 1% more cuts.
* Parity. A rotation is an even permutation and a row step is odd, so a class has a sign, marks alternate along a row, and a pure loop or complete piece is balanced. The main's surplus of even classes equals that of the attachment classes, at most $8+B$. A main with only `321` joins has surplus 0 or $\pm1$, so nothing is excluded.

## Open

* The full run of $X=0$, $B=0$, and from it the cost of the other open cases.
* A cheaper way to keep the counters, or testing only from about row 40.
* The same test in the mixed main searches.
