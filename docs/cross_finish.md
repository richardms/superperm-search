# Crossing finishes, the row and column flip, and complete lists of finishes (issue 73)

24 December 2026. Tools: `experiments/cross_finish/`. Data: `data/cross_finish/`. Tests: `tests/test_cross_finish.py`.

Words used here: a **1-cycle** is a cyclic order of the seven symbols (720 of them). A **loop** is a symbol
hopping once round the cyclic order of the other six (840 of them); it holds six 1-cycles. A **main path** is
the part written as rows and joins. A **finish** is a set of loops that brings in every 1-cycle off the main
path exactly once: each loop **hangs** from one 1-cycle that is already there and **brings in** its other five,
and all loops together hang on the main path as a tree.

## Summary

This note looks for other finishes of a fixed main path. Only the complete lists in section 3
establish that no other whole-loop tree finishes exist on the tested paths.

1. **Crossing.** Lay two finishes of one main path over each other. Where they differ they differ in parts: a
   set of loops of the first and a set of loops of the second that bring in the same 1-cycles. Swapping one
   part gives another finish if the loops still hang together as a tree. No search is needed.
2. **The flip.** The smallest part has a closed form: four loops of one symbol against four loops of another,
   the columns against the rows of a 4 by 4 block of 1-cycles. It needs no second finish.
3. **Complete lists.** The exact search can be run to its end instead of stopping at the first finish. On
   main paths of the record's kind that takes a fifth of a second.

| result | |
|---|---|
| The known main paths of 5,905: 91 as written, 28 really different | each has **exactly four finishes**, and they give **exactly the 98 published strings**. All whole-loop tree finishes on those paths are accounted for. This is a proof (the search ran to its end on every path). |
| The 70 record-type main paths of 5,906 (issue 50) | 35 have one finish, 35 have three: 140 finishes, **70 new strings of 5,906** |
| The ten short main paths of 5,906 (Egan's seven, three of issue 70) | 91 strings stored before, **168 new strings**. 159 of them are on Egan's main paths and none of those is its own mirror image, while all 83 that he published are. |
| The 27 short main paths of 5,907 (issue 70) | 59 strings stored before, **75 new strings** |
| The two big stored families (1,410 strings of 5,907, 1,377 of 5,908, one main path each) | from 40 of the stored strings the crossing makes 3,000 finishes in about a second and was stopped there |

In all **313 new checked strings** (238 of 5,906 and 75 of 5,907), none stored in the repository before.
They were not compared with public collections at the time. On 26 December 95 of the 238 strings of 5,906 turned out to be in the superpermutators collection already ([`data/corpus`](../data/corpus/README.md) marks them). All of them sit on main paths that were already known: these
tools keep the main path, so they give no new main path and nothing shorter than what the main path allows.

## 1. Parts and swaps

A finish divides the 1-cycles off the main path into fives, one five per loop. `MainPath.tree` finds for each
loop the 1-cycle it hangs from, starting from the main path.

Take two finishes of the same main path and drop every loop that both have with the same hanging point. For
each 1-cycle, the loop that brings it in the first finish and the loop that brings it in the second are tied
together. The tied groups are the **parts** (`MainPath.parts`): each is a pair (loops of the first, loops of
the second) that bring in exactly the same 1-cycles. A loop can be in both halves of a part if it hangs from
a different 1-cycle in the two finishes.

Swapping one part keeps every 1-cycle brought in exactly once. It can still fail, because the new loops may
hang on each other in a ring and not on the main path. So each swap is followed by the tree test, and the
string is built and checked. On Egan's 18-row main path 220 of 23,564 swaps that could be applied failed the
tree test.

A swap learned from one pair of finishes can be applied to any finish that holds its first half. `close`
applies every learned swap to every finish, learns swaps between new finishes and the given ones,
and stops on saturation, the round limit or the finish cap. It need not learn swaps between two new finishes.

Why a swap can fail only in this one way: every loop is six 2-letter steps that close on themselves. Putting
a loop in or taking one out leaves every permutation with exactly one next permutation. So any set of loops
gives a set of closed or open paths through all permutations, and the only question is whether it is a single
path. That is the tree condition.

## 2. The row and column flip

Of the 9,409 swaps learned on Egan's 18-row main path almost all are nearly the whole finish (89 to 124 of
the 124 loops). The small ones are what makes new finishes, and the smallest all have the same form. All 19
four-loop swaps learned there are of this form:

Take five symbols in a cyclic order (five gaps), two more symbols a and b, and one gap g0. Put a and b into
the gaps: 30 1-cycles. Use a 5 by 5 grid (gap of a, gap of b).
Each off-diagonal cell holds one 1-cycle. Each diagonal cell holds two, one per order of a and b.

- Four loops "a hops while b sits in gap j" (j not g0). Each hangs at (g0, j) and brings in
  the rest of column j, including both 1-cycles at (j, j).
- Four loops "b hops while a sits in gap i" (i not g0). Each hangs at (i, g0) and brings in
  the rest of row i, including both 1-cycles at (i, i).

The 4 by 4 block away from g0 contains 12 + 2 × 4 = 20 1-cycles for either swap direction. A finish
can exchange one set of four for the other if the tree test passes. There are 5,040 such flips (2,520 pairs);
`flips.all_flips` lists them and `flips.flips_of` finds those that apply to a finish.

The flip needs no second finish. From the 52 finishes Egan published on his 18-row main path, flips alone
reach 202 finishes. Of those 202, 15 allow no flip, 128 allow six.

I have not seen this flip written down, but I have not searched the literature for it beyond our own notes.

## 3. Every finish of a main path

`every.every(route)` is the exact search of `superperm.forest.settle` (branch on the 1-cycle with the fewest
loops left, refuse a loop that closes a ring) that does not stop at the first finish. "complete" means it ran
to its end, so the list is proved complete.

**The known main paths of 5,905.** The search ends after 127,000 to 175,000 steps on each of the 91 paths.

- Every path has exactly four finishes.
- The 91 paths are 28 really different main paths. The others are the same path spelled another way (a
  1-cycle at a row boundary can be counted to either row, with join 132 or 213) or read backwards. Paths
  that are the same have the same four finishes: up to ten spellings for one path.
- Of the 28, seven are their own mirror image and give two strings each; the other 21 give four. That makes
  98 strings, each on exactly one of the 28 paths, and these are the 98 published ones
  (`strings_5905_reached.txt` holds a fingerprint of each).
- On every path the four finishes share all but 26 of their 62 to 74 loops, and any two of them differ in a
  single part, of 11, 11, 16, 24, 24 and 32 loops. No flip applies.

For a 5,905 made with whole loops attached as a tree, a new string needs a new main path.
The [published catalogue](https://github.com/jhalfar/superpermutations/blob/507371d10375cd0906c3b0c0033f22a81136dd7b/ties/classes.tsv)
has 98 classes at this length. To compare, rename in order of appearance and check the full SHA-256
of both reading directions against the catalogue. All 98 classes match. This check is separate from
matching the shorter fingerprints saved by the collector.

**The record-type main paths of 5,906** (issue 50): 35 have one finish and 35 have three. The 70 strings found
in issue 50 were one per path; the other 70 finishes are new strings.

**Short main paths.** There the same search does not end. With 80 of the 124 loops of one of Egan's finishes
freed it still ends (up to 8.5 million steps in 14 runs); with 90 freed, 6 of 8 runs reached a cap of 20
million steps, and with 100 freed all 8 did.

## 4. Regions

`regions.py` frees about K loops of a finish around a loop that is not in it and lists every way to complete
the rest (`every` with the other loops kept; kept loops may hang differently in the answers).

Finishes are stiff. On Egan's 18-row main path, from one published finish (every list was complete):

| loops freed (of 124) | regions tried | steps per region, median (largest) | other finishes found, all regions together |
|---|---|---|---|
| 10 | 60 | 10 (15) | 2 |
| 20 | 60 | 20 (36) | 3 |
| 40 | 60 | 42 (114) | the same 3 |
| 60 | 60 | 163 (6,979) | the same 3 |
| 80 | 6 | 117,528 (2.4 million) | the same 3 |

The six sampled regions with about 80 loops freed yielded three other completions in total
(one published). Other regions may give more. Without regions, the run below gives 241 of the 243
new strings on short main paths.

## 5. The run over all stored main paths

`collect.py` runs flips, then regions (K = 40, 150 to 600 regions per main path), then crossing with flips
for up to three rounds, on every short main path with a stored finish. Table: `short_main_paths.md`.
Main paths with new strings of 5,906:

| rows | main path | stored | finishes after the run | new strings | own mirror image |
|---|---|---|---|---|---|
| 18 | `666466646646664666` | 53 | 338 | 142 | 0 |
| 24 | `666646646636636646646666` | 9 | 32 | 11 | 0 |
| 24 | `66664664663[312]66[312]36646646666` (new in issue 70) | 1 | 16 | 9 | 3 |
| 22 | `6664664666446664664666` | 9 | 15 | 3 | 0 |
| 18 | `666646664466646666` | 10 | 15 | 2 | 0 |
| 20 | `56664666466466646665` | 2 | 4 | 1 | 0 |

A finish and its mirror image count as one string, so 338 finishes are about half as many strings.
Nothing new was found on four main paths of 5,906 (`666366466646646664663666`,
`66466466466644666466466466` and the two 28-row paths of issue 70) and on ten of the 27 main paths of 5,907.

What the 243 new strings on short main paths are like:

| | |
|---|---|
| found by | flips from a stored finish 160, crossing 65, regions 18 (16 of these 18 are also reached without regions) |
| own mirror image | 20 (3 of 5,906, 17 of 5,907) |
| loops in which they differ from the nearest stored finish of their main path | 4 loops: 87 strings; 8: 61; 12 or 13: 33; 16 to 24: 49; other: 13 |
| symbols that never hop (issue 72), 5,906 | one symbol: 213 of all 238 new strings of 5,906; none: 24; two: 1 |
| symbols that never hop, 5,907 | two symbols: 65 of 75; one: 9; none: 1 |

## 6. What this is good for and what it does not show

- The known main paths of 5,905 hold no further whole-loop tree finish beyond the lists.
- It gives many more finishes per main path, and the first finishes on Egan's main paths without mirror
  symmetry. That is material for anything trained on finishes, and for the question what finishes have in
  common.
- The flip is a move that can be made on any finish, or on a cover that is not yet a tree. I have not tried
  it inside a search for a first finish.
- The complete-list search gives exact counts of finishes as labels (four for every known main path of
  5,905; the route training set holds one to four of them).
- It does not give a new main path and so nothing below the length the main path allows. Nothing here bears
  on 5,904 directly.
- "New" means not stored under `data/` in this repository (4,491 strings and the 102 published files of
  5,905). Public collections were not checked.
- On short main paths the lists are not complete: flips, crossing and regions reach what they reach.

## Files

| file | content |
|---|---|
| `experiments/cross_finish/cross.py`, `flips.py`, `every.py`, `regions.py`, `collect.py` | the tools; usage in their first lines and in the README there |
| `data/cross_finish/strings_new.jsonl.gz` | the 313 new strings with main path, loops, how found, own mirror image, never-hopping symbols |
| `data/cross_finish/every_finish_5905.jsonl`, `strings_5905_reached.txt` | the four finishes of each known main path of 5,905 and the fingerprints of the 98 strings |
| `data/cross_finish/every_finish_record_type_5906.jsonl` | every finish of the 70 record-type main paths of 5,906 |
| `data/cross_finish/short_main_paths.md`, `summary.md` | tables |
| `data/cross_finish/sample_big_families.jsonl.gz` | 500 new finishes each for the big 5,907 and 5,908 families, as loops |
