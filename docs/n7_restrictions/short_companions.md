# Main paths beside the short companions with a four

Seven open options of the [mixed family](README.md#the-mixed-family) have a companion of 13 to 16 rows with one join of shift four. **None of them has a main path that leaves room for seven complete pieces.** Two of the seven are the 13-row cases that the report names as [its most direct next test](README.md#three-profiles-with-only-one-way-forward), so the profiles $(r,G)=(83,10)$ and $(82,11)$ have no option left.

| Companion | Readings | Main rows : marks, pure loops | Prefixes | Complete main paths | Most eligible supports beside one of them | Leads |
|---|---:|---|---:|---:|---:|---:|
| 13 rows, 6 holes | 1 | 83 : 446, none | 74,654,976,396 | 1,343 | 3 | 0 |
| | | 82 : 441, one | same run | 571 | 3 | 0 |
| | | 81 : 436, two | 17,311,202,782 | 554 | 4 | 0 |
| | | 80 : 431, three | same run | 98 | 5 | 0 |
| 15 rows, 8 holes | 4 | 81 : 436, none | 34,670,472,887 | 1,149 | 4 | 0 |
| | | 80 : 431, one | same runs | 199 | 3 | 0 |
| 16 rows, 9 holes | 18 | 80 : 431, none | 38,662,725,639 | 475 | 2 | 0 |

A **prefix** is a main path cut after any row. A **complete main path** has the rows and marks of its target and passes the bounds below. A complete support is **eligible** if it meets the main at most once and the companion at most once. Seven are needed. A **lead** would be a complete main path with seven eligible supports in a forest and enough pure loops for the classes still missing.

The seven options are rows of [mixed_options.csv](mixed_options.csv) with `companion_excess` 1 and `companion_rows` 13, 15 or 16. This note leaves that file unchanged. The profiles $(81,12)$ and $(80,13)$ keep one and two options, all with ordinary companions.

## What the result rests on

The search is exhaustive within these inputs. The first four are the report's. A reader who doubts one of them should doubt the result to the same extent.

1. **The mixed family.** The order is a tree of one ordinary main path, one companion, seven complete pieces and $B$ pure loops, with $r+t+B=97-X$ and $X=1$ here. The main then has $m=518-5B-(6t-h)$ marks.
2. **The companions.** Up to relabelling, the closed companions with $(t,h,y)=(13,6,1)$, $(15,8,1)$ and $(16,9,1)$ are the 1, 4 and 18 readings listed by [companion_coverage.py](companion_coverage.py). The report already states that the 13-row word is forced.
3. **The block ceilings.** Every block of $k$ consecutive ordinary rows with $n$ marks has $8n-43k$ at most $5k$, 25, 29, 33, 36, 40, 43 for the [lengths in the report](README.md#score-bounds).
4. **The score bounds for positive total excess.** Every such block has $3n-16k\le20$, at most 14 for 46 to 95 rows and at most 13 for 70 to 88 rows. The report [derives these](README.md#score-bounds) from earlier mixed-family runs and uses them on runs of the 83-row main in the same way. They apply here because the total excess is one: the companion has the four. The report says that the bounds of 14 and 13 cannot be transferred to total excess zero, so nothing here transfers to ordinary companions.
5. **The tree.** A piece visits no class twice and two pieces share at most one class, as in [the report](README.md#why-a-tree-is-enough).

Point 4 saves about a factor of ten and may not be needed. With the published chain row of [Table D](README.md#score-bounds) in place of points 3 and 4, a sample puts the first run at about $7\cdot10^{11}$ prefixes, against $7.5\cdot10^{10}$ here. That repeat is [listed below](#still-open-among-the-short-companions).

## The search

[short_companions.c](short_companions.c) fixes the companion as a row word walked from `1234567` and enumerates main paths depth first:

- every one of the 5,040 start marks, rows of one to six marks, all five joins of shift three;
- no rotation class twice, and at most one class shared with the companion;
- the bounds of points 3 and 4 on every block of consecutive rows, and the same bounds on the rows still to come;
- several targets $(r,m)$ in one pass.

It does not look at complete supports at all. Each complete main path is printed and tested afterwards.

The same path can be printed in more than one spelling: `a[213]b` and `(a+1)[132](b-1)` visit the same classes in the same order and differ in one mark. The 4,389 complete main paths in the table are 3,694 different class sequences.

### The direction rule

Reading an order backwards reverses the cyclic order of every rotation class and the order of the rows of the main. If the reversed class set of the companion is a relabelling of the class set of a companion that is searched as well, every order has a mirror image inside the search. It is then enough to list the main paths whose first $\lfloor r/2\rfloor$ rows hold **at least as many marks** as their last $\lfloor r/2\rfloor$ rows. Ties are kept in both directions.

The 13-row companion is its own mirror image. Two of the 15-row readings are their own, the other two are each other's. The eighteen 16-row readings are mirror images of each other in pairs, where readings 10 and 11 share the two mirror images 13 and 14. [The script](short_companions.py) checks this on class sets, over all 5,040 relabellings.

### The end test

For a complete main path, take the complete supports that meet it at most once and the companion at most once. The test asks for seven of them in a forest with the main and the companion, and then for at most $B$ pure loops that cover every class still missing without closing a cycle. With $B=0$ the forest alone would already be a complete tree, because the pieces then have exactly $719+9$ marks between them.

No main path came close. The largest number of eligible supports beside any complete main path was 5.

For the 13-row companion the report's [six holes](README.md#six-holes-in-the-13-row-companion) give a second reason. The main must visit at least $4-B$ of them. No complete main path of 83, 82 or 81 rows visits more than 2, 2 and 1, and none of 80 rows visits any.

## Checks

- **Against the all-complete replay.** With no companion and the block ceilings alone, the enumerator lists the main paths of two all-complete cases from the start mark `1234567`: 362 readings at $B=27$ and 14 at $B=30$. They equal the output of `replay --raw --list` word for word.
- **A second search.** `short_companions.py --reference` repeats the start mark `1324567` of the first run with a search written separately in Python from the definitions. It visits exactly the same 5,367,240 prefixes as the compiled enumerator and finds the same complete main path. The tests compare that Python search with a plain enumeration of every three-row word.
- **The direction rule on one start mark.** From `1324567` beside the 13-row companion there are two complete main paths without the rule and one with it. From `1753426` there are 90 and 75. In both cases the kept ones are exactly those whose first half is at least as full.
- **Mirror images.** A main path whose halves tie is kept in both directions. Its mirror image starts from another mark and usually lies in another part or another run, so a different piece of the search finds it. 1,436 of the 3,694 class sequences tie, and the mirror image of every one is in the lists.
- **Relabelled companions.** Readings 10 and 11 of the 16-row list occupy the same classes up to relabelling, as do 13 and 14. Their runs must agree in every count, and they do: 1,612,245,140 prefixes and 7 complete main paths for each of the first two, 1,593,058,065 and 11 for each of the others.
- **An independent end test.** The script walks every saved main path again from the definitions in the report, checks its rows, marks, classes and bounds, and repeats the end test. It shares no code with the enumerator. Its count of eligible supports agrees with the enumerator's for every main path.
- **A positive control.** The tests plant a class set made of everything outside the companion and outside seven disjoint complete supports. The end test accepts it, rejects it with one class removed, and needs exactly one pure loop when a whole insertion circle is removed.
- **Size estimates.** Before each run its size was estimated by enumerating exactly to row 12 and expanding a sample of the prefixes from there. The true sizes were between 0.9 and 2.5 times the estimates.

## Still open among the short companions

[#14](https://github.com/richardms/superperm-search/issues/14) counts 126 options with a companion of at most 16 rows. Sizes are estimates by the same sampling. A core-hour is about $2\cdot10^{10}$ prefixes.

| Companions and main paths | Options | Size | Bounds |
|---|---:|---|---|
| The seven options above, repeated without point 4 | 7, done above with it | about 10 times the runs above | Published chain row |
| Ordinary companions of 10 to 16 rows, main paths of the highest scores | 37 | about 270 core-hours together | Published chain row |
| Ordinary companions of 6, 7, 12 and 15 rows | 15 | about 1,900 core-hours | Published chain row |
| 4 rows, `6666` closing with `3421` | 4 | about $8\cdot10^{12}$ prefixes, 400 core-hours | Points 3 and 4 |
| 5 rows with a four | 3 | about $3\cdot10^{12}$ prefixes, 150 core-hours | Points 3 and 4 |
| Ordinary companions of 1 and 2 rows, and the lower-scoring main paths of the other types | 53 | out of reach for plain enumeration | |
| 1, 10 and 12 rows with the four on the main | 7 | Stage 7: the enumerator has no join of shift four on the main | |

The four-row case includes the third profile with only one way forward, $(92,10)$. The two five-row readings occupy the same classes up to relabelling, so one run covers both. For an ordinary companion the total excess is zero, so point 4 does not apply. The published chain row is never looser than the ceilings of point 3: it equals them at 48 of the lengths 1 to 96 and is tighter at the other 48. The script checks this, and `short_companions.py --write-chain FILE` writes the row as a table file that the enumerator takes as its fifth argument.

## Independent sets of outside classes

[#22](https://github.com/richardms/superperm-search/issues/22) asks for sets $W$ of classes outside a companion such that every eligible complete support and every eligible pure loop contains at most one member. The seven complete pieces and $B$ pure loops then cover at most $7+B$ members, so the main must visit at least $|W|-7-B$.

[short_companions_sets.txt](short_companions_sets.txt) holds one such set for each of 63 companions. The script checks each one from the definitions. A set marked `optimal` was proved largest by CP-SAT. A set marked `best-found` is valid but may not be largest.

| Companion | Largest set |
|---|---|
| 10 rows, 6 holes: `6666366663` and `6666466662` | 23 and 23, both optimal. The issue has 17. |
| 13 rows with a four | 26, optimal |
| 1, 2, 4 and 5 rows, and 6 rows with 7 holes | 24, optimal |
| 10 rows, 10 holes | 26, 26 and 27, optimal |
| 12 rows, 8 holes | 25, optimal |
| 12 rows, 12 holes | 25 to 32 over 20 readings, 17 of them optimal |
| 6 rows with 6 holes, 7 rows, 11 rows | 18 to 25 found. Ten of the sixteen 7-row sets are optimal, the others are not proved. |

For the 13-row companion the main must visit at least $19-B$ of the 26 classes. Applied to the 2,566 complete main paths of the two 13-row runs, this single inequality rejects 2,557. The nine others fail the direct count of eligible supports.

Inside a depth-first search the inequality can act only late. A row lies on one insertion circle. If that circle is an eligible pure loop it holds at most one member of $W$, so the row adds at most one hit. The search can cut only when fewer rows remain than hits are missing, which is within about the last $|W|-7-B$ rows. So in this form the sets are a strong end test and a short certificate for a finished list. They do not make the search smaller, and the enumerator does not use them.

## Replay

Run from the repository root. The first command needs only Python 3.10 or newer and takes about ten seconds.

```sh
python docs/n7_restrictions/short_companions.py
python docs/n7_restrictions/short_companions.py --reference
cc -O2 -o short docs/n7_restrictions/short_companions.c
python docs/n7_restrictions/short_companions.py --search ./short --replay ./replay
```

The second command runs the slow Python search from one start mark and takes about two minutes. The last one runs the compiled enumerator on three small cases, the largest about a minute, and compares it with `replay` built from [replay.cpp](replay.cpp) and with the saved lists. A full run is one command per part, for example part 0 of 40 of the first run:

```sh
FIXMAIN_U=1 FIXMAIN_HALF=1 ./short '6646664666466[4231]' 83:446,82:441 40 0 - 0
```

`FIXMAIN_U=1` switches on point 4, `FIXMAIN_HALF=1` the direction rule, and the last `0` switches off the optional forest test inside the search. All runs together took about 8 core-hours. [short_companions.csv](short_companions.csv) has one row per run and target, and [short_companions_mains.txt](short_companions_mains.txt) every complete main path as run, target, start mark and row word.
