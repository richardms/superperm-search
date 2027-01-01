# Mirror search: many random orders, islands, other four-letter joins (issues 70 and 86)

24 December 2026. Continues `docs/mirror_finish.md` and `docs/mirror_finish_second_pass.md`.
Tools: `experiments/mirror_finish/more_seeds.py` (runs), `many_orders.py` (collects and measures), `islands.py`,
`sample_paths.py` (draws longer main paths at random).
Data: `data/mirror_finish/` (the files are listed at the end).

Words as in the earlier write-ups. The mirror search finishes a main path that is its own mirror image with
loops in mirror pairs, and with two symbols barred from hopping. "Apart" is the measure of the structure census
(issue 77): the number of walked 2-cycles that two strings do not share, after the best renaming and choice of
direction. A string of 5,907 on a 20-row main path walks 140 2-cycles.

## Summary

- **The corpus's own main path has a great many mirror-symmetric finishes, found with many random orders of
  the search.** The corpus (`data/corpus/first_corpus/strings_5907.txt`) holds 1,410 strings of 5,907, all on the main
  path `66666[4321]66666[4321]66666[4321]66666`. They were made by a walk in small steps from one known finish,
  and the census shows it: they are one group of near relatives. The mirror search with two barred symbols
  finishes the same main path from nothing in about a million steps (3 seconds), in about one run of four.
  140 random orders for each of its 11 pairs of barred symbols (1,540 runs, an hour on two cores) gave 346
  finishes: 306 different strings, 260 different structures, 123 groups. The first 40 orders alone gave 99
  strings, 89 structures, 67 groups, so the supply is not drying up.
- **Like for like** (99 strings each):

  | | 99 corpus strings drawn at random | the first 99 strings of the mirror search |
  |---|---|---|
  | different structures | 99 | 89 |
  | groups when strings sharing 75% are chained | 1 | 67 |
  | two structures apart: least, typical, most | 4, 36, 68 | 2, 78, 93 |
  | from the nearest structure stored before | | 51 to 74 (typical 62) |
  | finishes that a four-loop flip applies to | 99 (3 to 21 flips each) | 57 (2 to 14 flips each) |
  | pairs of finishes that share a part that can be swapped | 295 of 298 | 6 of 300 |

  So the corpus is one connected cloud, and the new finishes are scattered points far from it and from each
  other.
- **Each new finish is the seed of a walk through its relatives.** The four-loop flip of issue 73 needs no
  search. Applied to one half of a mirror-symmetric finish it gives a finish that is not its own mirror image.
  Walking every flip from the 306 seeds gives **81,659 different finishes and 44,971 different strings**: 122
  seeds are rigid (no flip applies), 160 walks end by themselves with 3 to 2,924 finishes, and 16 were stopped
  at 4,000 finishes. Stopped walks of different seeds can run into the same island; three pairs of them share
  finishes, and the two totals count every finish once (section 2).
- **Two bars gave finishes in some trials.** All 13 runs with no barred symbol or with one reached the limit
  of 3 million steps on this main path. That is no proof that two are needed.
- **Other main paths are not like this.** The 58 other working cases of 5,907 (47 main paths) were run with 12
  random orders each: 304 of 696 runs finish, but they give only 100 different strings (40 of them not stored
  before), 1 to 6 per main path. The exceptions are the other spellings of the corpus's main path (below).
- **Other four-letter joins.** The value-5 lists of the first pass had no four-letter join except `[4321]` at
  the centre. With all 23 four-letter joins there are 632 more mirror-symmetric main paths of up to 23 rows.
  Ten of them finish: six new sets of 1-cycles and four spellings of the corpus's set (the corpus's main path
  itself among them, which is how the first point was found). 16 new strings, each 54 to 78 apart from every
  stored structure.
- **One whole 3-cycle and three whole 3-cycles finish.** No stored string had either main path, and issue 83
  left both open. `66666[4321]66666[4321]66666` (15 rows) finishes in 3 of 329 runs. The single 3-cycle
  `66666` (5 rows, 138 loops) finishes in none of the first 200 runs and in 6 of the next 1,000.
  Strings of this last kind are not new to the world: the superpermutators list had them in February 2019
  (section 5). They are the first in this repository.
- **Where it stops** (section 8). On longer main paths of 5,907 (90 drawn at random with 28 to 41 rows) two
  barred symbols prove every case dead at once. The plain search without the mirror gains nothing from many
  random orders. At 5,906 many orders at a low limit do not replace one order at a high limit. And the complete
  list of mirror-symmetric main paths of value 10 was continued from 34 rows to 40: all 29,771 further main
  paths are proved to have no mirror-symmetric finish.
- **The later passes on the lists of the first pass are finished or stopped** (section 6). 5,906 with plain
  mirror pairs: the third pass at 100 million steps proves 23 more cases dead and finishes none; 46 stay open.
  5,907: 46 new strings on 34 main paths, 36 of them new structures.

## 1. Many random orders on the corpus's main path

The main path `66666[4321]66666[4321]66666[4321]66666` is four whole 3-cycles: 20 rows of six 1-cycles, 120
1-cycles, value 5. A finish has 120 loops. Its mirror renaming swaps symbols 1 and 3 and keeps the other five
in place, so 11 pairs of symbols can be barred together: 1 and 3, and the ten pairs out of 2, 4, 5, 6, 7.

The search is the one of `finish.py`, with a random order of the loops given by a seed and a limit of 3 million
steps (about 6 seconds):

```
python3 experiments/mirror_finish/more_seeds.py CASES.jsonl OUT.jsonl 1-40 3e6 2
python3 experiments/mirror_finish/more_seeds.py CASES.jsonl OUT2.jsonl 41-140 3e6 2
```

| barred symbols | runs | finishes | different strings (first found with this pair) | of these rigid (no flip applies) |
|---|---|---|---|---|
| 1 and 3 | 140 | 38 | 38 | 38 |
| 2 and 4 | 140 | 25 | 25 | 11 |
| 2 and 5 | 140 | 40 | 34 | 5 |
| 2 and 6 | 140 | 41 | 38 | 13 |
| 2 and 7 | 140 | 33 | 33 | 8 |
| 4 and 5 | 140 | 25 | 25 | 8 |
| 4 and 6 | 140 | 34 | 32 | 9 |
| 4 and 7 | 140 | 36 | 33 | 7 |
| 5 and 6 | 140 | 25 | 19 | 11 |
| 5 and 7 | 140 | 22 | 14 | 6 |
| 6 and 7 | 140 | 27 | 15 | 6 |
| all | 1,540 | 346 | 306 | 122 |

No run proved its family dead: a run either finishes or reaches the limit. The finishes need 9,700 to 3.0
million steps (typical 1.0 million). The first 40 orders (440 runs) gave 104 finishes and 99 strings; they are
the first 99 records of the data file.

Every string is checked again as a superpermutation, built again from its main path and loops, is its own
mirror image, and none of its loops hops a barred symbol (`tests/test_mirror_many_orders.py`).

**How different they are.** Every one of the 306 strings is 41 to 76 walked 2-cycles from the nearest structure
stored before (typical 63; all but one at least 50), the corpus's 1,409 strings included. One of the 306 is a
string that the run of section 4 had found; the other 305 were stored nowhere. Among themselves they are 260
structures: 30 structures hold two to four strings each. Those are one finish carried over by a symmetry of
the main path's set of 1-cycles that is not a symmetry of the path, so the path runs through the same loops
from another place (checked on the first 99: a renaming takes loops to loops and rows to rows). Chaining the
strings that share 75% of their walked 2-cycles gives 123 groups: 70 of one string, 23 of two, and 30 larger
ones of up to 18. Two structures are typically 78 apart (56% of the 140), at most 96. For comparison, Egan's
83 strings of 5,906 are typically 80 apart (58%).

| | first 40 orders | all 140 orders |
|---|---|---|
| runs | 440 | 1,540 |
| finishes | 104 | 346 |
| different strings | 99 | 306 |
| different structures | 89 | 260 |
| groups at 75% | 67 | 123 |
| two structures apart: least, typical, most | 2, 78, 93 | 2, 78, 96 |

**Why the corpus did not show this.** The corpus generator starts from a known finish and re-solves it with a
solver that is told to stay near it; a 5,907 string reached that way is a few flips from the last one. Its
1,409 strings (as held by the census) are typically 37 walked 2-cycles apart and never more than 68 in the
sample above, and nearly every pair shares small parts that can be swapped. Three plain exact searches from
nothing reached 20 million steps without a finish (issue 83), and 150 more random orders at 1 million steps
did not end either (section 8). The two barred symbols and the mirror pairs make a small search that ends, and
its answers happen to lie all over the place.

## 2. Islands

`flips.py` (issue 73) knows every four-loop flip: four loops out, four others in, the same 1-cycles brought
in. `islands.py` takes a seed and walks every flip, and every flip of the results, to the end, or until a
round of flips has brought the walk to 4,000 finishes or more:

```
python3 experiments/mirror_finish/islands.py data/mirror_finish/many_orders_corpus_path.jsonl.gz OUT.jsonl.xz 4000
```

| finishes recorded in a walk | walks | different strings in each |
|---|---|---|
| 1 (rigid: no flip applies) | 122 | 1 |
| 3, 4 | 2, 62 | 2, 3 |
| 9, 12, 16, 25, 36 | 7, 1, 20, 10, 2 | 6, 7, 10, 15, 21 |
| 49, 75, 81, 100 | 10, 9, 13, 1 | 28, 40, 45, 55 |
| 144 to 400 | 5 | 78 to 210 |
| 441, 625, 784 | 9, 4, 2 | 231, 325, 406 |
| 1,681, 1,936, 2,924 | 1, 1, 1 | 861, 990, 1,479 |
| 4,000 to 4,002 (stopped) | 16 | 2,084 to 2,522 in each stopped walk |

The 298 walks hold 83,220 entries, and their string counts sum to 45,858. Those sums count some finishes
twice. The 282 walks that ended by themselves are whole islands and share nothing (19,210 finishes, 10,203
strings). The 16 stopped walks are samples of islands of unknown size, and samples from different seeds can
overlap. In file order, from 1: walks 35 and 46 share 87 finishes and 47 strings, walks 77 and 82 share 336
and 233, walks 126 and 284 share 1,138 and 607. Counted once, the file holds **81,659 different finishes and
44,971 different strings**. These numbers describe the saved sample, not the size of the islands. Codex's
review (pull request 87) found the first two overlaps among the first 99 seeds, where the union is 38,891
finishes and 21,585 strings, not the 39,314 and 21,865 first reported; the third pair came with the later
seeds. On one main path two finishes give the same string exactly when one is the other's mirror image, which
is how the strings are counted (`islands.union`, `test_islands`). When a training and an evaluation set are
split, overlapping walks belong on the same side.

Eight of the 306 seeds lie in the walk of an earlier seed and have no walk of their own. Among 40 members
drawn from each of the larger walks of the first 99 seeds, two strings are at most about 38 walked 2-cycles
apart, against the typical 78 between two seeds. So an island is a tight cloud, as the corpus is. Nearly half
of the entries (38,661 of 83,220) hop a symbol that was barred in the seed of their walk: the islands leave
the special family of the seeds.

A flip and its mirror image can be applied one without the other, so an island holds finishes that are not
their own mirror image; a finish and its mirror image give the same string read backwards, which is why an
island of 81 finishes gives 45 different strings.

For a training set this gives two knobs: the number of seeds sets how many really different groups there are,
and the islands give each group its ordinary near relatives (4 walked 2-cycles apart per flip).

## 3. The other main paths

The 58 other cases (a main path with a pair of barred symbols) that the mirror search had finished at 5,907 by
this morning lie on 47 main paths. Each was run with 12 random orders at 3 million steps.

- 304 of 696 runs finish, on 43 of the 47 main paths (the other four were found with a higher limit).
- They give only 100 different strings: 60 are the ones stored before, 40 are new, on 15 main paths.
- 28 of the 43 main paths give one or two strings however the order is drawn; the most is 6, on
  `666644666[4312]666446666`.
- The spellings of the corpus's set of 1-cycles are the exception: `66666[4312]66666[4321]66666[4312]66666`
  gives 10 strings in 10 groups from 36 runs.

So the wealth of section 1 belongs to the set of four whole 3-cycles, not to the mirror search as such.
The table of all 43 is printed by `many_orders.py`.

## 4. Other four-letter joins

`list_paths.py 11 5 all4` lists the mirror-symmetric main paths of value 5 with up to 11 rows per half and all
23 four-letter joins: 5,627. Of these 632 are not in the list of the first pass
(`data/mirror_finish/paths_value5_other_joins.jsonl.gz`); they have 10 to 23 rows. Each was run with every
pair of barred symbols at 2 million steps: 3,172 cases.

| | main paths | cases |
|---|---|---|
| finish | 10 | 16 |
| proved dead (for every pair, or for the case) | 411 | 2,692 |
| open at 2 million steps | 211 | 464 |

| main path | rows | barred symbols | apart from the nearest stored structure |
|---|---|---|---|
| `666644666[4312]666446666` | 18 | 1 and 5 | 65 |
| `6666446665[4123]5666446666` | 20 | 1 and 5 | 68 |
| `6666463666[4312]6663646666` | 20 | 5 and 6 | 62 |
| `4[312]6[312]466646666[4312]666646664[312]6[312]4` | 22 | 2 and 4 | 66 |
| `66646666[4231]5664665[4231]66664666` | 23 | 3 and 7 | 74 |
| `6666[4231]664664666466466[4231]6666` | 23 | 2 and 4 | 54 |
| `66666[4321]66666[4321]66666[4321]66666` (the corpus's) | 20 | 1 and 3; 2 and 5; 2 and 6 | 61, 64, 64 |
| `66666[4312]66666[4321]66666[4312]66666` | 20 | 1 and 3; 2 and 5; 2 and 6 | 63, 68, 70 |
| `66666[4321]66666[4312]66666[4321]66666` | 20 | 1 and 3; 6 and 7 | 56, 78 |
| `66666[4312]66666[4312]66666[4312]66666` | 20 | 1 and 3; 6 and 7 | 66, 76 |

The last four are one set of 1-cycles: after a whole 3-cycle the joins `[4321]` and `[4312]` lead to the same
next 3-cycle, walked in the other direction (issue 83). The spellings with `[4312]` outside pose the same
problem of mirror pairs as the ones with `[4321]` outside (the step counts are identical); a `[4312]` at the
centre gives another mirror renaming and other finishes. The first six are sets of 1-cycles that no stored
string has.

The corpus's main path was not in the first pass because that pass allowed a four-letter join only at the
centre.

## 5. One and three whole 3-cycles

At six symbols the main paths of one, two and three whole 3-cycles carry 42,288, 1,544 and 144 of the 45,116
known strings of 872 (issue 77). At seven symbols this repository had strings for four whole 3-cycles (the
corpus) and for two (`66666[4321]66666`, issue 70), none for three or one. Issue 83 tried both with the plain
search, with a carried finish and with a solver, and left them open.

The mirror renaming of `66666` allows five pairs of barred symbols (1 and 4, 2 and 3, 5 and 6, 5 and 7, 6 and
7), that of `66666[4321]66666[4321]66666` four (3 and 4, 5 and 6, 5 and 7, 6 and 7; 1 and 2 is proved dead in
570 steps). Random orders at 3 million steps:

| main path | rows | random orders | runs | finishes |
|---|---|---|---|---|
| `66666[4321]66666[4321]66666` (three whole 3-cycles) | 15 | 1 to 40 | 160 | 1 (5 and 6 barred, order 39, 1.45 million steps) |
| the same | 15 | 41 to 83, stopped | 169 | 2 (5 and 7 barred: orders 79 and 80) |
| `66666` (one whole 3-cycle) | 5 | 1 to 40 | 200 | 0 |
| `66666` | 5 | 41 to 240 | 1,000 | 6 (2 and 3 barred: orders 46, 78, 147, 205, 211; 5 and 7 barred: order 82) |

- **One whole 3-cycle.** Six checked strings of 5,907 with 138 loops each, their own mirror images. They
  walk 143 2-cycles, are 67 to 75 from the nearest stored structure and 55 to 92 from each other (six
  structures, six groups). The quickest needed 110,000 steps. So the question of issue 83 is answered: the main
  path of 5 rows has finishes, and the search finds one in one run of 200. The pairs are not alike: with 2 and
  3 barred 5 of 240 runs finish, with 5 and 7 barred 1 of 240, with the other three pairs none of 240 each.
- **Three whole 3-cycles.** Three checked strings with 126 loops, their own mirror images, 65 to 77 from the
  nearest stored structure and 69 to 81 from each other.
- **Their islands** (section 2's flips): on `66666` three seeds are rigid and three have islands of 2, 4 and 4
  finishes; on three whole 3-cycles two are rigid and one has an island of 9. Each path gains five distinct strings beyond the seeds.
  On the single cycle three of the five are their own mirror images and two are not. On the triple
  cycle two are their own mirror images and three are not. See `islands_one_3cycle.jsonl.xz` and
  `islands_three_3cycles.jsonl.xz`.
- With these the repository has strings of 5,907 on one, two, three and four whole 3-cycles.

**Not new to the world.** In the superpermutators thread "New record superpermutation for n=7" (February
2019) Bogdan Coanda describes a kernel of 249 symbols with 138 extensions of 41 symbols, 5,907 in all, and
reports solutions; 249 is the length of `66666` written out, and Greg Egan describes Coanda's example there as
built on a 3-cycle as its kernel. Egan also reports solutions for "the larger kernel, aka the 4-cycle". So
strings of both kinds have been known since 2019. What is new here is that our own tools now produce them in
seconds, and the strings themselves, which were compared only with this repository.
Thread: https://groups.google.com/g/superpermutators/c/KNhmzQy99ic (read through a summary, not line by line).

Every run of the first 40 orders is in `verdicts_one_and_three_3cycles.jsonl`, every later run in
`verdicts_one_and_three_3cycles_later_orders.jsonl.gz`; the strings are in `many_orders_one_3cycle.jsonl.gz`
and `many_orders_three_3cycles.jsonl.gz` with their string files.

## 6. Later passes on the lists of the first pass: final counts

`docs/mirror_finish_second_pass.md` reported these passes while they ran. Their final state is in two new
files, `strings_later_passes.jsonl` and `verdicts_later_passes.jsonl.gz` (same fields as the second-pass
files, which they include). Counts are of **cases**: a main path with one choice of barred symbols. "Dead" is a
proof for that family only; "open" means the limit on steps was reached.

| family | open after the first pass | proved dead since | finish since | still open |
|---|---|---|---|---|
| 5,906, plain mirror pairs | 139 | 91 | 2 | 46 (all tried at 100 million steps) |
| 5,906, one barred symbol | 12 | 4 | 0 | 8 (not tried again: main paths of up to 26 rows) |
| 5,907, two barred symbols | 2,880 | 1,131 | 46 | 1,703 (357 tried at 20 million steps, 1,346 not tried again) |

- **5,906, third pass.** The 69 cases open at 30 million steps were run with another random order at 100
  million: 23 proved dead (22 to 99 million steps), none finishes, 46 open. With the first two passes the
  plain mirror-pair count up to 34 rows is 3 finishing cases, 3,498 proved dead, 46 open.
- **5,907, second pass.** Stopped after 871 main paths (2,551 cases; 1,534 of them were open before) to free the
  cores for sections 1 to 5. It gave 46 strings on 34 main paths; 29 of the main paths are new, and 28 of
  their sets of 1-cycles are in no string stored before. By the census 36 strings are 53 to 74 from every
  stored structure, 9 walk the same 2-cycles as strings of the first pass (re-readings, issue 75) and one is 8
  from one.
- No case that was decided in the first pass came out differently when it was run again (1,017 dead cases of
  5,907 and 35 cases of 5,906 were repeated).

## 7. What this is and is not

- It is a cheap source of strings of 5,907 that are really different from each other, for training sets:
  minutes on two cores, no paid compute.
- All of section 1 is on one set of 120 1-cycles. The seeds are their own mirror image and two symbols never
  hop in them. Their islands are ordinary strings, but near their seed.
- Strings of 5,907 on one whole 3-cycle and on four have been known since 2019 (section 5). Nothing here is a
  new kind of string for the world; the gain is variety in our own data and tools that make it on demand.
- It gives nothing at 5,906 or below (section 8). On the new 28-row main path of 5,906, eight further random
  orders always gave one of the same two finishes (`docs/mirror_finish_second_pass.md`).
- It needs a short main path. Section 8 shows where it stops.
- "Different" is the census measure. It ignores short rows and joins.
- The strings are compared with every string stored in this repository, not with other public collections.
  On 26 December they were added to [`data/corpus/`](../data/corpus/README.md); none of them is in the
  superpermutators collection.

## 8. Where the method stops

Four checks of the same morning, to see how far "mirror pairs, two barred symbols, many random orders" carries.

**Longer main paths of 5,907.** `list_paths.py` lists every mirror-symmetric main path and cannot go far
beyond 23 rows at value 5. `sample_paths.py` grows the same paths as a random depth-first walk and stops at
the first with the wanted number of rows and value; it gives a sample, and nothing can be concluded from what
is missing. 90 main paths of value 5 were drawn with 14, 17 and 20 rows per half (28 to 41 rows, three-letter
joins, 30 each). First one order at 2 million steps, then ten more orders at 3 million on the 20 cases still
open:

| family | cases | proved dead | open | finish |
|---|---|---|---|---|
| two barred symbols | 576 | 576 | 0 | 0 |
| one barred symbol | 312 | 310 | 2 | 0 |
| plain mirror pairs | 90 | 77 | 13 | 0 |

So 77 of the 90 main paths have no mirror-symmetric finish at all, and none of the 90 has one with two barred
symbols. The many finishes of section 1 belong to short main paths made of whole 3-cycles. The ten further
orders decided 5 of the 20 open cases (all dead): another random order can also find a proof.

**The plain search without the mirror.** `superperm.forest.settle` on the corpus's main path with 150 random
orders at 1 million steps each: none ends (5 minutes). With no barred symbol the mirror search does not end
either (section 1). In these trials only the mirror search with two bars found finishes on this path.

**5,906 with many orders at a low limit.** The reported trial on nine main paths (30 random orders
each at 3 million steps in plain mirror pairs) gave one finish in 270 runs, on a 28-row main path.
The longer plain runs found finishes on three route texts in the full list. They still reached the
limit on all seven of Egan's paths. The runs do not establish which schedule is better at equal cost.

**The complete list for 5,906, six rows further.** The value-10 list of the first pass ended at 34 rows
(three-letter joins, rows of 3 to 6). `list_paths.py 20 10 all3` (9 minutes) continues it to 40 rows: 29,771
more main paths of value 10 (4,110 with 36 rows, 8,455 with 38, 17,206 with 40). Plain mirror pairs at a limit
of 2 million steps: **all 29,771 are proved dead**, most before the first step, the longest after 1.5 million
(90 seconds on three cores). So no string of 5,906 that is its own mirror image has a main path of 36 to 40
rows with these joins and row lengths.
The same run lists the 788 main paths of value 15 with 36 to 41 rows again. They are not new: section 8 of
`docs/mirror_finish.md` already had them (`paths_value15_to_41_rows.jsonl.gz`), and the verdicts agree, all
dead. The files of this section hold both, 30,559 main paths.

For three-letter joins only, 3,305 earlier paths plus 29,771 new ones give **33,076** paths.
Section 6 also includes 242 paths with a four-letter join, all proved dead in plain pairs.
The three-letter total splits as follows.

| Plain mirror search at value 10 | Paths |
|---|---:|
| Proved dead in this family | 33,027 |
| Found a finish (24, 28 and 30 rows) | 3 |
| Reached the step limit | 46 |

**Nine of the 46 capped paths already have witnesses.** Egan's 83 published strings cover seven
of them. The one-bar archive also finishes four of those seven and two other 28-row paths with
symbol 2 barred, `6646646646663[213]66[132]3666466466466` and `6646646646664[312]55[312]4666466466466`.
These two use loops from Egan's construction but have different route texts (section 6 of
[the original report](mirror_finish.md)). Every barred witness is valid without the bar.

Thus the checked archives show **12 witnessed paths and 37 without a verdict** (20 to 30 rows)
alongside the 33,027 exclusions. This counts route texts. It leaves the original run statuses intact.

## Files (`data/mirror_finish/`)

| file | what |
|---|---|
| `many_orders_corpus_path.jsonl.gz`, `strings_many_orders_corpus_path.txt.xz` | section 1: one record and one string per line, same order |
| `islands_corpus_path.jsonl.xz` | section 2: one line per walk, with each recorded finish as a list of loops |
| `islands_one_3cycle.jsonl.xz`, `islands_three_3cycles.jsonl.xz` | section 5: the islands of the seeds on one and on three whole 3-cycles |
| `many_orders_other_paths.jsonl.gz`, `strings_many_orders_other_paths.txt.xz` | section 3 |
| `paths_value5_other_joins.jsonl.gz`, `strings_other_joins.jsonl`, `verdicts_other_joins.jsonl.gz` | section 4 |
| `verdicts_one_and_three_3cycles.jsonl`, `verdicts_one_and_three_3cycles_later_orders.jsonl.gz`, `many_orders_one_3cycle.jsonl.gz`, `many_orders_three_3cycles.jsonl.gz` with `strings_many_orders_*.txt.xz` | section 5: every run, and the strings on one and on three whole 3-cycles |
| `strings_later_passes.jsonl`, `verdicts_later_passes.jsonl.gz` | section 6 |
| `sample_value5_28_to_41_rows.jsonl`, `verdicts_sample_value5.jsonl.gz` | section 8: the 90 sampled main paths and one verdict per case (`orders` = random orders tried) |
| `paths_value10_36_to_41_rows.jsonl.gz`, `verdicts_value10_36_to_41_rows.jsonl.gz` | section 8: the complete list of 36 to 41 rows (value 10 new, value 15 a repeat of the earlier list) and its verdicts, same order |

Record fields of `many_orders_*.jsonl.gz`: `sha` (fingerprint of the string), `length`, `route` (main path),
`rows`, `never_hop` (the barred symbols), `seed` (the random order; `finish.py ROUTE 3e6 SEED A,B` finds the
string again), `steps`, `known_before`, `loops`, `walked`, `flips`, `apart_stored` (from the nearest structure
of the census store of 06:20 UTC, which has none of the strings of this morning), `apart_in_run` (from the
nearest other string of the file; 0 for a shared structure or a file of one string), `structure`, `group75`.

To build a string from a record or from a finish of an island:
`superperm.routes.build_string(route, loops, 7, 0)`.
