# Set first, walk second: is the known main path the best walk through its set of 1-cycles?

GitHub issue 99. Branch `claude/mirror-finish`. Tools `experiments/set_walk/`, data `data/set_walk/`,
tests `tests/test_set_walk.py`.

## 1. The idea

Every search so far chose a main path first and looked for a finish afterwards. But a finish (the loops that bring
in every 1-cycle off the main path) hardly looks at the main path: it needs to know WHICH 1-cycles are on it, not
in what order they are walked or by what joins (section 2 has the one exception). The length of the string is

    5908 - value / 5,     value = 1-cycles on the main path - 5 * cost,
    cost = rows + (letters of every join beyond three).

So for every set of 1-cycles that has a known finish there is a clean question with a large prize:

> Is there a main path through exactly this set that costs less than the one we know?

Saving one unit saves one character for every compatible finish (section 2). With such a finish, saving one
unit on a record set would give 5,904 characters, or on a set of value 10 it would give 5,905.

The answer below is no wherever it could be decided, and it could be decided for a large part of the walks: all
walks for the small sets, and for the record-type sets the walks whose rows cut a partition with the fewest rows
(in 21 of the sets of value 10 only those with exactly the fewest rows) and all walks that keep the hopping
symbols of a main path on file. Section 4 says exactly which walks those are, section 8 what is left. No new
string came out of it.

## 2. Words, and what "the same finish" needs

A main path enters each of its 1-cycles at one permutation; call it the **state** of the 1-cycle (seven choices,
one for each symbol that can come last: the **hopping symbol**). It walks the 1-cycle from the state to its
**exit**, the permutation just before the state. From there

* the **row step** leads to the state of the next 1-cycle of the same 2-cycle (same hopping symbol, no cost),
* a **join** of three letters or more leads to the first state of a new row.

A **row** is 1 to 6 states in a line of row steps; six are a whole 2-cycle. A main path through a set S visits every
1-cycle of S once and no other (`routes.lay` refuses a second visit).

A set of loops is a finish for a main path if (a) the loops and the main path hang together as one tree that
contains every 1-cycle once, and (b) no loop is the 2-cycle of an exit of the main path (`Laid.forbidden`).
Condition (a) reads only the set. Condition (b) is automatic for a row of two 1-cycles or more, because its 2-cycle
holds two 1-cycles of the main path and so can be in no finish at all. It bites only for a **row of a single
1-cycle**: the 2-cycle of that row may be a loop of a known finish. So: a new walk through the same set takes over
every known finish, except those with a loop on the 2-cycle of one of its one-1-cycle rows. `routes.build_string`
makes the check.

## 3. Three tools for any walk

All in `experiments/set_walk/rewalk.py`. Each is a proof when it says no.

| tool | what it gives | how |
|---|---|---|
| `least_rows(S)` | the fewest rows that S can be cut into; no main path through S has fewer | exact cover, CP-SAT, proved optimal for every set here in about a second |
| `search(S, cost, rows, extra)` | EVERY main path through S, from every start (7 for each 1-cycle), with any rows and any joins up to five letters, within the limits | depth first, numba. Bound: prices of the 1-cycles from the linear program of the row count; no row inside S is priced above one row (asserted in whole numbers), so the 1-cycles still to visit need at least the sum of their prices in rows |
| `fewest_links(S, R)` | over ALL partitions of S into exactly R rows: the fewest rows, beyond one, that are not followed by a three-letter join | one HiGHS model: rows are the variables (a whole 2-cycle six times, once for each 1-cycle it can be entered at), three-letter joins link row ends to row beginnings, rings of rows are allowed |

`walk_on_rows(S, R)` minimises the number of breaks between chains of three-letter joins with exactly R rows
and no rings. This gives a lower bound on extra letters. It tries to connect the chains of one optimum, checking
all orders up to eight chains and just one order above eight. Failure to connect them proves no exclusion.

A ring constraint must include the selected rows as well as their links. For example, close `66666` from
`1234567` by 321 and add `1[213]1` from `5612437`. The open path `3666632` from `4561237` covers the same
32 cycles in seven rows and retains all five ring links. Splitting the first six into two threes opens the ring.

General solvers that did NOT work and need not be tried again: a SAT model of the states (no model after 1.6
million conflicts on a set of 120), CP-SAT with a circuit over all states (no answer on a set of 60), CP-SAT with
rows and a circuit (fine on 60, out of time on 120 and 390), HiGHS with one variable for each arc between states
(linear bound 24.9 where the answer is 75), HiGHS with rows as variables but the number of rows left free (linear
bound 70, no answer in 240 seconds).

## 4. The lemma

For a partition P of S into rows, put **links** between its rows: a link is a three-letter join from the exit of the
last state of a row to the first state of a row. Every row may have one link out and one link in. A whole 2-cycle
may be entered at any of its six 1-cycles (it then ends at the one before), one choice for both its links. Nothing
else is asked: the links may close rings of rows, and a row of two 1-cycles or more may be linked to itself. Let
M(P) be the largest number of links, and

    L(P) = max(rows(P) - M(P), 1) - 1        "the rows, beyond one, that no three-letter join follows".

A main path whose rows are exactly the rows of P has at most M(P) three-letter joins, each other join costs at
least 1, so it costs at least rows(P) + L(P). The lemma says that cutting the rows does not help:

> **Lemma.** Let W be a main path through S each of whose rows is a piece of a row of P (the same states in the same
> order; a whole 2-cycle of P may be cut anywhere). Then cost(W) >= rows(P) + L(P).

*Proof.* Let P have r rows and W have r + t rows, M' of its joins with three letters. Each other join costs at
least 1, so cost(W) >= (r + t) + (r + t - 1 - M').

Take a row of P that W cuts into k pieces, in their order along the row (for a whole 2-cycle: in cyclic order,
starting at any piece, and let the whole 2-cycle be entered at the first state of that piece). The first state of
the first piece and the last state of the last piece are the two ends of the row of P. The other 2(k - 1) ends of
pieces are **inner** ends. Over all rows there are 2t inner ends.

A three-letter join of W leaves one end of a piece and arrives at one end of a piece, and no end is used twice. So
at most 2t joins touch an inner end. Each of the others, at least M' - 2t, leaves the last state of a row of P and
arrives at the first state of a row of P: it is a link of P (perhaps from a row to itself, perhaps closing a ring
with others, which is why the count of links allows both). Hence M(P) >= M' - 2t and

    cost(W) >= 2(r + t) - 1 - M' >= 2(r + t) - 1 - M(P) - 2t = r + (r - 1 - M(P)).

If M(P) <= r - 1 that is r + L(P). If M(P) = r then L(P) = 0 and cost(W) >= r + t >= r. ∎

The same counting gives M(Q') <= M(Q) + 2 (rows(Q') - rows(Q)) for any partition Q' that cuts the rows of a
partition Q further.

**Which walks does this cover?** Join the states of a main path W by row steps wherever two of them are neighbours:
that is the coarsest partition P(W) whose rows W cuts. With b = `least_rows(S)`:

> **Bound.** Every main path W whose P(W) has b rows costs at least b + `fewest_links(S, b)`.

Not covered are the main paths whose states make MORE than b rows even when joined as far as possible. No
fewest-row partition matches all their hopping symbols simultaneously. For them one
would need `fewest_links(S, R, reduced=True)` for R = b + 1, b + 2, ... (partitions in which no two rows can be
joined), and that model was not solved (section 8).

This second kind is not rare, and it is not far from the known strings. Of the 161 main paths on file through the
72 large sets (sections 6.2, 6.3), 66 are covered (51 have the fewest rows themselves, 15 cut a fewest-row
partition) and **95 are not**. Of those 95, 75 cannot join any rows and 20 can save one row by joining.
After joining, 72 are one row above the minimum and 23 are two above it. The 95 include 55 of the 91 known
main paths of 5,905.

## 5. What reaches the bound, and how every such walk is listed

Suppose W cuts the rows of P into t more pieces and costs exactly rows(P) + L(P), with L(P) >= 1. Then every
inequality of the proof is an equality, also when the cuts are undone one after another:

1. every join of W that has more than three letters has exactly four;
2. for every partition Q between P and the rows of W (s more rows than P): L(Q) = L(P) - s.
   Each cut must gain two three-letter joins, one at each new end, and lose none.

So the walks at the bound are found by cutting step by step (`experiments/set_walk/cuts.py`):

* `ring_partitions(S, b, L)`: every partition into b rows with L(P) <= L (the model of `fewest_links`, one more
  constraint for each partition found, until none is left). A run of the whole model takes about half a minute,
  and a set can have a hundred such partitions. So after the first three the rows that all partitions found so
  far share are fixed, the small model that is left lists the other partitions with those rows (3 to 8 seconds
  each), and the whole model is asked for a partition WITHOUT one of the shared rows. None: the list is
  complete. One: fewer rows are shared, and both steps are repeated;
* `tight_cuts(P)`: for t = 1, 2, ... every set of cuts with t more rows and L = L(P) - t (`cut_sets`: the model of
  `fewest_links` with every row that is not a piece of a row of P switched off, and one more constraint for each
  set of cuts found, until none is left). By point 2 an empty level ends the search and nothing is missed;
* `one_path(pieces, fours)`: all main paths whose rows are exactly the pieces, with three-letter joins and at most
  so many four-letter joins and NO ring (CP-SAT, circuit over the pieces). By point 1 longer joins are not needed.

`walks_at_the_bound(S, b, cost)` runs the three and returns the complete list of main paths of cost
b + `fewest_links(S, b)` that cut a partition with the fewest rows further.

A second, independent way is `search(..., states=...)`: the direct search kept to the states of one partition. It
walks cuts too, and is fast enough on small sets to check the first (section 7).

## 6. Results

On file there are 251 main paths with a known finish (folders `cross_finish`, `mirror_finish`, `between_ends`,
`carry_finish`, `group_finish`, `sat_finish`, `never_hop`, `structure_census`, the training set). Laid from 1234567
they visit **156 different sets** (`data/set_walk/sets_with_a_finish.jsonl`, one line a set).

| sets | how many | question | answer | scope of the answer |
|---|---|---|---|---|
| value 5, 30 to 130 1-cycles | 72 | a walk of value 10 (5,906 with a compatible finish)? | **none** | ALL walks. 15 sets: the walk on file has the fewest rows and no long join. 57 sets: `search` of every cheaper walk, five-letter joins included, 45,185 starts, 79,755,793 steps, none out of steps |
| value 10, 100 to 160 1-cycles (Egan's seven and five more) | 12 | a walk of value 15 (5,905)? | **none** | ALL walks: each has the fewest rows (18 to 30) and no long join |
| the record's sets, value 15, 350 to 410 1-cycles | 24 | a walk of value 20 (5,904)? | **none** | all walks that cut a partition with the fewest rows: b + `fewest_links` = the record's cost in all 24. In 16 sets that family holds the record's own walks, in 8 sets it does not (6.2) |
| record type, value 10, 375 to 415 1-cycles | 48 | a walk of value 15 (new 5,905)? | **none** with the fewest rows, and none on the states of a main path on file (6.3); with cut rows see 6.4 | 24 sets: b + `fewest_links` = cost on file. 24 sets: one less, and `walk_on_rows` shows that the rings cannot be avoided with the fewest rows |

### 6.1 The small sets

Among the 72 sets of value 5 are the sets with thousands of known finishes: two whole 3-cycles
(`66666[4321]66666`, 60 1-cycles: 792 steps), and four whole 3-cycles (120 1-cycles, the main path of the corpus
and of issues 86 and 95: 52,118,040 steps from all 840 starts; its walk has 20 rows and three four-letter joins,
and 20 rows are the fewest). No cheaper walk exists through any of the 72, so none of the 5,907 strings on file
becomes a 5,906 by rewalking its main path. Joins of six letters and more are not searched, they cost more than
the room there is.

### 6.2 The sets of the record

The 91 known main paths of 5,905 visit only 24 sets (the 15 walks through the set of 410 differ only at the ends).
HiGHS proves every number below optimal (12 to 41 seconds a set).

| 1-cycles | sets | cost of the record walk | its rows | fewest rows b | `fewest_links(S, b)` | b + links |
|---|---|---|---|---|---|---|
| 350 | 1 | 67 | 62 | 62 | 5 | 67 |
| 355 | 1 | 68 | 63 | 63 | 5 | 68 |
| 360 | 1 | 69 | 64 | 64 | 5 | 69 |
| 370 | 1 | 71 | 66 | 66 | 5 | 71 |
| 375 | 3 | 72 | 67 | 67 | 5 | 72 |
| 380 | 1 | 73 | 68 | 67 | 6 | 73 |
| 380 | 2 | 73 | 68 | 68 | 5 | 73 |
| 385 | 1 | 74 | 69 | 68 | 6 | 74 |
| 390 | 1 | 75 | 70 | 70 | 5 | 75 |
| 395 | 3 | 76 | 71 | 71 | 5 | 76 |
| 400 | 2 | 77 | 72 | 71 | 6 | 77 |
| 400 | 3 | 77 | 72 | 72 | 5 | 77 |
| 405 | 3 | 78 | 73 | 72 | 6 | 78 |
| 410 | 1 | 79 | 74 | 72 | 7 | 79 |

In eight sets the 1-cycles can be cut into FEWER rows than the record walk has (the set of 410: 72 rows where the
record has 74). But then more rows cannot be followed by a three-letter join, and the sum is the record's cost in
every set. So through none of the 24 sets is there a cheaper walk that cuts a fewest-row partition further.

What that says differs between the two groups of sets:

* In the 16 sets where the record walk has the fewest rows (36 of the 91 main paths), the family that is ruled
  out is the record's own: no walk with the same number of rows, or with those rows cut further, is cheaper.
* In the 8 sets where fewer rows are possible (55 of the 91 main paths, the sets of 380, 385, 400, 405 and 410
  1-cycles in the lines with b below the record's rows), the record's walks do NOT cut a fewest-row partition.
  Their rows cannot be joined into fewer, they simply use other hopping symbols in places. There the statement
  rules out a cheaper walk of the fewest-row kind and says nothing about a walk shaped like the record's own. The
  lower bound equals the record cost. Compared with the record's five extra letters, the link bound rises
  by one in seven sets and by two in the set of 410. Equality of the bound does not establish a walk of
  that cost on a fewest-row partition.

### 6.3 Each known walk on its own states

`experiments/set_walk/same_states.py` takes each of the 161 main paths on file through the 72 large sets, joins
its rows as far as possible (that is P(W) of section 4) and lists every walk that keeps its states and costs
rows(P) + L(P) (`tight_cuts` and `one_path`, 4 to 7 seconds a main path, `data/set_walk/same_states.jsonl`). No
list of partitions is needed, so this also answers for the walks of the second kind, though only on their own
states.

| main paths on file | how many | rows(P) + L(P) | walks of that cost on the same states | answer |
|---|---|---|---|---|
| of the record (5,905) | 91 | the cost on file, in all 91 | 66: only the walk on file. 25: one or three more, every one on file itself or the mirror image of one on file | **no cheaper walk** on its own states, and no new main path |
| value 10, record type | 35 | the cost on file | 24: only the walk on file. 11: one or three more, 13 in all, none of them on file | **no walk of value 15** on its own states. The 13 main paths give 13 strings of 5,906 with the finishes on file, and all 13 strings are stored already (`new_strings.py`, `data/set_walk/new_main_paths.jsonl`) |
| value 10, record type | 35 | one below the cost on file (the walk on file cuts one row of P) | none | **no walk of value 15** on its own states |

In all 161 cases no set of cuts keeps the bound: the walks of that cost have exactly the rows of P.

So no main path on file through a large set gets cheaper by walking its rows in another order, joining them
otherwise or cutting them, and that is proved for all 91 main paths of the record, the 55 of the second kind
included. What it leaves open is a walk that enters some 1-cycles with another hopping symbol.

### 6.4 Every partition with the fewest rows

`experiments/set_walk/run_cuts.py` runs `walks_at_the_bound` on the large sets: every partition into the fewest
rows that allows the bound, every set of cuts that keeps it, every walk
(`data/set_walk/walks_at_the_bound.jsonl`). It was run on the 24 record sets and on the 24 sets of value 10 whose
bound is one below the cost on file (for the other 24 the bound is the cost on file, so a walk of value 15 that
cuts a fewest-row partition is excluded already).

It ran in passes on 24 December, the later ones with the list beginning from the rows of the main paths on file
(`known=` of `ring_partitions`), three or four sets at a time on four cores, and was stopped at 22:39 UTC. 11 of
the 48 sets are answered in full: 8 record sets and 3 sets of value 10. For 4 more the list of partitions was
ended by its time limit (20 to 40 minutes a set); what was found up to then is in the table. 33 sets were not
done. The published JSONL at this stage contains the 11 completed lists. The four partial counts below are
progress reports only. None of the 37 unfinished sets counts as a completed list.

| kind of set | 1-cycles | cost on file | fewest rows | partitions at the bound | sets of cuts that keep the bound, with 1 / 2 / 3 more rows | walks of the bound's cost | of them on file + mirror images of walks on file | answer |
|---|---|---|---|---|---|---|---|---|
| record | 350 | 67 | 62 | 9 | 12 / 4 / 0 | 1 | 1 + 0 | **only the walks on file** |
| record | 355 | 68 | 63 | 51 | 55 / 14 / 0 | 2 | 2 + 0 | **only the walks on file** |
| record | 360 | 69 | 64 | 168 or more | 182 / 49 / 0 | 4 | 3 + 1 | list not complete |
| record | 370 | 71 | 66 | 3 | 2 / 0 / 0 | 1 | 1 + 0 | **only the walks on file** |
| record | 375 | 72 | 67 | 15 | 16 / 4 / 0 | 2 | 2 + 0 | **only the walks on file** |
| record | 375 | 72 | 67 | 81 | 7 / 0 / 0 | 2 | 2 + 0 | **only the walks on file** |
| record | 375 | 72 | 67 | 6 | 4 / 0 / 0 | 2 | 2 + 0 | **only the walks on file** |
| record | 380 | 73 | 67 | 96 | 64 / 0 / 0 | 0 | 0 + 0 | **no walk of the record's cost** on a fewest-row partition |
| record | 380 | 73 | 68 | 145 or more | 65 / 14 / 0 | 4 | 4 + 0 | list not complete |
| record | 380 | 73 | 68 | 8 or more | 3 / 0 / 0 | 1 | 1 + 0 | list not complete |
| record | 385 | 74 | 68 | 9 or more | 4 / 0 / 0 | 0 | 0 + 0 | list not complete |
| record | 390 | 75 | 70 | 1 | 0 / 0 / 0 | 1 | 1 + 0 | **only the walks on file** |
| value 10 | 375 | 73 | 67 | 3 | 2 / 0 / 0 | 0 | 0 + 0 | **no walk of value 15** |
| value 10 | 380 | 74 | 68 | 6 | 4 / 0 / 0 | 0 | 0 + 0 | **no walk of value 15** |
| value 10 | 380 | 74 | 68 | 15 | 16 / 4 / 0 | 0 | 0 + 0 | **no walk of value 15** |

In 7 record sets answered in full the walks of the record's cost that cut a fewest-row partition are exactly the
walks on file (11 in all). In 1 more, where the walks on file have more than the fewest rows, no walk of the
record's cost cuts a fewest-row partition at all. In the 3 sets of value 10 answered in full no walk reaches the
bound, so no walk of value 15 cuts a fewest-row partition there. In the lists that were ended early the partitions
found up to then gave only walks on file and, in the set of 360, the mirror image of one of them (it goes through
the same 1-cycles, and its strings are known strings read backwards). **No new main path came out of any list.**

Among the cuts checked, some keep the bound (up to two more rows), but none of those yielded a single path.
An incomplete list leaves the unexamined partitions open.

To go on: start `run_cuts.py` again (sets already in the data file are skipped; delete a line with the verdict
"open" to try that set again with larger limits `SET_WALK_SECONDS`, `SET_WALK_BUDGET`). Beginning the list with
the rows of the main paths on file matters: without it the set of 355 gave the partition of one of its two walks
on file and then ran out of time looking for the other, with it all 51 partitions were listed in four minutes.

### 6.5 The symmetric closed chains of issue 48

`data/sym_chains/symmetric_strings.jsonl` stores each of its chains as a unit and a number of copies, not as a main
path, so the run above did not see them. `chains_free_walk.py` cuts each chain at its closing join, lays it as a main
path and searches every main path of lower cost through the same 1-cycles, from every start, with joins of up to five
letters (`rewalk.search`; no search ran out of steps). The file has 56 cut chains, strings of 5,907 to 5,926, on 10
to 160 1-cycles.

- For 54 the cut chain is the cheapest walk through its 1-cycles. In 47 of them it already has the fewest rows the
  set can be cut into and no join beyond three letters. Among the others are the three strings of 5,907: the
  three-fold `66646665[4213]` (135 1-cycles, cost 26, fewest rows 24: no walk of cost 24 or 25) and the four-fold
  `66666[4321]` and `66666[4312]` (120 1-cycles, cost 23, fewest rows 20: no walk of cost 20, 21 or 22).
- For the two five-fold chains of 5,924 (`112433` and `113342`, 30 rows) there is a walk of 25 rows through the same
  1-cycles. It is `11633` and `11336` five times: the two five-fold chains of 5,919 that are on file already. So the
  strings of 5,924 and of 5,919 are two walks through one set, and nothing new comes out.

The five-letter limit needs one extra check. For the three 160-cycle sets (units `46366663`, `64466662`,
`66366661`), the cost is 32 and the fewest rows is 28. A cheaper walk using a six-letter join must have
exactly 28 rows, one such join and 26 three-letter joins. Even allowing rings, `fewest_links(S, 28, most=1)`
is infeasible for each set. This rules out that possibility. For every other chain with no improvement,
the budget above the fewest rows is at most two at the cheaper target. Both improved walks already attain
the minimum row count.

Data: `data/set_walk/symmetric_chains.jsonl`.

## 7. Cross-checks

The original `sets_with_a_finish.jsonl` predates the ring constraint correction in section 3. Rechecking the
24 value-10 sets with an `exact` field using both row and link variables gave the same minimum break counts
(6 in 15 sets, 10 in 8 sets, 14 in one). The stored rounds and times describe the original runs. The field
`cost_with_fewest_rows` is a lower bound, even when `exact` is present.

On the first record set (390 1-cycles, 70 rows, five `[4321]` joins, cost 75):

* `search` for walks with 70 rows and at most FOUR extra letters: all 2,730 starts, 941,582,092 steps, none.
  With at most five: 10,928,430,653 steps, **exactly one walk, the record's own**.
* `ring_partitions`: exactly one partition into 70 rows has L <= 5 (two HiGHS runs, 53 seconds), and
  `walks_at_the_bound` finds exactly one walk on it, the same one, and no set of cuts that keeps the bound.
* An earlier listing of all partitions into 70 rows (the method now in `partitions.py`): 204 rows are in some such
  partition, there are exactly 57,686 partitions, a quick matching bound leaves 765, and the exact number for each
  of those is 5 for one partition and 7 to 18 for the others. (That run did not yet let a row close on itself; the
  least number, which is what is compared, is the same.)
* All 1-cycles walked with one hopping symbol: least cost 75 even with rings (HiGHS, 0.6 seconds).

The cut search was written twice. The first version tried each of the 880 single cuts of a partition with its own
small model and went on from those that kept the bound; the second lists the sets of cuts with one model
(`cut_sets`). On the five large sets both have done (350, 375, 380, 380 and 390 1-cycles) they gave the same
partitions, the same number of sets of cuts at every level and the same walks. Against the direct search kept to
the states of one partition (`search(..., states=...)`, which walks cuts too): the same walks on 45 small sets of
45 (30 to 120 1-cycles).

The list of partitions was written twice as well: one run of the whole model for each partition, and the quicker
way of section 5 with the shared rows fixed. The same lists on 13 small and medium sets (60 to 130 1-cycles, up to
16 partitions, shared rows fixed after the first partition and after the third), and a test keeps it so.

<!-- overlap -->
The 11 sets completed in section 6.4 contain 19 main paths on file. Of these, 11 record paths already have
the fewest rows and the 3 value-10 paths each cut one row of a fewest-row partition. On those 14 paths both
checks find the same 11 record walks and no walk at the bound for the other 3. The remaining 5 record paths
are on the set of 380 with b = 67. Even after joining, each has 68 rows. Their own states are covered by
section 6.3 and fall outside the family tested in section 6.4.

Codex pointed out in a comment on issue 99 that three pairs of the 24 record sets are images of each other (read
backwards and renamed: lines 11 and 14, 15 and 18, 59 and 65 of `data/cross_finish/every_finish_5905.jsonl`), so
there are 21 different problems, and found the same row counts with its own program (16 sets unchanged, seven with
one row less, one with two less). The numbers here are the same for both members of each pair.
<!-- end overlap -->

## 8. What is open

**Walks that do not cut a fewest-row partition.** A main path may enter some 1-cycles with a hopping symbol that
no partition with the fewest rows uses there; joined up as far as possible its rows are a partition with b + 1 or
more rows in which no two rows can be joined. The lemma holds for such a partition too, so what is needed is

    `fewest_links(S, b + k, reduced=True)` >= (cost on file) - b - k    for k = 1, 2, ...

and that could not be computed. On the first record set (k = 1, is there a partition into 71 such rows with at most
3 links missing?): HiGHS gave no answer in 1,500 seconds, twice (bound still 0), CP-SAT none in 420 seconds; the
direct search for walks with 71 rows and at most 3 extra letters ran out of steps (20 million each) on 1,166 of
2,730 starts. The linear relaxation is weak exactly here: with the number of rows not at its least, a fractional
solution can spread every link over the six 1-cycles at which a whole 2-cycle can be entered.

So for the 72 record-type sets there are two statements:

1. No cheaper walk among those that cut a partition with the fewest rows: by the bound for the 24 record sets and
   for 24 of the sets of value 10 (6.2). For the other 24 sets of value 10 the bound is one below the cost on
   file; there no walk with exactly the fewest rows is cheaper, and walks that cut those rows further are
   decided only in the 3 sets that 6.4 answers in full. In 16 of the 24 record sets that family holds the
   record's own walks. In the other 8 record sets, and for 40 of the 70 main paths on file through the 48 sets of
   value 10, the walks on file are not in it (section 4).
2. No cheaper walk on the states of any main path on file, however its rows are joined or cut (section 6.3). That
   covers every main path on file, the 95 of the second kind included.

Two questions remain for walks with a different assignment of hopping symbols from every main path on file.
Can a cut of a fewest-row partition save a character in the remaining 21 sets of value 10? Can a walk save a
character when its rows, even after all possible joins by row steps, still number more than the minimum?

A first probe near a known walk, in the set of 380 1-cycles whose record walk has 68 rows where 67 are possible:
the model of `fewest_links` was asked for another partition into 68 rows with at most 5 links missing that keeps
all but k rows of the record's own (150 seconds a question, on a machine that was busy). With k = 4 it found one
after 36 seconds, which keeps 66 of the 68 rows (probably the rows of another walk on file, not checked), and
then nothing more in the time. With k = 2 it found nothing in the time, although that partition answers the
question with k = 2 as well. So the general solver is too slow even next to a known walk. The next step would be
a program of its own: change the hopping symbols of the 1-cycles of two or three rows of a known partition in
every way, and count the links with a matching instead of a model.

Five more probes of the open family, none of which got through (24 December, late):

* **How far apart are the partitions at the bound?** In a record set of 375 1-cycles with 15 of them, two differ
  in 2 to 17 rows (8 in the middle). With steps of at most 4 rows they fall into 6 groups, with steps of 6 rows
  they are one group. The step is a block read with its other hopping symbol: the 30 1-cycles of a 3-cycle are
  five whole 2-cycles for either of its two symbols, and four of the five (24 1-cycles, `6666`) are four rows of 6
  for one symbol and four rows of 5 and one of 4 for the other (those 24 1-cycles have one partition into 4 rows
  and 232 reduced partitions into 5). So changing a row or two at a time leads nowhere.
* **A plain list of the partitions with one row more.** `experiments/set_walk/cover_enum.py` goes depth first
  over the exact covers by rows (numba, 16 to 21 million steps a second) and lists every reduced partition. It
  is right on small sets (4 partitions of two whole 3-cycles into 10 rows, 9 of a set of 100 into 18 rows, the 6
  of them that the solver lists among them). But two whole 3-cycles have **3,256** reduced partitions into 11
  rows where they have 4 into 10, and on the record set of 390 the search did not reach one complete partition
  in 2 * 10^9 steps even with exactly 70 rows. The number explodes with the first row more.
* **A quick count of the links** (a matching in which a whole 2-cycle may take its link in and its link out at
  different 1-cycles) is far too weak to sort such a list: on a set of 100 it gives 0, 0, 0 and 1 missing links
  for four partitions whose exact numbers are 1, 3, 3 and at least 5. The exact count has to keep the 1-cycle at
  which every whole 2-cycle is entered (a chain of whole 2-cycles in one 3-cycle has a phase), and that is what
  makes the problem hard.
* **No cut argument.** If a set fell into parts between which no row step and no three-letter join leads,
  whatever the hopping symbols, every walk would need a longer join between the parts. It does not: each of the
  156 sets is one part (`cover_enum.reach`), the 72 large ones even by row steps alone.
* HiGHS as a finder: with exactly 71 rows on the set of 390 and the number of missing links as the objective it
  found no partition at all in 360 seconds, though every cut of the 70-row partition is one.

What would be needed is an exact count of the links that is fast (the phases of the whole 2-cycles kept), inside
a search of its own over the readings of the blocks.

For the 84 small sets nothing is open.

## 9. The idea turned round: make the set larger

A loop of a known finish could be walked as a row of the main path (its five 1-cycles after the one it hangs on).
Put in place of a four-letter join, with a three-letter join on each side, k loops cost k rows, save one letter and
bring 5k 1-cycles: value + 5, one character less. The test is two table look-ups a loop
(`experiments/set_walk/loops_as_rows.py`): over all 89,355 different finishes on file of main paths that have a
join of four letters or more (364 of the record, 140 of value 10, 88,851 of value 5), a three-letter join leads
from the end of a stretch of the main path to the beginning of such a loop row in 21 cases and from the end of a
loop row to the beginning of a stretch in 16, and **no chain of up to five loops connects two stretches**. In this
simple form (each loop one row of five) the idea gives nothing.

## 10. Files and commands

```
experiments/set_walk/rewalk.py       least_rows, prices, search, fewest_links, walk_on_rows
experiments/set_walk/refine.py       ring_partitions
experiments/set_walk/cuts.py         cut_sets, tight_cuts, one_path, walks_at_the_bound
experiments/set_walk/partitions.py   every partition with the fewest rows, one by one (cross-check)
experiments/set_walk/run_sets.py     all sets on file            -> data/set_walk/sets_with_a_finish.jsonl
experiments/set_walk/run_cuts.py     the large sets at the bound -> data/set_walk/walks_at_the_bound.jsonl
experiments/set_walk/same_states.py  each main path on file on its own states -> data/set_walk/same_states.jsonl
experiments/set_walk/new_strings.py  strings of the main paths found, compared with everything stored
experiments/set_walk/cover_enum.py   every reduced partition with a quick bound; reach (section 8)
experiments/set_walk/loops_as_rows.py  section 9
tests/test_set_walk.py               22 tests

python experiments/set_walk/rewalk.py ROUTE                 # the three tools on the set of one main path
python experiments/set_walk/cuts.py ROUTE COST              # every walk of COST that cuts a fewest-row partition
python experiments/set_walk/run_sets.py OUT.jsonl 4
python experiments/set_walk/run_cuts.py OUT.jsonl 4 record,room    # restartable; kinds: room, record, rest
python experiments/set_walk/same_states.py OUT.jsonl 4      # restartable; four minutes for the 161 main paths
python experiments/set_walk/new_strings.py OUT_DIR RESULTS.jsonl ...
python experiments/set_walk/cover_enum.py ROUTE ROWS_FROM ROWS_TO TARGET     # every reduced partition
```

OR-tools (CP-SAT, GLOP, HiGHS) and numba only, as elsewhere in the repository.
