# The mixed family after the December replays

24 December 2026 · [Overview](README.md) · [Check the arithmetic](check_current.py) · [Original 755 options](mixed_options.csv)

In a shortest 5,904 order with the most unit shifts, suppose seven closed pieces are complete and the eighth is a non-pure companion. Under the search assumptions, a main with a four now has **75, 84, 85 or 86 rows**. With an ordinary main and a four on the companion, the main has **at most 34 rows**. The two statements concern different locations of the exceptional join.

## Count options before profiles

A profile fixes the main. It closes only when every companion option for it closes. We retain the original CSV files so that earlier results can be replayed on the same inputs. The counts below use the whole option key $(r,x,G,t,h,y,B)$, with $h$ the companion holes, $x,y$ the main and companion excesses and $B$ the pure loops. The identities in the [overview](README.md) fix the other columns.

| Evidence applied cumulatively | Stage 7 options | Stage 8 options | Total options | Profiles |
|---|---:|---:|---:|---:|
| 21 December catalogue | 9 | 746 | 755 | 173 |
| [Short companions](short_companions.md), 37 direct and six by nesting | 9 | 703 | 712 | 169 |
| Larger outward peaks, all three $G=4$ mains | 5 | 703 | **708** | **166** |
| Also assuming the 17:15 UTC [issue 12 reports](https://github.com/richardms/superperm-search/issues/12#issuecomment-8001716266) | 5 | 351 | **356** | **122** |

The table above uses the short results in [#25](https://github.com/richardms/superperm-search/pull/25). With the second 13-row run in [#57](https://github.com/richardms/superperm-search/pull/57), the checker and CSV also count three direct options and two by nesting. This empties $(84,6)$ and $(83,7)$, leaving **703 options in 164 profiles** after the peaks, or **351 in 120** conditional on the same 17:15 issue 12 reports. The first four searches of the [24 December queue](queue_projection.md) add eight direct options and eleven by nesting. They empty $(89,13)$, $(88,14)$, $(81,9)$ and $(80,7)$, leaving **684 options in 160 profiles** after the peaks, or **332 in 111** conditional on those reports. The fifth search of the queue lists the mains of 90 to 92 rows beside the classes of the four-row companion. It adds three direct options and five by nesting and empties $(92,10)$, $(91,11)$ and $(90,12)$, leaving **676 options in 157 profiles** after the peaks, or **324 in 108** conditional on those reports. A seventh search lists the mains of 85 to 87 rows beside the five classes of the one-row companion. It adds three direct options and seven by nesting and empties $(87,12)$, $(86,13)$ and $(85,14)$, leaving **666 options in 154 profiles** after the peaks, or **314 in 105** conditional on those reports. The [full long-companion table](long_companions.md) supersedes the 17:15 reports. Counting its 375 distinct ordinary-main options once gives **291 options in 91 profiles** after the peaks. This is conditional on those reported searches. See [the separate arithmetic](queue_projection.md).

The first short searches in #25 require an ordinary main. They remove four Stage 8 profiles $(r,G)=(83,10),(82,11),(82,14),(81,12)$. The peak runs require a four on the main. They remove three different profiles, $(74,4),(83,4),(95,4)$. For instance, the two 83-row results concern different scores, and neither decides the 84-row case with a four on the main.

The last line is conditional on 58 ordinary companion types reported separately in [issue 12](https://github.com/richardms/superperm-search/issues/12). The checker matches those types to 352 remaining ordinary-main options, applying only the completed part of each report. It does not rerun the reported searches. The [independent arithmetic check](https://github.com/richardms/superperm-search/issues/12#issuecomment-8002025828) gave 360 options in 125 profiles before the peak result. The four peak options are disjoint. Partial searches receive no credit.

## Why the peak range is exhaustive

A main with one four and $G=4$ has score 19 before the four is charged. Read its two sides outwards. Their final scores add to 19, so the larger prefix maximum $a$ satisfies $a\ge10$. A positive-score ordinary block has a suffix starting after its last minimum with strictly positive prefixes. The ordinary catalogue checks crossings above 20 against insertion-circle weights and reports none. The earlier [three-length replay](mixed_replays.md#stage-7-peaks) addresses $a=15$ through 20.

Take the shortest initial segment on the larger side attaining $a$. Read it back towards the four. Each nonempty prefix is positive, so it is among the starts. Try every one of the 23 four-joins. While growing the opposite side, the combined score can never exceed $2a$. Restoring a tail on the original side can never add a positive cumulative score, so every possible switch to restoration has combined score at least 19. The worker tries all such switches, including the first crossing, and checks every target length at score 19. Ties can give repeated visits.

The [continuation argument and price test](mixed_replays.md#coverage-of-the-search) apply unchanged. In particular a deficit of $d\ge3$ can first be met exactly or exceeded by one. The reversed prefixes must then score at least one or two respectively. The catalogue pricing threshold stays at 12 even for lower peaks. For peaks 10 through 12 the worker calculates the start's price vector on demand. A 95-row start cannot be followed by even one row on the other side. This reasoning uses the 131-unit budget and the seven complete closures. It gives no bound for the score-18 target.

| Larger peak | Starts | Jobs | Start and join pairs | Endpoints | Eligible for seven supports | Survived |
|---|---:|---:|---:|---:|---:|---:|
| 15–20 | 3,954 | 19,068 | 90,942 | 96,587 | 13,975 | 0 |
| 14 | 5,081 | 5,609 | 116,863 | 231,007 | 33,036 | 0 |
| 13 | 11,069 | 11,861 | 254,587 | 68,923 | 10,371 | 0 |
| 12 | 19,864 | 22,284 | 456,872 | 475,674 | 65,782 | 0 |
| 11 | 651,982 | 656,052 | 14,995,586 | 163,395 | 22,900 | 0 |
| 10 | 903,466 | 909,956 | 20,779,718 | 399,914 | 49,888 | 0 |
| **Total** | **1,595,416** | **1,624,830** | **36,694,568** | **1,435,500** | **195,952** | **0** |

| Main rows | $(t,B)$ excluded | Endpoints | Eligible | Survived |
|---:|---|---:|---:|---:|
| 74 | (21, 1) | 1,299,209 | 195,468 | 0 |
| 83 | (10, 3), (12, 1) | 135,904 | 484 | 0 |
| 95 | (1, 0) | 387 | 0 | 0 |

The totals count visits in the three-length runs. The older six-length ledger and the separate CPU Stage 7 partial leads are excluded from these sums. A surviving mask would still require a compatibility test. Zero survivors rules out these four options subject to the model and search reductions.

## The smallest possible peaks

The five surviving Stage 7 options have uncharged targets $S=G+15$ of 18, 17 and 16. Let $a$ be the larger outward peak, including each side's final score. Then $a\ge\lceil S/2\rceil$. **If equality holds**, the two final scores are forced to be $a$ and $S-a$, in either order. A side of $k$ rows with $h$ holes has score $s=2k-3h$, so $k\ge\lceil s/2\rceil$ and $k\equiv-s\pmod3$. Every terminal block on that side scores at least $s-a$, since the prefix before it scores at most $a$. In particular an outer row of $m$ marks must satisfy $3m-16\ge s-a$.

| Main rows | Minimum possible larger peak | Final scores | Rows on the first listed side | Minimum marks in the two outer rows |
|---:|---:|---|---|---|
| 75 | 9 | 9 and 9 | 6, 9, …, 69 | 6 and 6 |
| 84 | 9 | 9 and 9 | 6, 9, …, 78 | 6 and 6 |
| 85 | 9 | 9 and 8 | 6, 9, …, 81 | 6 and 5 |
| 86 | 8 | 8 and 8 | 4, 7, …, 82 | 6 and 6 |

For example, at 75 or 84 rows a split with either side length indivisible by three, or either outer row short, forces the larger peak to be **at least ten**. These are necessary arithmetic tests. No split in this table is claimed to be realisable. The score-19 workers cannot be used unchanged at these smaller targets.

## A restriction on ordinary mains

Use the [same-piece exchange rule](exchange.md#84-one-set-of-words-two-labels) under its stated hypothesis that the restrictions apply to every minimal reading. Moving one mark to a spare window of its class preserves the words. A pattern adding a four on the main changes $(r,G)$ to $(r-1,G+1)$ with $t,h,B$ unchanged. The new option must survive Stage 7. Inverting that map on the five remaining options gives the **only possible exceptions** in Stage 8.

| Ordinary main $(r,G)$ | Companion $(t,h)$ | $B$ | Required Stage 7 partner $(r,G)$ |
|---|---|---:|---|
| (76, 2) | (21, 14) | 0 | (75, 3) |
| (85, 2) | (10, 6) | 2 | (84, 3) |
| (85, 2) | (12, 8) | 0 | (84, 3) |
| (86, 1) | (10, 6) | 1 | (85, 2) |
| (87, 0) | (10, 6) | 0 | (86, 1) |

Thus every ordinary main of score **at least three** avoids all three patterns below. So does any ordinary main outside these five option keys.

- A one-mark row followed by `132`.
- A one-mark row preceded by `213`.
- A `231` whose skipped class is marked elsewhere on the main at the first or last mark of a row of at least two marks.

For a companion with a four already, a further four on the main would violate the total excess limit. With #57, the five finished searches of the queue and the search beside the one-row class set, among the 582 options with both pieces ordinary, 577 have no main partner. The companion exchange $(t,h,y)\mapsto(t-1,h-6,1)$ leaves 503 without a companion partner. The two sets of **possible** exchanges are disjoint. In 498 options neither piece can contain a pattern adding a four. A partner label alone does not establish a valid exchange or a solution.

All 79 remaining four-on-companion options have an ordinary partner. A companion with a four now has $t\ge62$, and $r+t+B=96$ gives $r\le34$.

## Optional tie-break

If among the shortest orders with the most unit shifts we also minimise the number of non-pure closed pieces, [the one-row argument](exchange.md#85-one-row-companions) requires at least two pure loops for a one-row companion. The 95-row Stage 7 option in that argument is now excluded by the peak search. Only $(r,G,B)=(96,3,0)$ and $(95,4,1)$ in Stage 8 move out of the table. The 95-row profile keeps a two-row companion. Before #57 this left **706 options in 165 profiles**, or **354 in 121** conditional on the 17:15 reports in issue 12. Including #57, the corresponding counts are **701 in 163** and **349 in 119**. With the four searches of the queue that finished first they are **682 in 159** and **330 in 110**. With the fifth they are **674 in 156** and **322 in 107**, and with the search beside the one-row class set **664 in 153** and **312 in 104**. The two moves may lead to orders with seven non-pure closures, so we keep both options in the headline totals.

## Replay

Run with Python 3.10 or later and assertions enabled from the repository root.

```sh
python docs/n7_restrictions/check.py
python docs/n7_restrictions/fixed_peaks/audit.py
python docs/n7_restrictions/check_current.py
python docs/n7_restrictions/check_current.py --csv > mixed_status.csv
```

The CSV preserves the original keys. `repository_status` names the exclusion or says `open`. A separate `issue12_comment` gives the supporting comment number for the conditional view. For the more expensive recheck of every saved short-companion main, use the [short-companion instructions](short_companions.md#replay).

[The ledger](fixed_peaks/runs.json) contains the three-length summary from the 22 December full replay and the stdout lines from each of 20 exact-peak tasks. For each peak 10–14 the first $23s$ jobs handle a single join, where $s$ counts starts of at most 24 rows. Each longer start gets one job of 23 joins. Part $i$ handles indices congruent to $i$ modulo four. The worker verifies the disjoint partition before starting threads. The audit checks source digests, shard identities, counts and row totals. The high-peak digest identifies the archived source matching the repository. Its older log did not embed a source hash. A receipt check cannot verify that a traversal was exhaustive.

Only for a fresh computational replay, export to a **new** directory. The export reconstructs the original sources from the peak-13 worker and four small patches, using LF line endings. The higher-peak worker and the common header come from the parent directory.

```sh
python docs/n7_restrictions/fixed_peaks/audit.py --export peak-work
cd peak-work
c++ -O3 -std=c++17 -pthread peaks.cpp -o peaks
./peaks
for k in 14 13 12 11 10
do
    c++ -O3 -std=c++17 -pthread "peak$k.cpp" -o "peak$k"
    "./peak$k" --self-test
    for i in 0 1 2 3
    do
        "./peak$k" --threads 8 --shard "$i" 4
    done
done
```

These commands describe a dedicated replay machine. Use the local scheduler for long or multithreaded jobs on a shared PC. The full traversal is separate from the offline checks above.
