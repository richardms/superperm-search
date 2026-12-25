# Finishes with a prescribed symmetry group (issue 95)

24 December 2026. Tools in `experiments/group_finish/`, data in `data/group_finish/`, tests in
`tests/test_group_finish.py`. Vocabulary as in `docs/mirror_finish.md`: a main path is rows and joins, a
finish is a set of loops (2-cycles) that brings in every 1-cycle off the main path exactly once and hangs
together as a tree. A finish depends only on the set of 1-cycles that the main path visits.

## Summary

| Question | Answer |
|---|---|
| What is new? | A finisher that takes any group of symmetries of a main path's set of 1-cycles and lists every finish that the group maps to itself. The mirror pairs of issue 70 are the case of two maps |
| Where does it apply? | To main paths whose set has more symmetries than a mirror. In our lists these are 14 main paths of 5,907 (8 different sets); none of value 10 or more is left (section 2) |
| The corpus's own main path (four whole 3-cycles, 48 symmetries) | 921 finishes that are different under those symmetries: 142 with threefold symmetry, 727 with a group of four maps, 6 with six maps, 46 with a twofold symmetry that is not the plain mirror |
| Complete lists there | Every group of three or more maps that the tool covers: threefold exactly 2,320 finishes; six maps exactly 24 for each of two groups; four maps exactly 2, 1,608, 762, 172, 372 and 548 for six kinds of group and none for two; none with 8, 12 or 24 maps |
| Other main paths | two whole 3-cycles: exactly 6 and 182 finishes with four maps (94 different); a 21-row main path: exactly 14 finishes with threefold symmetry (7 different) |
| Strings | 1,022 different finishes in all, each with a checked string of 5,907. 1,014 are new to our data; they stand for 12,350 finishes when all their images are counted |
| How different are they? | Typically 62 of about 140 walked 2-cycles from the nearest known string (two corpus strings: about 36); 962 of the 1,014 are more than 40 away |
| Does it help below 5,907? | No. It needs a symmetric main path, and the symmetric main paths of value 10 or more that our lists and issue 48 hold are all proved to have no finish |

So this is variety at 5,907, the length where our data was one cloud until this morning, and nothing at the
record. In one respect the kind of string is not new to the world: strings of 5,907 on this main path are
known since 2019 (Egan's "4-cycle" kernel). Symmetric finishes of it I have only compared with what our own
`data/` folder holds.

## 1. The idea

`mirror_finish/symmetries.py` lists the maps (a renaming of the symbols, with or without reversal of the
direction) that take the set of 1-cycles of a main path to itself. They form a group G. Take a subgroup K. A
finish that every map of K takes to itself consists of whole K-orbits of loops. If no map of K except the
identity keeps a 1-cycle in place, such a finish is exactly a finish of a smaller problem on the orbits:

- a node is a K-orbit of 1-cycles (it is on the main path or off it as a whole);
- a loop is a K-orbit of usable loops whose six 1-cycles lie in six different orbits;
- a loop hangs from one of its six nodes and brings in the other five.

With k maps in K the problem is k times smaller, and every tool we have for finishes works on it unchanged:
the search of `mirror.search_pairs`, and `cross_finish/every.py`, which lists every finish. This is the
method of Kramer and Mesner for designs with a prescribed automorphism group, applied to finishes.

**Why it is exact.** A tree on the orbits lifts to a tree: an orbit of loops has k disjoint loops, each
1-cycle of a node is in exactly one of them, and every lifted loop hangs from a 1-cycle whose node is nearer
the main path. The other way, let F be a finish that K keeps, and suppose a loop q of F had two 1-cycles c
and g(c) in one orbit (g in K, not the identity). The map g takes the loops of F to loops of F and the place
where a loop hangs to the place where its image hangs. If g(q) = q, then g keeps the 1-cycle where q hangs,
which K does not allow. Otherwise q and g(q) are two loops of F through g(c), and following g round gives a
ring of loops q, g(q), g(g(q)), ... each hanging from a 1-cycle that the one before brings in: not a tree.
So every loop of F has its six 1-cycles in six orbits, and F is a finish of the problem on the orbits.
The program also checks every string it builds with `superperm.evaluator.is_superpermutation` and checks
that every map of K keeps the set of loops.

**What "symmetric" means for the string.** The maps keep the set of loops and the set of 1-cycles of the
main path. They do not keep the string letter for letter (only a mirror of a palindromic main path does):
the image is the same structure with the main path walked from another end or spelled another way.

**What the tool leaves out.** A group with a map that keeps a 1-cycle in place. A finish kept by such a map
would need loops that the map takes to themselves, and the problem on orbits has no such loops. These
groups are counted below as "not covered", which is not "none".

## 2. Which main paths

A finish with a group needs a main path whose set has one. Of the 42,400 mirror-symmetric main paths in the
lists of `data/mirror_finish/` 19 have more maps than the identity and one mirror
(`data/mirror_finish/set_symmetries.jsonl`). Five of them have value 10 or 15 and no finish at all (issue
82). The other 14 have value 5, which is a string of 5,907. They are 8 different sets of 1-cycles:

| Main path | Rows | Maps | Result |
|---|---|---|---|
| `66666[4321]66666[4321]66666[4321]66666`, the corpus's main path (4 spellings in the lists) | 20 | 48 | section 3 |
| `66666[4321]66666`, two whole 3-cycles (2 spellings) | 10 | 8 | section 5 |
| `6664666[4312]6664666[4312]6664666` | 21 | 6 | section 5 |
| `66666`, one whole 3-cycle | 5 | 20 | no group fits: 138 loops are not a multiple of 5 or 10, and the groups of four maps keep a 1-cycle in place |
| `66666[4321]66666[4321]66666`, three whole 3-cycles (2 spellings) | 15 | 4 | not covered: the group of four keeps a 1-cycle in place |
| `6466366466646636646` | 19 | 4 | not covered, for the same reason |
| `66663[213]46666[4312]66664[132]36666` | 20 | 4 | not covered, for the same reason |
| `6[312]466646664[312]6[1324]6[312]466646664[312]6` (2 spellings) | 22 | 4 | no finish with the group of four (complete) |

Spellings of one set give the same problem; `record.py` checks that their results agree.

Is there a larger set of this kind? The corpus's main path visits exactly the 120 1-cycles in which the
symbols 1, 2, 3, 4 keep one cyclic order. The next set of the kind is the 360 1-cycles in which three symbols
keep one cyclic order. `larger_sets.py` shows that no walk of whole 3-cycles joined by four-letter joins
visits it: every such walk that stays inside it stays inside the 120. (Leaving them takes a five-letter
link, which costs more than a four-letter join; I did not search those.)

Symmetric main paths of higher value outside these lists are the closed chains of issue 48 (the main path
is a unit repeated two to five times by a renaming). All 6,803 chains that could give 5,904 to 5,906 are
proved to have no finish (`docs/symmetric_chains.md`, issue 82). So the method has nothing to work on
below 5,907.

## 3. The corpus's main path

The set is the 120 1-cycles with the cyclic order 1, 2, 3, 4. A map is written as the image of `1234567`,
with an `r` when the direction is reversed too. The 48 maps are: a turn of 1, 2, 3, 4 by any number of
places together with any rearrangement of 5, 6, 7 (24 maps), and a reflection of 1, 2, 3, 4 together with
any rearrangement of 5, 6, 7 and reversal (24 maps). `3214567r` is the mirror of the palindromic text, the
one that issues 70 and 86 used. The group has 120 subgroups in 54 classes; 46 classes have three or more
maps. `run_groups.py` lists the finishes for one group of every class. "Kinds" is the number of groups in
the class; all of them give the same finishes up to a map of the main path. Every list is complete.

| Group (maps besides the identity) | What the maps do | Kinds | Finishes | Steps |
|---|---|---|---|---|
| `1234675 1234756` | 5, 6, 7 turned | 1 | 2,320 | 16 million |
| those two with `1432567r 1432675r 1432756r` | the turn of 5, 6, 7 and a mirror | 2 | 24 | 33,000 |
| the other five classes of six maps that the tool covers | | 7 in all | 0 | |
| `1234576 1432567r 1432576r` | a mirror, 6 and 7 swapped | 6 | 2 | 40,000 |
| `1234576 3412567 3412576` | half turn, 6 and 7 swapped, no reversal | 3 | 0 | |
| `1432567r 3214567r 3412567` | both mirrors through symbols, half turn | 1 | 1,608 | 450 million |
| `1432567r 3214576r 3412576` | as before, with 6 and 7 swapped in two of the maps | 6 | 762 | 229 million |
| `1432576r 3214576r 3412567` | both mirrors with the swap, half turn | 3 | 172 | 166 million |
| `2143567r 3412567 4321567r` | both mirrors between symbols, half turn | 1 | 0 | 13 million |
| `2341567 3412567 4123567` | quarter turn of 1, 2, 3, 4 (the closed chain of issue 48) | 1 | 372 | 347 million |
| `2341576 3412567 4123576` | quarter turn with 6 and 7 swapped (issue 48's other chain) | 3 | 548 | 539 million |
| 16 classes with 8, 12 or 24 maps | | | 0 | |
| 15 classes: 3 with four maps, 1 with six, 11 with 8 to 48 | a map keeps a 1-cycle in place | | not covered | |

For the groups with finishes the problem on orbits has 100 to 200 nodes off the main path and 84 to 172
loops. A list of 500 million steps takes about 19 minutes on one core.

**Own groups.** `record.py` computes for every finish the whole group of maps that keep it. Of the 2,320
threefold finishes 2,272 have exactly the three maps and 48 have six, which are the 24 finishes of each of
the two groups of six: the two runs agree. No finish found has more than six maps.

**Different finishes.** A map of the main path takes a finish to a finish, with the same string up to
renaming, direction and the spelling of the main path. Counting such images once:

| Own group | Different finishes | Images of each | New to our data |
|---|---|---|---|
| three maps (`1234675 1234756`) | 142 | 16 | 142 |
| six maps | 6 | 8 | 6 |
| four maps, `1432567r 3214576r 3412576` | 381 | 12 | 378 |
| four maps, `2341576 3412567 4123576` | 137 | 12 | 136 |
| four maps, `1432567r 3214567r 3412567` | 134 | 12 | 133 |
| four maps, `1432576r 3214576r 3412567` | 43 | 12 | 43 |
| four maps, `2341567 3412567 4123567` | 31 | 12 | 30 |
| four maps, `1234576 1432567r 1432576r` | 1 | 12 | 0 |
| two maps, not the plain mirror (section 4) | 46 | 24 | 46 |
| all | 921 | 12,148 in all | 914 |

The seven that are not new are checks of the lists. Five strings of this morning's mirror search (issue 86)
turn out to have a group of four maps, and the lists contain all five. Two strings of 5,907 that issue 48
built as closed four-fold chains (`66666[4321]` and `66666[4312]`, four times each) are the quarter turn and
the quarter turn with the swap, and the lists contain both. None of the corpus's own 1,410 strings on this
main path has any symmetry.

## 4. Groups of two maps

A group of two maps leaves a problem too large to list (about 220 loops on orbits, 60 to choose). So
`two_maps.py` searches instead, as `mirror_finish/more_seeds.py` did for the plain mirror: two symbols may
not hop, and every random order is another run. The barred pair must be kept by the map. 40 orders for
every possible pair, at 3 million steps:

| Map | What it does | Kinds | Pairs | Runs | Finish | Dead | Step limit |
|---|---|---|---|---|---|---|---|
| `1432576r` | a mirror with 6 and 7 swapped | 6 | 5 | 200 | 70 | 0 | 130 |
| `3412567` | half turn of 1, 2, 3, 4, no reversal | 1 | 5 | 200 | 15 | 11 | 174 |
| `3412576` | half turn with 6 and 7 swapped, no reversal | 3 | 3 | 120 | 13 | 0 | 107 |
| `1234576` | 6 and 7 swapped, no reversal | 3 | 11 | 440 | 3 | 400 | 37 |
| `2143567r` | the mirror between symbols | 2 | 5 | 200 | 0 | 80 | 120 |
| `1432567r` | the plain mirror | 2 | 11 | issue 86: 1,540 runs | 346 | | |
| `2143576r` | | 6 | | not covered: keeps a 1-cycle in place | | | |

Of the 101 runs that end with a finish, 51 give one of three finishes that have a group of four maps and
are in the lists of section 3 (two of them are among the five that the mirror search had found). The other
50 give 46 different finishes whose own group is exactly the two maps: 28 with the mirror and swap, 12 with
the half turn, 4 with the half turn and swap, 2 with the swap. The last 18 have a symmetry that does not
reverse the string. No stored string of ours had a twofold symmetry of that kind: the mirror searches give
reversing symmetries only, and the rotational strings of issue 48 have three, four or five maps.

"Dead" is a proof for that map and barred pair only. More orders would give more finishes of these kinds;
the rate is about one run in three for the mirror with swap and one in ten for the half turns.

## 5. The other main paths

**Two whole 3-cycles**, `66666[4321]66666` (8 maps, every subgroup alone in its class). Two groups of four
maps can be used. `1432567r 5234167 5432167r`: exactly 6 finishes (3 different). `1432576r 5234176 5432167r`:
exactly 182 finishes in 641 million steps (91 different). Of the other five groups of four maps two have no
finish and three are not covered, as is the whole group of eight. All 94 are new.

**`6664666[4312]6664666[4312]6664666`** (21 rows, 6 maps). The three maps without reversal (`3641572`,
`4713526`) turn the three units of the main path: exactly 14 finishes, 7 different. One has the structure of
a string of issue 48 (its three-fold chain `66646665[4213]`, the same closed chain read from another row),
6 are new. With all six maps: no finish.

## 6. The strings

`data/group_finish/different_finishes.jsonl.gz` has one line per different finish, 1,022 in all, with its
loops, its own group and the kind of group, the number of its images, the lists and searches that found it,
and whether it was known. `strings_5907.txt.xz` has the 1,022 strings in the same order. Every one is a
checked superpermutation of 5,907 symbols, and no two are equal.

"Known" is decided four ways: the same finish up to a map of the main path as a finish stored by the mirror
searches (issues 70 and 86, including the 81,659 finishes reached by flips); the same finish up to a map as
any string under `data/` that reads as a finish of this main path in any spelling; the same string up to
renaming and reversal; or the same structure as a stored string by the census of issue 77 (distance 0).
Eight are known (section 3 and section 5), 1,014 are new.

Distance, in walked 2-cycles that differ from the nearest known string under the best renaming and direction
(`structure_census/nearest.py`; a string here walks 138 to 142 of them), for the 1,014 new ones:

| Compared with | Least | Median | Most |
|---|---|---|---|
| the census store (corpus, Egan's and the published strings, issues 48 to 79) | 48 | 67 | 84 |
| the 408 strings of this morning's mirror searches | 2 | 62 | 84 |
| the nearer of the two | 2 | 62 | 84 |

15 of the 1,014 are within 20 of a known string and 52 within 40; the other 962 are further. For scale:
two strings of the corpus are about 36 apart, and two strings of the mirror search about 78. Among
themselves (a random 200): the nearest other one is 44 away at the median (least 3), and a typical pair is
85 apart. So this is a wide family, not one cloud, with some close pairs inside it.

Two cautions about the distance. The spelling of the main path counts in it: a whole 3-cycle entered by
`[4312]` instead of `[4321]` is walked in rows of another symbol, so one finish with two spellings can be up
to 10 walked 2-cycles apart (this is how issue 48's `66666[4312]` string, 10 from the nearest string here,
turned out to be the same finish as one of them). And the flip relatives of issue 86 (44,971 strings) are
compared as finishes only, not by distance.

## 7. What it means

1. For the training set: 1,014 new strings of 5,907 of kinds we did not have (threefold symmetry, groups of
   four and six maps, twofold symmetry without reversal), far from the corpus, and complete lists for every
   group the tool covers, which random search cannot give.
2. For the record: nothing. The method needs a symmetric main path, and above value 5 our lists have none
   that can be finished. The record's own symmetry is a mirror with a defect of 10 loops
   (`docs/near_mirror.md`), which no group describes.
3. Open: the groups with a map that keeps a 1-cycle in place (they need loops that are their own image);
   more orders for the groups of two maps.

## Files and commands

| File | Content |
|---|---|
| `experiments/group_finish/orbits.py` | the group of a main path, its subgroups and classes, the problem on orbits, `invariant_finishes`, `first_finish`, own groups |
| `experiments/group_finish/run_groups.py` | every class of subgroups of one or more main paths: `run_groups.py OUT CAP MOST PROCS MINORDER MAXORDER ROUTE ...` |
| `experiments/group_finish/two_maps.py` | groups of two maps with barred pairs and random orders: `two_maps.py OUT CAP 0-39 PROCS ROUTE [MAP ...]` |
| `experiments/group_finish/record.py` | collects the runs into `data/group_finish/`: `record.py OUT_DIR RESULTS ...` |
| `experiments/group_finish/larger_sets.py` | section 2: no walk of whole 3-cycles visits the larger set |
| `data/group_finish/classes.jsonl` | one verdict per main path and class of subgroups (66 lines) |
| `data/group_finish/finishes.jsonl.xz` | every finish of every list |
| `data/group_finish/two_maps.jsonl.gz` | the 1,160 runs of section 4 |
| `data/group_finish/different_finishes.jsonl.gz` | the 1,022 different finishes |
| `data/group_finish/strings_5907.txt.xz` | their strings |
| `data/group_finish/summary.json` | the counts |

The first sweep (every class with three or more maps on all 14 main paths, 20 million steps a class) takes
8 minutes on four cores and completes all but seven lists; those took 39 to 641 million steps.
