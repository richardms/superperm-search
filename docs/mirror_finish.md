# Mirror-symmetric main paths finished with loop pairs and symbol bars

24 December 2026.  Issue 70 (it grew out of issue 47).  Tools in `experiments/mirror_finish/`, data in
`data/mirror_finish/`, tests in `tests/test_mirror_finish.py`.
For the later passes and combined counts see [the second-pass report](mirror_finish_second_pass.md).
Results after the first write-up (longer lists for 5,905 and 5,904, the finished 5,907 run) are in section 8.
Why one symbol never hops on the record's main paths is in `docs/never_hop.md`.
More finishes of the same main paths, got by crossing and flips, are in `docs/cross_finish.md`.

Words as in `docs/rule_finish.md`: a 1-cycle is a cyclic order of the 7 symbols (720 of them).  A 2-cycle is
"one symbol hops": take a symbol out and put it back in each of the six gaps (840 of them, six 1-cycles each).
The main path is the kernel, written as rows and joins as in `superperm/routes.py`.  A loop is a whole 2-cycle
hung on the tree: it hangs from one of its 1-cycles and brings in the other five.  A finish is a set of loops
that brings in every 1-cycle off the main path exactly once and hangs together.  The value of a main path is
its number of 1-cycles less 5 for every row and every join letter beyond three; a finished path of value V
gives a string of 5908 - V/5 symbols: value 5 a 5,907, value 10 a 5,906, value 15 a 5,905 (the record).
Symbols are named so that the string starts 1234567.

## Summary

- All 83 published strings of 5,906 are their own mirror image.  That is how Greg Egan found them in 2019.
- A main path that is its own mirror image can be finished in mirror pairs of loops, which halves the problem.
  A short lemma shows which centres can work at all: the join 321, a four-letter join, or the middle of a row
  with an even number of 1-cycles.
- One 5,906 path finished in plain mirror pairs.  Barring one or two symbols in the added loops helped on
  other paths.  Some searches reached the step limit even with this restriction.
- New strings, all checked, all their own mirror image, none stored in the repository before: see the table
  in section 6.  They include main paths for 5,907 beyond the corpus path `66666[4321]66666[4321]66666[4321]66666`
  and main paths for 5,906 that are not of Egan's ordinary-join kind.
- Nothing at 5,905: the initial 61 listed mirror paths of value 15 are proved to have no
  mirror-symmetric finish, and so are the 22 known 5,905 main paths that are their own mirror image.

## 1. The published 5,906 strings are their own mirror image

Reverse a string and rename its symbols so that it starts 1234567 again.  For all 83 strings in
`data/known/egan_7_5906_all83.txt` the result is the same string.  They sit on 7 main paths:

| main path | rows | strings | with a symbol that never hops |
|---|---|---|---|
| `666466646646664666` | 18 | 52 | 32 (symbol 2: 13, symbol 4: 17, both: 2) |
| `666646664466646666` | 18 | 9 | 0 |
| `56664666466466646665` | 20 | 2 | 1 (symbol 2) |
| `6664664666446664664666` | 22 | 9 | 0 |
| `666366466646646664663666` | 24 | 1 | 1 (symbol 4) |
| `666646646636636646646666` | 24 | 8 | 8 (symbol 5) |
| `66466466466644666466466466` | 26 | 2 | 2 (symbol 2) |

Egan's own account ([superpermutators group, 2019](https://groups.google.com/g/superpermutators/c/Ya-H_wwt_HY)),
as I read it: about 1.57 million palindromic kernels of score 10 or more, up to 60 rows, ordinary join only,
solutions asked for in mirror pairs; 7 kernels gave strings, kernels without a solution were refuted quickly.
A second search over 13,300 general kernels of score 15 or more, up to 35 rows, gave nothing.  So for the
ordinary join and value 10 or more this ground is covered.  New here: the other join types, value 5, the
lemma on centres, and the barred symbols that make the search fast.

For comparison, the other stored strings: none of the 87 stored classes of 5,905 is its own mirror image, none
of the 1,410 stored strings of 5,907, none of the 1,377 of 5,908.

## 2. The mirror map and the lemma on centres

If a main path reads the same backwards after a renaming p of the symbols, the map
phi(permutation) = p(reversed permutation) sends the path to itself, back to front.  phi maps 1-cycles to
1-cycles and 2-cycles to 2-cycles: the mirror image of "x hops through an order" is "p(x) hops through the
mirrored order".  A finish made of pairs {L, phi(L)} gives a string that is its own mirror image, and the
problem becomes: bring in every *pair* of 1-cycles off the path exactly once, by pairs of loops
(`mirror.pair_problem`).  A loop that is its own mirror image cannot be used (it would hang from two places).

p must be its own inverse, so it swaps one, two or three pairs of symbols and keeps the rest.

**Lemma.**  If p swaps three pairs and keeps one symbol, there is no mirror-symmetric finish.

Proof.  Such a p works on a cyclic order of 7 like a reflection of a heptagon, so phi keeps 48 1-cycles in
place (every other type of p keeps none).  A main path holds at most one of them, its middle one.  Let c be a
kept 1-cycle off the path and L the loop that brings it in.  phi(L) brings in phi(c) = c, and c is brought in
once, so phi(L) = L.  Then the hop symbol of L is the kept symbol z, so L is the one loop "z hops through the
order of c without z", and it holds exactly two kept 1-cycles, c and one more, h.  The 1-cycle L hangs from
is mapped to itself, so it is h.  If h were off the path, the loop bringing it in would again be the one
self-mirror loop through h, which is L itself, and L cannot bring in the 1-cycle it hangs from.  So h is the
middle of the path, and at most one of the 47 or 48 kept 1-cycles off the path can be brought in.  ∎

Which paths this removes: a centre join 312 or 231, and a middle row with an odd number of 1-cycles.  What
remains: the join 321 in the centre (p keeps three symbols), a four-letter join (4321: p keeps five; some
others three), or the middle of a row of 6, 4 or 2 (three).  `mirror.setup` refuses the others, and
`tests/test_mirror_finish.py` checks the counts (48 kept 1-cycles, 24 self-mirror loops with two each).

## 3. Limits of mirror pairs alone on a published path

On Egan's `666646664466646666` in mirror pairs (310 pairs of 1-cycles off the path, 318 usable pairs of
loops, 62 needed):

| solver | result |
|---|---|
| exact search of `settle` (`forest._search`) on the pairs | open after 120 million steps, four random orders |
| random repair (`tried/repair_pairs.py`) | best 60 of 62 pairs after 200 million moves |
| CP-SAT, one variable per loop and hanging point, levels against rings, mirror equalities added | no cover in 300 s, 4 workers |
| CP-SAT, "every 1-cycle picks its loop" with ring cuts (`tried/cp_choose.py`) | no cover in 300 s |
| HiGHS and SCIP on the cover model with cuts (`tried/mip_cover.py`) | no first cover in 150 s |
| lazy exact search, hanging point left open (`tried/lazy.py`) | weaker than `settle`: open at 5 million steps on the record's main path, which `settle` finishes in 2,000 to 17,000 |
| two-level search, the loops on the main path first (`tried/two.py`) | 300,000 first levels in 40 s on `56664666466466646665`, no finish |

Where the difficulty sits (`given_levels.py`, on known finishes): give the search all loops of a known finish
down to some depth of the tree and let it find the rest.

| loops given | steps for the rest |
|---|---|
| 20 of 122 | 1,000 to 3,000 |
| 12 of 124 | 50,000 to 130,000 |
| 10 of 124 | about 2 million |
| 4 of 118 | more than 3 million |
| none | more than 100 million |

So there is no easy second stage to hand over to; the whole finish has to be made rigid some other way.

The finishes are also not rule-like in the sense of issue 47: a patchwork of simple rules ("the loop of a
1-cycle is the one where f(neighbour of s) hops") explains Egan's finishes hardly better than shuffled data.

## 4. Barring one or two symbols in the added loops

In 44 of the 83 published finishes one symbol never hops (table in section 1).  If a symbol never hops in a
mirror-symmetric finish, neither does its mirror partner, so a single such symbol is one that p keeps, and
two such symbols are two kept ones or a swapped pair.  `finish.py` leaves out the 120 loops in which a barred
symbol hops and runs the same exact search on what is left.

The field `never_hop` records the loop bar. The main path can still make that symbol hop. For
[issue #138](https://github.com/richardms/superperm-search/issues/138), if a symbol already hops
`h` times along the rows and joins and has `L` added loops, its total is **h + 6L**. Count two-letter
steps inside joins as well. For example, a 213 join takes a two-letter step followed by a rotation.
A limit of `k` added loops therefore allows up to `h + 6k` hops.

In section 6 the three strings on `6663[312]65[213]46666[4321]66664[132]56[312]3666` bar 1 and 4
in the loops, yet each of these symbols hops ten times on the path. Across the 59 strings of 5,907,
55 have two symbols with zero hops, one has one and three have none, as in the
[direct census](never_hop.md). The case counts and negative verdicts for the loop restrictions stand.

Published main paths, one random order each, about 700,000 steps a second:

| main path | barred | result | steps |
|---|---|---|---|
| `666646646636636646646666` | 5 | finished | 3.9 million |
| `66466466466644666466466466` | 2 | finished | 4.9 million |
| `666366466646646664663666` | 4 | finished | 12.8 million |
| `666466646646664666` | 4 | finished | 38.8 million |
| `666466646646664666` | 2 and 4 | finished | 43.9 million |
| `666466646646664666` | 2 | open | 100 million (Egan has 15 such finishes) |
| `56664666466466646665` | 2 | open | 100 million (Egan has 1) |
| `6664664666446664664666` | 1, 5 or 7 | proved dead | 5 to 55 million each |
| `666646664466646666` | 1 or 7 | proved dead | 33 and 41 million |

The finished strings are published ones (same canonical form).  Two controls:

- The pairing helped in these trials.  With the same symbols barred but loops chosen singly (the whole problem),
  `66666[4321]66666` (1 and 5), `6634666466646664366` (2 and 5), `664666466[4321]664666466` (2 and 4) and
  `666646646636636646646666` (5) all stay open at 20 million steps; in pairs they finish in 0.35 to 3.9
  million.
- The bar helped in these trials.  In plain mirror pairs the short paths mostly stay open (section 5).

In the published finishes without a never-hopping symbol, some kept symbol still hops rarely: on
`666646664466646666` and `6664664666446664664666` in 2 to 10 loops, most often 4.  That suggests a wider
family, "one symbol hops in at most K mirror pairs of loops" (`tried/budget.py`, the same search with a
budget).  It does not carry: on `666646664466646666` it stays open at 50 million steps for symbol 1 or 5 with
K = 1 and K = 2, and on `666646646636636646646666` with symbol 5 and K = 1 it is open at 6 million where the
bar finishes in 3.9 million.  These capped runs leave the wider family open.

## 5. Searches

Lists (`list_paths.py`): mirror-symmetric main paths grown from the centre, a 1-cycle refused when it or its
mirror image is already used.  Rows outside the centre have 3 to 6 1-cycles.  The centre is a row of 6, 4 or 2
or an allowed self-mirror join.  Both three-letter lists also allow a central `4321` (3 paths in the
first list and 241 in the last).  The four-letter file includes those 3 paths in its 247 entries.

| list | joins | rows per half | paths |
|---|---|---|---|
| value 10 or more | 321, 312, 231, 132, 213 | up to 17 | 3,364 (value 10: 3,305 of 18 to 34 rows; value 15: 59 of 27 to 35 rows) |
| value 10 or more | all 28 | up to 17 | 244 more (value 10: 242; value 15: 2) |
| value 5 or more | 321, 312, 231, 132, 213 | up to 11 | 5,012 (value 5: 4,997 of 5 to 23 rows) |

Each case is one main path with one set of barred symbols; limits were 2 to 100 million steps (the table of
every case, with its steps, is `data/mirror_finish/verdicts.jsonl.gz`).  "Proved dead" means: no finish in
that family.  Printed by `summary.py`:

<!-- results table: printed by summary.py -->
| string | family | rows | main paths | cases | finished | proved dead | open |
|---|---|---|---|---|---|---|---|
| 5,904 | one symbol barred in loops | 36 to 52 | 13 | 39 | 0 | 39 | 0 |
| 5,904 | plain mirror pairs | 36 to 52 | 70 | 70 | 0 | 70 | 0 |
| 5,905 | one symbol barred in loops | 27 to 35 | 61 | 189 | 0 | 189 | 0 |
| 5,905 | plain mirror pairs | 27 to 35 | 61 | 61 | 0 | 61 | 0 |
| 5,905 | plain mirror pairs | 36 to 52 | 821 | 821 | 0 | 821 | 0 |
| 5,905 | two symbols barred in loops | 27 to 35 | 2 | 10 | 0 | 10 | 0 |
| 5,906 | one symbol barred in loops | up to 19 | 2 | 6 | 1 | 2 | 3 |
| 5,906 | one symbol barred in loops | 20 to 26 | 101 | 303 | 3 | 295 | 5 |
| 5,906 | one symbol barred in loops | 27 to 35 | 3,444 | 10,332 | 2 | 10,326 | 4 |
| 5,906 | plain mirror pairs | up to 19 | 2 | 2 | 0 | 0 | 2 |
| 5,906 | plain mirror pairs | 20 to 26 | 101 | 101 | 1 | 58 | 42 |
| 5,906 | plain mirror pairs | 27 to 35 | 3,444 | 3,444 | 0 | 3,349 | 95 |
| 5,906 | two symbols barred in loops | up to 19 | 2 | 10 | 1 | 9 | 0 |
| 5,906 | two symbols barred in loops | 20 to 26 | 101 | 505 | 0 | 505 | 0 |
| 5,906 | two symbols barred in loops | 27 to 35 | 481 | 2,405 | 0 | 2,405 | 0 |
| 5,907 | two symbols barred in loops | up to 19 | 750 | 3,918 | 9 | 2,626 | 1,283 |
| 5,907 | two symbols barred in loops | 20 to 26 | 4,247 | 22,513 | 18 | 20,898 | 1,597 |
<!-- end of results table -->

The value-5 list ends at 23 rows, and the runs with two barred symbols at value 10 or more end at 30 rows.

Reading by string length:

**5,905 (value 15).**  The initial 61 paths have no mirror-pair finish.  The same holds for
the 22 of the 91 known 5,905 main paths that are their own mirror image (the record's
`4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664` among
them): the plain search refutes each in 600 to 900 steps.  So a 5,905 that is its own mirror image, if there
is one, needs a main path that is neither a known one nor in these lists (rows of 3 to 6, at most 35 rows).

**5,906 (value 10).**  Of 3,608 distinct paths in the initial lists through 35 rows, 3,547 have value 10 and 61 have
value 15.  At value 10 the one-bar runs give 6 finishes, 10,623 dead and 12 open.  The first plain run
gave 1 finish, 3,402 dead and 144 open before the second seed.  The two-bar archive covers 584 of the 588 value-10 paths up to
30 rows (1 finish, 2,919 dead).  The four remaining paths have four-letter joins.  The separate check
`test_two_barred_symbols_on_remaining_four_letter_paths` exhausts all 20 of their two-bar cases without
a finish.  That gives 1 finish and 2,939 dead for this restricted family including the check.

With one symbol barred, four of Egan's main paths and two new ones finished.  The new ones are Egan's
26-row path with its middle `44` replaced.  With two symbols barred only Egan's first finished.  In
plain mirror pairs a third new main path finished after 11.9 million steps,
`66664664663[312]66[312]36646646666` (24 rows; Egan's `666646646636636646646666` with the two joins around
its middle `66` changed to 312), and many cases are still open (see the table).  The corpus decoder cannot
read the new strings: they are not of the ordinary-join kind.

**5,907 (value 5).**  The 1,410 strings of 5,907 in `data/corpus` sit on one main path.  There are 4,997
listed value-5 paths.  The table counts each choice of two barred symbols separately.  A case open
at 2 million steps establishes neither a finish nor an exclusion.  One barred symbol
was not enough on the four shortest paths I tried (`66666`, `6664666`, `566646665`, `664666466`: open at 40
million steps, single runs); that family has not been run over the list.

## 6. The new strings

`data/mirror_finish/strings_mirror.jsonl`: one line per string with its length, main path, rows, value, the
symbols barred from hopping in the added loops, the steps the search took, `known_before` (true for the published strings that were
found again) and the string.  Every string was checked with `superperm.evaluator.is_superpermutation`, is its
own mirror image, and was compared in canonical form with every string stored under `data/`.  On
26 December they were added to [`data/corpus`](../data/corpus/README.md) and compared with the public
collection there: four of the strings of 5,906 had been published before.

<!-- strings table: printed by summary.py -->
| string | main path | rows | barred in loops | strings | known before |
|---|---|---|---|---|---|
| 5,906 | `666466646646664666` | 18 | 2 and 4; 4 | 2 | 2 |
| 5,906 | `666366466646646664663666` | 24 | 4 | 1 | 1 |
| 5,906 | `666646646636636646646666` | 24 | 5 | 1 | 1 |
| 5,906 | `66664664663[312]66[312]36646646666` | 24 | none barred | 1 | 0 |
| 5,906 | `66466466466644666466466466` | 26 | 2 | 1 | 1 |
| 5,906 | `6646646646663[213]66[132]3666466466466` | 28 | 2 | 2 | 0 |
| 5,906 | `6646646646664[312]55[312]4666466466466` | 28 | 2 | 2 | 0 |
| 5,907 | `66666[4321]66666` | 10 | 1 and 5 | 5 | 0 |
| 5,907 | `66663[213]66266[132]36666` | 15 | 4 and 5 | 3 | 0 |
| 5,907 | `66466636[312]4[312]63666466` | 17 | 1 and 2 | 1 | 0 |
| 5,907 | `6646664[312]5[213]4[132]5[312]4666466` | 17 | 4 and 5 | 4 | 0 |
| 5,907 | `66[312]3666366636663[312]66` | 17 | 1 and 2 | 1 | 0 |
| 5,907 | `664666466[4321]664666466` | 18 | 2 and 4 | 2 | 0 |
| 5,907 | `666646664[4321]466646666` | 18 | 4 and 5 | 1 | 0 |
| 5,907 | `6[312]46664666[4321]66646664[312]6` | 18 | 1 and 2 | 1 | 0 |
| 5,907 | `6634666466646664366` | 19 | 2 and 5 | 4 | 0 |
| 5,907 | `5664664666[4321]6664664665` | 20 | 2 and 5 | 1 | 0 |
| 5,907 | `65[213]46646666[4321]66664664[132]56` | 20 | 1 and 2 | 2 | 0 |
| 5,907 | `6664[312]5[213]46666[4321]66664[132]5[312]4666` | 20 | 1 and 5 | 1 | 0 |
| 5,907 | `66663[213]6[312]4666[4321]6664[312]6[132]36666` | 20 | 1 and 2 | 2 | 0 |
| 5,907 | `66664[312]63666[4321]66636[312]46666` | 20 | 1 and 5 | 1 | 0 |
| 5,907 | `66664[312]46636[312]4[312]63664[312]46666` | 21 | 4 and 5 | 1 | 0 |
| 5,907 | `46646664666[4321]66646664664` | 22 | 1 and 6 | 1 | 0 |
| 5,907 | `56663[213]6[312]46666[4321]66664[312]6[132]36665` | 22 | 3 and 6 | 4 | 0 |
| 5,907 | `65[213]466636666[4321]666636664[132]56` | 22 | 2 and 5 | 2 | 0 |
| 5,907 | `66366636666[4321]66663666366` | 22 | 1 and 6 | 2 | 0 |
| 5,907 | `6663[213]6636666[4321]6666366[132]3666` | 22 | 1 and 5 | 3 | 0 |
| 5,907 | `6663[312]65[213]46666[4321]66664[132]56[312]3666` | 22 | 1 and 4 | 3 | 0 |
| 5,907 | `66663[132]564666[4321]666465[213]36666` | 22 | 1 and 5 | 5 | 0 |
| 5,907 | `66663[213]65[213]4666[4321]6664[132]56[132]36666` | 22 | 1 and 2 | 2 | 0 |
| 5,907 | `66663[213]663666[4321]666366[132]36666` | 22 | 1 and 5 | 1 | 0 |
| 5,907 | `66664[312]55[312]4666[4321]6664[312]55[312]46666` | 22 | 1 and 2 | 2 | 0 |
| 5,907 | `6[312]4664666466[4321]6646664664[312]6` | 22 | 1 and 2 | 2 | 0 |
| 5,907 | `66646[312]366636[312]4[312]636663[312]64666` | 23 | 4 and 5 | 2 | 0 |
<!-- end of strings table -->

Different random orders of the search mostly give different finishes on the same main path
(`more_seeds.py`), so more strings on each path are cheap.

### How new are they

Two strings can differ everywhere and still be near relatives: the same loops, with one of them threaded
into the main path.  `relatives.py` counts, for a new finish and a published one, the loops they share under
the best of the 5,040 renamings and both directions (output in `data/mirror_finish/relatives.txt`).  As a
yardstick, two published 5,906 finishes on different main paths share 33 to 64 of their 116 to 124 loops,
with one exception: the finishes on `56664666466466646665` share all their 122 loops with finishes on
`666466646646664666` (that path is the 18-row one with a row of 5 added at each end, which takes one mirror
pair of loops into the path).

- The two 28-row main paths for 5,906 are relatives of that kind: all 114 loops of each new string are loops
  of one of Egan's two strings on `66466466466644666466466466`; the pair of loops at the middle `44` is
  threaded into the path as `3[213]66[132]3` or `4[312]55[312]4`.  New strings, old structure.
- The 24-row main path `66664664663[312]66[312]36646646666` is different: its finish shares 58 of 118 loops
  with the nearest published one.
- The 5,907 strings share 48 to 59 of their 120 to 132 loops with the nearest of the 1,410 stored strings.
  They are as far from the stored family as Egan's main paths are from each other.

## 7. What this does not cover

- Main paths that are not their own mirror image.  The barred symbols alone do not make those finishable.
- Finishes that are not mirror-symmetric on a mirror-symmetric path.
- Rows of 2 or 1 away from the centre, five-letter joins, paths outside the row and join limits of each list.
- Cases marked open.  A larger limit or other random orders may still finish them.
- Why the never-hopping symbol makes the search easy.  In issue 47 one never-hopping symbol was the heart of
  the rule behind the 5,908 string; here it is only an observed restriction.

## 8. Later results (24 December, after 03:10 UTC)

The tables of sections 5 and 6 are printed from the data folder and include everything below.

**Which centre for which length.**  With the join 321 at the centre the value of the main path is twice the
value of one half, so it is even: 10 or 20.  With a four-letter join at the centre it is twice that less 5,
and with a row at the centre it is also odd.  So a mirror-symmetric main path for 5,906 or 5,904 has the join
321 at its centre, and one for 5,907 or 5,905 has a four-letter join or a row there.

**5,904 (value 20).**  `list_paths.py 26 20 all3` lists every mirror-symmetric main path of value 20 with up
to 26 rows per half (rows of 3 to 6, three-letter joins, centre 321).  There are 70: none below 46 rows, 2 of
46 rows, 11 of 48, 15 of 50 and 42 of 52 (`data/mirror_finish/paths_value20_to_52_rows.jsonl`).  None has a
finish of any kind: the exact search `superperm.forest.settle` refutes each in at most 114 steps.  So they have
no mirror-symmetric finish either.

**5,905 (value 15).**  The lists now reach 41 rows with three-letter joins (847 paths) and 39 rows with all
28 joins (390 paths, 35 of them with a four-letter join away from the centre): 882 main paths in all
(`paths_value15_to_41_rows.jsonl.gz`).  All 882 are proved to have no mirror-symmetric finish, nearly all
within a few steps.

**5,906 (value 10).**  A second random order at 60 million steps on the 49 short paths (up to 26 rows) that
were open in plain mirror pairs: 5 more are proved dead, 44 are still open, no further finish.  In plain mirror
pairs the first archive for value 10 has 1 finish, 3,407 dead and 139 open.

**5,907 (value 5).**  The run with two barred symbols over all 4,997 listed paths is complete: 27 main paths
finish, 23,524 cases are proved dead and 2,880 are open at 2 million steps.  Twelve more random orders on each
of the 18 newest main paths give 59 different strings in all (139 of 216 runs finished, most of them with a
string already found: these trials do not exhaust the finishes).

**The barred symbol.**  `docs/never_hop.md` looks at symbols that never hop in every stored family.  In all
published strings of 5,905 exactly one symbol never hops, and on those long main paths the reason is the main
path itself, which blocks nearly every loop of that symbol.  On the short main paths of this document the
main path blocks few loops, and the bar is a real restriction on the finish.
